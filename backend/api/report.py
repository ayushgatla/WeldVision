import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import WeldInspection, DefectRecord
from backend.utils.helpers import REPORTS_DIR, PROJECT_ROOT
from backend.services.pdf_generator import WeldInspectionPDFReport

router = APIRouter(prefix="/report", tags=["Reports"])

@router.get("/pdf/{inspection_id}")
def generate_pdf_report(inspection_id: str, db: Session = Depends(get_db)):
    """Generates and downloads a standardized ISO 5817 Inspection Certificate PDF"""
    record = db.query(WeldInspection).filter(WeldInspection.inspection_id == inspection_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Inspection record not found")

    defects = db.query(DefectRecord).filter(DefectRecord.inspection_id == record.id).all()

    pdf_filename = f"Certificate_{inspection_id}.pdf"
    pdf_path = REPORTS_DIR / pdf_filename

    # Resolve disk image paths
    orig_disk = str(PROJECT_ROOT / record.original_image_path.lstrip("/")) if record.original_image_path else ""
    annot_disk = str(PROJECT_ROOT / record.annotated_image_path.lstrip("/")) if record.annotated_image_path else ""

    insp_data = {
        "inspection_id": record.inspection_id,
        "timestamp": record.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC") if record.timestamp else "",
        "status": record.status,
        "primary_defect": record.primary_defect,
        "severity_score": record.severity_score,
        "iso_standard_grade": record.iso_standard_grade,
        "recommendation": record.recommendation,
        "model_version": record.model_version,
        "original_image_path": orig_disk,
        "annotated_image_path": annot_disk,
        "geometry": {
            "mean_bead_width_mm": record.bead_width_mean_mm,
            "std_bead_width_mm": record.bead_width_std_mm,
            "continuity_pct": record.continuity_pct,
            "surface_irregularity_index": record.surface_irregularity,
            "affected_area_pct": record.affected_area_pct,
            "total_seam_area_mm2": round(record.bead_width_mean_mm * 120.0, 2)
        },
        "defects": [
            {
                "category": d.defect_category,
                "confidence": d.confidence,
                "severity": d.severity,
                "x1": d.bbox_x1,
                "y1": d.bbox_y1,
                "x2": d.bbox_x2,
                "y2": d.bbox_y2,
                "area_mm2": d.estimated_area_mm2
            } for d in defects
        ]
    }

    WeldInspectionPDFReport.generate(insp_data, str(pdf_path))

    return FileResponse(
        path=str(pdf_path),
        filename=pdf_filename,
        media_type="application/pdf"
    )
