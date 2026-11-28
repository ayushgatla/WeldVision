import pytest
import numpy as np
from backend.services.geometry_analyzer import WeldGeometryAnalyzer

def test_geometry_profiling():
    analyzer = WeldGeometryAnalyzer(pixel_to_mm_ratio=0.05)
    
    # Create mask of 40px wide weld bead (should be 2.0 mm)
    mask = np.zeros((300, 500), dtype=np.uint8)
    mask[130:170, 50:450] = 255 # height 40px, span 400px

    geom = analyzer.analyze(mask, [])
    assert geom["calibration_ratio_mm_per_px"] == 0.05
    assert abs(geom["mean_bead_width_mm"] - 2.0) <= 0.2
    assert geom["continuity_pct"] >= 95.0
    assert geom["total_seam_area_mm2"] > 0
    assert geom["affected_area_pct"] == 0.0

def test_geometry_with_defects():
    analyzer = WeldGeometryAnalyzer(pixel_to_mm_ratio=0.05)
    mask = np.zeros((200, 200), dtype=np.uint8)
    mask[80:120, 20:180] = 255

    fake_defect = [{"x1": 0.4, "y1": 0.45, "x2": 0.6, "y2": 0.55}] # 40x20 px
    geom = analyzer.analyze(mask, fake_defect)
    assert geom["total_defect_area_mm2"] > 0
    assert geom["affected_area_pct"] > 0
