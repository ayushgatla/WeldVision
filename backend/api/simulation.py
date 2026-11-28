import os
import random
import cv2
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import SeamInspectionEvent
from backend.utils.helpers import SAMPLE_IMAGES_DIR, image_to_base64
from backend.services.cv_pipeline import WeldCVPipeline
from backend.services.geometry_analyzer import WeldGeometryAnalyzer
from backend.services.decision_engine import WeldDecisionEngine
from backend.models.yolo_detector import get_yolo_detector

router = APIRouter(prefix="/simulation", tags=["Simulation"])

cv_pipe = WeldCVPipeline()
geom_analyzer = WeldGeometryAnalyzer()
decision_engine = WeldDecisionEngine(quality_level="B")

_sim_stats = {
    "total_simulated": 0,
    "dispatched_gate1": 0,
    "rework_gate2": 0,
    "scrap_gate3": 0,
    "active_station": "ROBOTIC_CELL_WELD_01",
    "laser_profiler_status": "CALIBRATED_ONLINE"
}

@router.get("/sample")
def get_simulation_sample(defect_preference: str = "random", db: Session = Depends(get_db)):
    """
    Automated Robotic Seam Scanning Simulation.
    Fetches a weld seam specimen, runs complete CV and geometry analysis, and simulates pneumatic divert gate routing.
    """
    all_samples = list(SAMPLE_IMAGES_DIR.glob("*.jpg"))
    if not all_samples:
        all_samples = list(SAMPLE_IMAGES_DIR.glob("*.*"))

    if not all_samples:
        return {"error": "No sample images available"}

    # Defect preference filtering
    if defect_preference == "crack":
        matching = [s for s in all_samples if "crack" in s.name.lower()]
    elif defect_preference == "porosity":
        matching = [s for s in all_samples if "porosity" in s.name.lower()]
    elif defect_preference == "undercut":
        matching = [s for s in all_samples if "undercut" in s.name.lower()]
    elif defect_preference == "normal":
        matching = [s for s in all_samples if "normal" in s.name.lower() or "pass" in s.name.lower()]
    else:
        matching = all_samples

    chosen_file = random.choice(matching if matching else all_samples)
    img_bgr = cv2.imread(str(chosen_file))

    # Run CV and detection
    prep = cv_pipe.preprocess(img_bgr)
    detector = get_yolo_detector()
    detections, annotated_bgr = detector.detect(prep["enhanced"])
    geometry = geom_analyzer.analyze(prep["seam_mask"], detections)
    decision = decision_engine.evaluate(detections, geometry)

    # Update telemetry
    _sim_stats["total_simulated"] += 1
    gate = decision["sorting_gate"]
    if gate == "GATE_1_DISPATCH":
        _sim_stats["dispatched_gate1"] += 1
    elif gate == "GATE_2_REWORK":
        _sim_stats["rework_gate2"] += 1
    else:
        _sim_stats["scrap_gate3"] += 1

    part_id = f"PART-WLD-{random.randint(1000, 9999)}"

    # Record event in DB
    event = SeamInspectionEvent(
        part_id=part_id,
        joint_type=random.choice(["Butt Joint (6mm)", "T-Joint Fillet", "Lap Joint (4mm)", "Corner Joint"]),
        status=decision["status"],
        primary_finding=detections[0]["category"] if detections else "Homogeneous Seam",
        severity_score=decision["severity_score"],
        sorting_gate=gate
    )
    db.add(event)
    db.commit()

    return {
        "part_id": part_id,
        "sample_name": chosen_file.name,
        "sample_image_url": f"/sample_images/{chosen_file.name}",
        "annotated_base64": f"data:image/jpeg;base64,{image_to_base64(annotated_bgr)}",
        "verdict": decision["status"],
        "primary_defect": detections[0]["category"] if detections else "Normal Seam Pass",
        "severity_score": decision["severity_score"],
        "sorting_gate": gate,
        "recommendation": decision["recommendation"],
        "geometry": geometry,
        "detections": detections,
        "sim_stats": _sim_stats
    }

@router.get("/stats")
def get_simulation_stats():
    return _sim_stats

@router.post("/reset")
def reset_simulation():
    _sim_stats["total_simulated"] = 0
    _sim_stats["dispatched_gate1"] = 0
    _sim_stats["rework_gate2"] = 0
    _sim_stats["scrap_gate3"] = 0
    return {"status": "success", "sim_stats": _sim_stats}
