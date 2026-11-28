from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from .database import Base

class WeldInspection(Base):
    __tablename__ = "weld_inspections"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    inspection_id = Column(String(64), unique=True, index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Image evidence
    original_image_path = Column(String(255), nullable=True)
    annotated_image_path = Column(String(255), nullable=True)
    mask_image_path = Column(String(255), nullable=True)
    
    # Classification & Inspection Status
    status = Column(String(50), default="ACCEPTABLE", index=True) # "ACCEPTABLE", "REVIEW_REQUIRED", "REJECTED"
    primary_defect = Column(String(64), default="Normal Weld")
    defect_count = Column(Integer, default=0)
    severity_score = Column(Float, default=0.0) # 0 to 100
    affected_area_pct = Column(Float, default=0.0)
    
    # Seam Geometry Measurements (calibrated in mm)
    bead_width_mean_mm = Column(Float, default=0.0)
    bead_width_std_mm = Column(Float, default=0.0)
    continuity_pct = Column(Float, default=100.0)
    surface_irregularity = Column(Float, default=0.0)
    
    # Standard compliance evaluation
    iso_standard_grade = Column(String(20), default="Level B") # "Level B" (stringent), "Level C", "Level D", "Unacceptable"
    recommendation = Column(Text, nullable=True)
    
    # Meta
    model_version = Column(String(50), default="YOLOv8s-WeldVision-v2.1")
    inference_time_ms = Column(Float, default=0.0)
    source_type = Column(String(50), default="image_upload") # "image_upload", "video_stream", "seam_simulation", "webcam"
    details_json = Column(JSON, nullable=True)

    # Relationships
    defects = relationship("DefectRecord", back_populates="inspection", cascade="all, delete-orphan")


class DefectRecord(Base):
    __tablename__ = "defect_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    inspection_id = Column(Integer, ForeignKey("weld_inspections.id"), index=True)
    
    defect_category = Column(String(64), nullable=False, index=True) # "Crack", "Porosity", "Undercut", "Lack of Fusion", "Spatter", "Burn Through"
    confidence = Column(Float, nullable=False)
    severity = Column(String(20), default="MEDIUM") # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    
    # Coordinates normalized [xmin, ymin, xmax, ymax]
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)
    
    # Geometric metrics
    estimated_area_mm2 = Column(Float, default=0.0)
    defect_length_mm = Column(Float, default=0.0)
    
    inspection = relationship("WeldInspection", back_populates="defects")


class SeamInspectionEvent(Base):
    __tablename__ = "seam_events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    part_id = Column(String(50), nullable=False)
    station_id = Column(String(50), default="ROBOTIC_CELL_04")
    joint_type = Column(String(50), default="Butt Joint")
    status = Column(String(50), nullable=False) # "ACCEPTABLE", "REVIEW_REQUIRED", "REJECTED"
    primary_finding = Column(String(100), nullable=False)
    severity_score = Column(Float, default=0.0)
    sorting_gate = Column(String(50), nullable=False) # "GATE_1_DISPATCH", "GATE_2_REWORK", "GATE_3_SCRAP"
