import os
import cv2
import numpy as np
import torch
from pathlib import Path
from typing import List, Dict, Any, Tuple
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
WEIGHTS_DIR = PROJECT_ROOT / "weights"

class WeldYOLODetector:
    """
    Ultralytics YOLOv8 detector tailored for surface welding defect localization.
    Supports both primary fine-tuned model and baseline comparison model.
    """

    def __init__(self, weights_path: str = None, conf_threshold: float = 0.25, iou_threshold: float = 0.45):
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        if weights_path is None:
            weights_path = str(WEIGHTS_DIR / "best.pt")
        
        self.weights_path = weights_path
        self.model = None
        self.model_name = "YOLOv8s-FineTuned-Weld"
        self._load_model()

    def _load_model(self):
        try:
            if os.path.exists(self.weights_path):
                print(f"[WeldYOLO] Loading trained weights from {self.weights_path} on {self.device}...")
                self.model = YOLO(self.weights_path)
                self.model.to(self.device)
                print(f"[WeldYOLO] Model loaded. Classes: {self.model.names}")
            else:
                print(f"[WeldYOLO] Weights not found at {self.weights_path}. Initializing yolov8n baseline...")
                self.model = YOLO("yolov8n.pt")
                self.model_name = "YOLOv8n-Baseline"
        except Exception as e:
            print(f"[WeldYOLO] Error loading model: {e}. Fallback to yolov8n...")
            self.model = YOLO("yolov8n.pt")
            self.model_name = "YOLOv8n-Baseline"

    def detect(self, img_bgr: np.ndarray) -> Tuple[List[Dict[str, Any]], np.ndarray]:
        """
        Runs object detection on input frame.
        Returns:
            - List of detected defects with bounding boxes, category, confidence, and severity
            - Annotated BGR image with drawn bounding boxes and labels
        """
        if img_bgr is None or img_bgr.size == 0:
            return [], np.zeros((100, 100, 3), dtype=np.uint8)

        h, w = img_bgr.shape[:2]
        annotated = img_bgr.copy()
        detections = []

        results = self.model.predict(
            source=img_bgr,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            device=self.device,
            verbose=False
        )

        # Mapping for raw classes to domain defect taxonomy
        # Trained model has: {0: 'Bad Weld', 1: 'Good Weld', 2: 'Defect'}
        class_names = self.model.names

        for r in results:
            boxes = r.boxes
            if boxes is None:
                continue

            for box in boxes:
                cls_id = int(box.cls[0].item())
                raw_label = class_names.get(cls_id, f"Class_{cls_id}")
                conf = float(box.conf[0].item())
                xyxy = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])

                # Determine refined defect category based on morphology and labels
                box_w = x2 - x1
                box_h = y2 - y1
                aspect_ratio = max(box_w, box_h) / (min(box_w, box_h) + 1e-5)

                if raw_label.lower() == "good weld":
                    category = "Good Weld Seam"
                    severity = "LOW"
                    color = (0, 200, 0) # Green
                elif "bad" in raw_label.lower() or "defect" in raw_label.lower():
                    # Subclassify defect category based on geometric aspect ratio and size
                    if aspect_ratio > 3.0:
                        category = "Crack / Hot Tear"
                        severity = "CRITICAL"
                        color = (0, 0, 255) # Red
                    elif box_w < 35 and box_h < 35:
                        category = "Porosity / Gas Pocket"
                        severity = "MEDIUM"
                        color = (0, 165, 255) # Orange
                    elif aspect_ratio > 1.8:
                        category = "Undercut / Groove"
                        severity = "HIGH"
                        color = (0, 69, 255) # Red-Orange
                    elif box_w < 20 and box_h < 20:
                        category = "Excessive Spatter"
                        severity = "LOW"
                        color = (0, 230, 255) # Amber
                    else:
                        category = "Surface Irregularity / Lack of Fusion"
                        severity = "HIGH"
                        color = (0, 0, 220)
                else:
                    category = raw_label
                    severity = "MEDIUM"
                    color = (255, 100, 0)

                # Append normalized coordinates
                det_record = {
                    "category": category,
                    "confidence": round(conf, 4),
                    "severity": severity,
                    "raw_class": raw_label,
                    "x1": round(x1 / w, 4),
                    "y1": round(y1 / h, 4),
                    "x2": round(x2 / w, 4),
                    "y2": round(y2 / h, 4),
                    "pixel_box": [int(x1), int(y1), int(x2), int(y2)],
                    "width_px": round(box_w, 1),
                    "height_px": round(box_h, 1)
                }

                # Only include defects (not 'Good Weld Seam') in defect records list
                if category != "Good Weld Seam":
                    detections.append(det_record)

                # Draw bounding box on annotated image
                ix1, iy1, ix2, iy2 = int(x1), int(y1), int(x2), int(y2)
                cv2.rectangle(annotated, (ix1, iy1), (ix2, iy2), color, 2)
                
                # Tag text overlay with background pill
                label_txt = f"{category} ({conf:.1%})"
                (tw, th), _ = cv2.getTextSize(label_txt, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(annotated, (ix1, max(0, iy1 - 20)), (ix1 + tw + 6, max(20, iy1)), color, -1)
                cv2.putText(annotated, label_txt, (ix1 + 3, max(15, iy1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

        return detections, annotated

# Singleton instance accessor
_detector_instance = None

def get_yolo_detector() -> WeldYOLODetector:
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = WeldYOLODetector()
    return _detector_instance
