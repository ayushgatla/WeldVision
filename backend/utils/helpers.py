import os
import cv2
import numpy as np
import base64
from pathlib import Path
from datetime import datetime

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
STATIC_DIR = BACKEND_DIR / "static"
UPLOADS_DIR = STATIC_DIR / "uploads"
ANNOTATED_DIR = STATIC_DIR / "annotated"
MASKS_DIR = STATIC_DIR / "masks"
REPORTS_DIR = STATIC_DIR / "reports"
WEIGHTS_DIR = PROJECT_ROOT / "weights"
SAMPLE_IMAGES_DIR = PROJECT_ROOT / "sample_images"

def ensure_directories():
    for d in [STATIC_DIR, UPLOADS_DIR, ANNOTATED_DIR, MASKS_DIR, REPORTS_DIR, WEIGHTS_DIR, SAMPLE_IMAGES_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def generate_inspection_id():
    now = datetime.utcnow()
    rand_suffix = np.random.randint(1000, 9999)
    return f"WELD-{now.strftime('%Y%m%d%H%M%S')}-{rand_suffix}"

def image_to_base64(image_np: np.ndarray) -> str:
    """Encodes BGR numpy image to base64 JPEG string"""
    _, buffer = cv2.imencode('.jpg', image_np, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return base64.b64encode(buffer).decode('utf-8')

def base64_to_image(base64_str: str) -> np.ndarray:
    """Decodes base64 string to BGR numpy image"""
    if "," in base64_str:
        base64_str = base64_str.split(",")[1]
    img_data = base64.b64decode(base64_str)
    np_arr = np.frombuffer(img_data, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    return img
