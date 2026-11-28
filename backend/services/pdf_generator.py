import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
import pymupdf

class WeldInspectionPDFReport:
    """
    Industrial Quality Inspection Report Generator adhering to ISO 5817 and AWS D1.1 specifications.
    Uses PyMuPDF to assemble structured, un-overlapped tables, defect telemetry, and photographic evidence.
    """

    @staticmethod
    def generate(inspection_data: Dict[str, Any], output_path: str) -> str:
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842) # A4 format

        # Color palette
        NAVY = (0.05, 0.12, 0.25)
        DARK_GRAY = (0.2, 0.2, 0.2)
        LIGHT_BG = (0.95, 0.96, 0.98)
        LINE_COLOR = (0.75, 0.8, 0.85)
        
        status = inspection_data.get("status", "ACCEPTABLE")
        if status == "ACCEPTABLE":
            STATUS_COLOR = (0.0, 0.55, 0.25)
        elif status == "REVIEW_REQUIRED":
            STATUS_COLOR = (0.85, 0.5, 0.0)
        else:
            STATUS_COLOR = (0.8, 0.1, 0.1)

        y = 40.0

        # Header Title Banner
        page.draw_rect(pymupdf.Rect(40, y, 555, y + 55), color=NAVY, fill=NAVY)
        page.insert_text(pymupdf.Point(55, y + 26), "WELDVISION AI — QUALITY INSPECTION CERTIFICATE", fontsize=13, fontname="helv", color=(1, 1, 1))
        page.insert_text(pymupdf.Point(55, y + 43), "Automated Optical Inspection (AOI) Report | ISO 5817 / AWS D1.1 Specification", fontsize=8.5, fontname="helv", color=(0.85, 0.9, 1))
        
        y += 70

        # Metadata Row Box
        page.draw_rect(pymupdf.Rect(40, y, 555, y + 48), color=LINE_COLOR, fill=LIGHT_BG)
        insp_id = inspection_data.get("inspection_id", "WELD-AUTO-001")
        timestamp = inspection_data.get("timestamp", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"))
        model_ver = inspection_data.get("model_version", "YOLOv8s-WeldVision-v2.1")
        
        page.insert_text(pymupdf.Point(50, y + 18), f"Inspection ID: {insp_id}", fontsize=9, fontname="helv", color=DARK_GRAY)
        page.insert_text(pymupdf.Point(50, y + 36), f"Timestamp: {timestamp}", fontsize=8.5, fontname="helv", color=DARK_GRAY)
        page.insert_text(pymupdf.Point(340, y + 18), f"Model Architecture: {model_ver}", fontsize=9, fontname="helv", color=DARK_GRAY)
        page.insert_text(pymupdf.Point(340, y + 36), f"Standard Applied: {inspection_data.get('iso_standard_grade', 'ISO 5817 Level B')}", fontsize=8.5, fontname="helv", color=DARK_GRAY)

        y += 62

        # Overall Status Badge Box
        page.draw_rect(pymupdf.Rect(40, y, 555, y + 35), color=STATUS_COLOR, fill=(1, 1, 1), width=1.5)
        page.insert_text(pymupdf.Point(55, y + 22), f"VERDICT: {status}", fontsize=11, fontname="helv", color=STATUS_COLOR)
        severity = inspection_data.get("severity_score", 0.0)
        page.insert_text(pymupdf.Point(340, y + 22), f"Severity Index: {severity:.1f} / 100", fontsize=10, fontname="helv", color=DARK_GRAY)

        y += 48

        # Section 1: Seam Geometry Analysis
        page.insert_text(pymupdf.Point(40, y + 10), "1. WELD SEAM GEOMETRY & MORPHOLOGICAL METRICS", fontsize=10, fontname="helv", color=NAVY)
        y += 18
        
        geom = inspection_data.get("geometry", {})
        mean_w = geom.get("mean_bead_width_mm", 0.0)
        std_w = geom.get("std_bead_width_mm", 0.0)
        continuity = geom.get("continuity_pct", 100.0)
        irreg = geom.get("surface_irregularity_index", 0.0)
        aff_area = geom.get("affected_area_pct", 0.0)
        seam_area = geom.get("total_seam_area_mm2", 0.0)

        # Draw 2-column key-value metrics table
        metrics = [
            ("Mean Bead Width:", f"{mean_w:.2f} mm", "Seam Continuity:", f"{continuity:.1f} %"),
            ("Width Variation (Std):", f"{std_w:.2f} mm", "Surface Irregularity:", f"{irreg:.1f} index"),
            ("Total Seam Area:", f"{seam_area:.2f} mm²", "Affected Defect Area:", f"{aff_area:.2f} %")
        ]

        row_y = y
        for row in metrics:
            page.draw_rect(pymupdf.Rect(40, row_y, 555, row_y + 18), color=LINE_COLOR, fill=LIGHT_BG if (row_y // 18) % 2 == 0 else (1,1,1))
            page.insert_text(pymupdf.Point(50, row_y + 13), row[0], fontsize=8.5, fontname="helv", color=DARK_GRAY)
            page.insert_text(pymupdf.Point(180, row_y + 13), row[1], fontsize=8.5, fontname="helv", color=NAVY)
            page.insert_text(pymupdf.Point(310, row_y + 13), row[2], fontsize=8.5, fontname="helv", color=DARK_GRAY)
            page.insert_text(pymupdf.Point(460, row_y + 13), row[3], fontsize=8.5, fontname="helv", color=NAVY)
            row_y += 18

        y = row_y + 15

        # Section 2: Defect Log Table
        page.insert_text(pymupdf.Point(40, y + 10), "2. IDENTIFIED SURFACE DEFECTS (OBJECT DETECTION & SEGMENTATION)", fontsize=10, fontname="helv", color=NAVY)
        y += 18

        # Table Header
        page.draw_rect(pymupdf.Rect(40, y, 555, y + 20), color=NAVY, fill=NAVY)
        page.insert_text(pymupdf.Point(50, y + 14), "#", fontsize=8, fontname="helv", color=(1, 1, 1))
        page.insert_text(pymupdf.Point(80, y + 14), "Defect Classification", fontsize=8, fontname="helv", color=(1, 1, 1))
        page.insert_text(pymupdf.Point(230, y + 14), "Confidence", fontsize=8, fontname="helv", color=(1, 1, 1))
        page.insert_text(pymupdf.Point(310, y + 14), "Severity", fontsize=8, fontname="helv", color=(1, 1, 1))
        page.insert_text(pymupdf.Point(390, y + 14), "Coordinates (x1,y1,x2,y2)", fontsize=8, fontname="helv", color=(1, 1, 1))
        y += 20

        defects = inspection_data.get("defects", [])
        if not defects:
            page.draw_rect(pymupdf.Rect(40, y, 555, y + 22), color=LINE_COLOR, fill=(1, 1, 1))
            page.insert_text(pymupdf.Point(50, y + 15), "No surface defects localized. Weld seam exhibits continuous homogenous pass.", fontsize=8.5, fontname="helv", color=(0.1, 0.5, 0.2))
            y += 24
        else:
            for idx, d in enumerate(defects[:5]): # Up to 5 defects listed in primary page
                page.draw_rect(pymupdf.Rect(40, y, 555, y + 18), color=LINE_COLOR, fill=(1, 1, 1) if idx % 2 == 0 else LIGHT_BG)
                page.insert_text(pymupdf.Point(50, y + 13), str(idx + 1), fontsize=8, fontname="helv", color=DARK_GRAY)
                page.insert_text(pymupdf.Point(80, y + 13), str(d.get("category", "Flaw")), fontsize=8, fontname="helv", color=DARK_GRAY)
                page.insert_text(pymupdf.Point(230, y + 13), f"{d.get('confidence', 0.0):.1%}", fontsize=8, fontname="helv", color=DARK_GRAY)
                page.insert_text(pymupdf.Point(310, y + 13), str(d.get("severity", "MEDIUM")), fontsize=8, fontname="helv", color=DARK_GRAY)
                coords = f"[{d.get('x1',0):.2f}, {d.get('y1',0):.2f}, {d.get('x2',0):.2f}, {d.get('y2',0):.2f}]"
                page.insert_text(pymupdf.Point(390, y + 13), coords, fontsize=8, fontname="helv", color=DARK_GRAY)
                y += 18

        y += 16

        # Section 3: Visual Inspection Evidence
        page.insert_text(pymupdf.Point(40, y + 10), "3. OPTICAL EVIDENCE & ANNOTATED HUD OVERLAY", fontsize=10, fontname="helv", color=NAVY)
        y += 18

        # Embed original & annotated images if available on disk
        orig_img_path = inspection_data.get("original_image_path")
        annot_img_path = inspection_data.get("annotated_image_path")

        img_box_h = 160
        img_box_w = 245

        if orig_img_path and os.path.exists(orig_img_path):
            try:
                page.insert_image(pymupdf.Rect(40, y, 40 + img_box_w, y + img_box_h), filename=orig_img_path)
                page.insert_text(pymupdf.Point(45, y + img_box_h + 12), "Figure 1: Preprocessed Seam Image", fontsize=7.5, fontname="helv", color=DARK_GRAY)
            except Exception:
                page.draw_rect(pymupdf.Rect(40, y, 40 + img_box_w, y + img_box_h), color=LINE_COLOR)

        if annot_img_path and os.path.exists(annot_img_path):
            try:
                page.insert_image(pymupdf.Rect(310, y, 310 + img_box_w, y + img_box_h), filename=annot_img_path)
                page.insert_text(pymupdf.Point(315, y + img_box_h + 12), "Figure 2: YOLO Defect BBoxes & Localization", fontsize=7.5, fontname="helv", color=DARK_GRAY)
            except Exception:
                page.draw_rect(pymupdf.Rect(310, y, 310 + img_box_w, y + img_box_h), color=LINE_COLOR)

        y += img_box_h + 24

        # Engineering Recommendation Box
        page.draw_rect(pymupdf.Rect(40, y, 555, y + 40), color=LINE_COLOR, fill=LIGHT_BG)
        page.insert_text(pymupdf.Point(50, y + 16), "ENGINEERING DISPOSITION & ADVISORY:", fontsize=8.5, fontname="helv", color=NAVY)
        rec = inspection_data.get("recommendation", "Part meets nominal visual standards.")
        page.insert_text(pymupdf.Point(50, y + 30), rec[:110], fontsize=8, fontname="helv", color=DARK_GRAY)

        # Footer
        page.insert_text(pymupdf.Point(40, 815), "WeldVision AI — Intelligent Quality Inspection System | Verified Digital Certification | ISO 5817", fontsize=7.5, fontname="helv", color=(0.5, 0.5, 0.5))

        doc.save(output_path)
        doc.close()
        return output_path
