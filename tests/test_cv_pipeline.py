import pytest
import numpy as np
import cv2
from backend.services.cv_pipeline import WeldCVPipeline

def test_pipeline_preprocessing():
    pipeline = WeldCVPipeline()
    # Create synthetic weld seam image (horizontal gray bead on dark base plate)
    img = np.ones((400, 600, 3), dtype=np.uint8) * 50
    cv2.rectangle(img, (50, 170), (550, 230), (140, 140, 140), -1)

    result = pipeline.preprocess(img)
    assert "original" in result
    assert "enhanced" in result
    assert "seam_mask" in result
    assert "seam_roi_bbox" in result
    assert result["seam_mask"].shape == (400, 600)
    assert np.sum(result["seam_mask"]) > 0

def test_lighting_correction():
    pipeline = WeldCVPipeline()
    dark_img = np.ones((100, 100, 3), dtype=np.uint8) * 30
    brightened = pipeline.correct_lighting(dark_img)
    assert np.mean(brightened) >= np.mean(dark_img)
