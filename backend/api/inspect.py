import os
import time
import shutil
import cv2
import numpy as np
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database.database import get_db
from backend.database.models import WeldInspection, DefectRecord
from backend.utils.helpers import (
    UPLOADS_DIR, ANNOTATED_DIR, MASKS_DIR,
    generate_inspection_id, base64_to_image, image_to_base64
)
from backend.services.cv_pipeline import WeldCVPipeline
from backend.services.geometry_analyzer import WeldGeometryAnalyzer
from backend.services.decision_engine import WeldDecisionEngine
from backend.services.tracker import DefectTracker
from backend.models.yolo_detector import get_yolo_detector
from backend.models.unet_segmenter import WeldSegmentationService
from backend.models.anomaly_detector import PatchAnomalyDetector

router = APIRouter(prefix="/inspect", tags=["Inspection"])

cv_pipe = WeldCVPipeline()
geom_analyzer = WeldGeometryAnalyzer(pixel_to_mm_ratio=0.05)
decision_engine = WeldDecisionEngine(quality_level="B")
unet_service = WeldSegmentationService()
anomaly_detector = PatchAnomalyDetector()
video_tracker = DefectTracker()

class FrameInspectionRequest(BaseModel):
    frame_data: str
    source_id: str = "webcam"
    quality_level: str = "B"

@router.post("/image")
async def inspect_image(
    file: UploadFile = File(...),
    notes: str = Form(""),
    quality_level: str = Form("B"),
    db: Session = Depends(get_db)
):
    start_time = time.time()
    insp_id = generate_inspection_id()

    # 1. Save uploaded image to disk
    ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
    orig_filename = f"{insp_id}_orig{ext}"
    orig_filepath = UPLOADS_DIR / orig_filename
    with open(orig_filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    img_bgr = cv2.imread(str(orig_filepath))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Invalid or corrupt image format")

    # 2. Run OpenCV Preprocessing Pipeline
    prep_res = cv_pipe.preprocess(img_bgr)
    seam_mask = prep_res["seam_mask"]

    # 3. YOLO Defect Detection
    detector = get_yolo_detector()
    detections, annotated_bgr = detector.detect(prep_res["enhanced"])

    # 4. U-Net Segmentation & Anomaly Estimation
    seg_mask, seg_overlay, defect_ratio = unet_service.segment(img_bgr)
    anomaly_res = anomaly_detector.compute_anomaly_score(img_bgr)

    # 5. Seam Geometry Profiling
    geometry = geom_analyzer.analyze(seam_mask, detections)

    # 6. Industrial Decision Engine (ISO 5817 & AWS D1.1)
    engine = WeldDecisionEngine(quality_level=quality_level)
    decision = engine.evaluate(detections, geometry)

    # 7. Save annotated and mask images to disk
    annot_filename = f"{insp_id}_annot.jpg"
    annot_filepath = ANNOTATED_DIR / annot_filename
    cv2.imwrite(str(annot_filepath), annotated_bgr)

    mask_filename = f"{insp_id}_mask.png"
    mask_filepath = MASKS_DIR / mask_filename
    cv2.imwrite(str(mask_filepath), seg_mask)

    inference_ms = round((time.time() - start_time) * 1000.0, 1)

    # 8. Persist into SQLite Database
    primary_defect = detections[0]["category"] if detections else "Normal Weld"
    db_inspection = WeldInspection(
        inspection_id=insp_id,
        original_image_path=f"/static/uploads/{orig_filename}",
        annotated_image_path=f"/static/annotated/{annot_filename}",
        mask_image_path=f"/static/masks/{mask_filename}",
        status=decision["status"],
        primary_defect=primary_defect,
        defect_count=len(detections),
        severity_score=decision["severity_score"],
        affected_area_pct=geometry["affected_area_pct"],
        bead_width_mean_mm=geometry["mean_bead_width_mm"],
        bead_width_std_mm=geometry["std_bead_width_mm"],
        continuity_pct=geometry["continuity_pct"],
        surface_irregularity=geometry["surface_irregularity_index"],
        iso_standard_grade=decision["iso_standard_grade"],
        recommendation=decision["recommendation"],
        model_version=detector.model_name,
        inference_time_ms=inference_ms,
        source_type="image_upload",
        details_json={
            "violations": decision["violations"],
            "warnings": decision["warnings"],
            "geometry": geometry,
            "anomaly": {
                "score": anomaly_res["anomaly_score"],
                "is_anomalous": anomaly_res["is_anomalous"]
            }
        }
    )
    db.add(db_inspection)
    db.commit()
    db.refresh(db_inspection)

    # Save individual defect records
    for d in detections:
        defect_rec = DefectRecord(
            inspection_id=db_inspection.id,
            defect_category=d["category"],
            confidence=d["confidence"],
            severity=d["severity"],
            bbox_x1=d["x1"],
            bbox_y1=d["y1"],
            bbox_x2=d["x2"],
            bbox_y2=d["y2"],
            estimated_area_mm2=round(d["width_px"] * d["height_px"] * (0.05**2), 2),
            defect_length_mm=round(max(d["width_px"], d["height_px"]) * 0.05, 2)
        )
        db.add(defect_rec)
    db.commit()

    return {
        "status": "success",
        "inspection_id": insp_id,
        "verdict": decision["status"],
        "iso_grade": decision["iso_standard_grade"],
        "severity_score": decision["severity_score"],
        "sorting_gate": decision["sorting_gate"],
        "recommendation": decision["recommendation"],
        "violations": decision["violations"],
        "warnings": decision["warnings"],
        "defect_count": len(detections),
        "defects": detections,
        "geometry": geometry,
        "anomaly": {
            "score": anomaly_res["anomaly_score"],
            "is_anomalous": anomaly_res["is_anomalous"]
        },
        "original_image_url": f"/static/uploads/{orig_filename}",
        "annotated_image_url": f"/static/annotated/{annot_filename}",
        "mask_image_url": f"/static/masks/{mask_filename}",
        "inference_time_ms": inference_ms
    }

@router.post("/frame")
async def inspect_live_frame(req: FrameInspectionRequest):
    """Real-time webcam or video stream frame inference with temporal defect tracking"""
    start_time = time.time()
    img_bgr = base64_to_image(req.frame_data)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Invalid frame base64 encoding")

    # Fast detection pass
    detector = get_yolo_detector()
    detections, annotated_bgr = detector.detect(img_bgr)

    # Temporal defect tracking across frames
    frame_idx = int(time.time() * 30)
    tracked_defects = video_tracker.update(detections, frame_idx)

    # Simplified fast decision
    has_critical = any(d["severity"] == "CRITICAL" for d in detections)
    if has_critical:
        status = "REJECTED"
        color = (0, 0, 255)
    elif len(detections) > 0:
        status = "REVIEW_REQUIRED"
        color = (0, 165, 255)
    else:
        status = "ACCEPTABLE"
        color = (0, 255, 0)

    # Draw HUD overlay
    cv2.putText(annotated_bgr, f"WELDVISION LIVE HUD | STATUS: {status}", (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
    cv2.putText(annotated_bgr, f"Active Tracks: {len(tracked_defects)} | Unique Cumulative: {video_tracker.total_unique_defects}",
                (15, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

    elapsed_ms = round((time.time() - start_time) * 1000.0, 1)
    fps = round(1000.0 / max(1.0, elapsed_ms), 1)

    annotated_base64 = image_to_base64(annotated_bgr)

    return {
        "status": status,
        "fps": fps,
        "latency_ms": elapsed_ms,
        "defect_count": len(detections),
        "tracked_defects": tracked_defects,
        "cumulative_unique_defects": video_tracker.total_unique_defects,
        "annotated_frame_base64": f"data:image/jpeg;base64,{annotated_base64}"
    }
