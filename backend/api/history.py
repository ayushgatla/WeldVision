import io
import csv
import os
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from typing import Optional

from backend.database.database import get_db
from backend.database.models import WeldInspection, DefectRecord
from backend.utils.helpers import PROJECT_ROOT

router = APIRouter(prefix="/history", tags=["History"])

@router.get("")
def get_inspection_history(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(WeldInspection)

    if status and status.upper() != "ALL":
        query = query.filter(WeldInspection.status == status.upper())

    if search:
        s_term = f"%{search}%"
        query = query.filter(
            (WeldInspection.inspection_id.ilike(s_term)) |
            (WeldInspection.primary_defect.ilike(s_term)) |
            (WeldInspection.recommendation.ilike(s_term))
        )

    total_count = query.count()
    records = query.order_by(WeldInspection.timestamp.desc()).offset(offset).limit(limit).all()

    items = []
    for r in records:
        items.append({
            "id": r.id,
            "inspection_id": r.inspection_id,
            "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S") if r.timestamp else "",
            "status": r.status,
            "primary_defect": r.primary_defect,
            "defect_count": r.defect_count,
            "severity_score": r.severity_score,
            "affected_area_pct": r.affected_area_pct,
            "bead_width_mean_mm": r.bead_width_mean_mm,
            "continuity_pct": r.continuity_pct,
            "iso_standard_grade": r.iso_standard_grade,
            "original_image_path": r.original_image_path,
            "annotated_image_path": r.annotated_image_path,
            "mask_image_path": r.mask_image_path,
            "model_version": r.model_version,
            "inference_time_ms": r.inference_time_ms,
            "recommendation": r.recommendation
        })

    return {
        "total": total_count,
        "offset": offset,
        "limit": limit,
        "records": items
    }

@router.get("/{id}")
def get_inspection_detail(id: int, db: Session = Depends(get_db)):
    record = db.query(WeldInspection).filter(WeldInspection.id == id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    defects = db.query(DefectRecord).filter(DefectRecord.inspection_id == id).all()

    return {
        "id": record.id,
        "inspection_id": record.inspection_id,
        "timestamp": record.timestamp.strftime("%Y-%m-%d %H:%M:%S") if record.timestamp else "",
        "status": record.status,
        "primary_defect": record.primary_defect,
        "defect_count": record.defect_count,
        "severity_score": record.severity_score,
        "affected_area_pct": record.affected_area_pct,
        "bead_width_mean_mm": record.bead_width_mean_mm,
        "bead_width_std_mm": record.bead_width_std_mm,
        "continuity_pct": record.continuity_pct,
        "surface_irregularity": record.surface_irregularity,
        "iso_standard_grade": record.iso_standard_grade,
        "original_image_path": record.original_image_path,
        "annotated_image_path": record.annotated_image_path,
        "mask_image_path": record.mask_image_path,
        "recommendation": record.recommendation,
        "details_json": record.details_json,
        "defects": [
            {
                "category": d.defect_category,
                "confidence": d.confidence,
                "severity": d.severity,
                "bbox": [d.bbox_x1, d.bbox_y1, d.bbox_x2, d.bbox_y2],
                "area_mm2": d.estimated_area_mm2,
                "length_mm": d.defect_length_mm
            } for d in defects
        ]
    }

@router.delete("/{id}")
def delete_inspection(id: int, db: Session = Depends(get_db)):
    record = db.query(WeldInspection).filter(WeldInspection.id == id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    db.delete(record)
    db.commit()
    return {"status": "success", "message": f"Inspection #{id} deleted"}

@router.delete("")
def purge_all_history(db: Session = Depends(get_db)):
    db.query(DefectRecord).delete()
    db.query(WeldInspection).delete()
    db.commit()
    return {"status": "success", "message": "All inspection history records purged"}

@router.get("/export/csv")
def export_history_csv(db: Session = Depends(get_db)):
    records = db.query(WeldInspection).order_by(WeldInspection.timestamp.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Inspection ID", "Timestamp", "Status", "Primary Defect", "Defect Count",
        "Severity Score", "Affected Area %", "Mean Bead Width (mm)", "Continuity %",
        "ISO Grade", "Model Version", "Latency (ms)"
    ])

    for r in records:
        writer.writerow([
            r.inspection_id,
            r.timestamp.strftime("%Y-%m-%d %H:%M:%S") if r.timestamp else "",
            r.status,
            r.primary_defect,
            r.defect_count,
            r.severity_score,
            r.affected_area_pct,
            r.bead_width_mean_mm,
            r.continuity_pct,
            r.iso_standard_grade,
            r.model_version,
            r.inference_time_ms
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=weldvision_audit_log.csv"}
    )
