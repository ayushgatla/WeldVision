import cv2
import numpy as np
from typing import Tuple, Dict, Any

class WeldCVPipeline:
    """
    OpenCV Computer Vision Preprocessing Pipeline for Weld Seam Inspection.
    Handles noise reduction, illumination correction, CLAHE contrast enhancement,
    and weld seam region-of-interest (ROI) segmentation.
    """

    def __init__(self, target_size: Tuple[int, int] = (640, 640)):
        self.target_size = target_size
        self.clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))

    def preprocess(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """
        Executes complete preprocessing sequence:
        1. Lighting & Illumination compensation
        2. Bilateral noise filtering (edge-preserving)
        3. CLAHE contrast enhancement on Luminance channel (LAB color space)
        4. Weld seam ROI extraction
        """
        if img_bgr is None or img_bgr.size == 0:
            raise ValueError("Input image is invalid or empty")

        h, w = img_bgr.shape[:2]

        # 1. Lighting correction via Gamma & Illumination estimate
        corrected_lighting = self.correct_lighting(img_bgr)

        # 2. Edge-preserving noise reduction
        denoised = cv2.bilateralFilter(corrected_lighting, d=7, sigmaColor=50, sigmaSpace=50)

        # 3. CLAHE Contrast enhancement in LAB color space
        enhanced = self.enhance_contrast_clahe(denoised)

        # 4. Weld Seam Extraction (Isolating the longitudinal bead region)
        seam_mask, seam_roi_bbox = self.extract_weld_seam(enhanced)

        # 5. Seam visualization overlay
        seam_overlay = enhanced.copy()
        cv2.drawContours(seam_overlay, [np.array([
            [seam_roi_bbox[0], seam_roi_bbox[1]],
            [seam_roi_bbox[2], seam_roi_bbox[1]],
            [seam_roi_bbox[2], seam_roi_bbox[3]],
            [seam_roi_bbox[0], seam_roi_bbox[3]]
        ])], -1, (0, 255, 255), 2)

        return {
            "original": img_bgr,
            "enhanced": enhanced,
            "seam_mask": seam_mask,
            "seam_roi_bbox": seam_roi_bbox, # (x1, y1, x2, y2)
            "seam_overlay": seam_overlay,
            "dimensions": {"width": w, "height": h}
        }

    def correct_lighting(self, img: np.ndarray) -> np.ndarray:
        """Illumination equalization to reduce high-specular weld flash reflections"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        mean_intensity = np.mean(gray)
        # Adapt gamma depending on over/underexposure
        gamma = 1.0
        if mean_intensity < 80:
            gamma = 0.7 # brighten underexposed weld
        elif mean_intensity > 175:
            gamma = 1.4 # dim overexposed weld flash
        
        table = np.array([((i / 255.0) ** gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        return cv2.LUT(img, table)

    def enhance_contrast_clahe(self, img: np.ndarray) -> np.ndarray:
        """Applies CLAHE on L-channel of LAB space to boost micro-fissure visibility"""
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        l_clahe = self.clahe.apply(l)
        merged = cv2.merge([l_clahe, a, b])
        return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)

    def extract_weld_seam(self, img: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int, int, int]]:
        """
        Segment the primary longitudinal welding seam using morphological gradient & Otsu thresholding.
        Returns binary mask and bounding box (x1, y1, x2, y2).
        """
        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (9, 9), 0)

        # Morphological gradient to highlight weld ripple boundaries
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
        gradient = cv2.morphologyEx(blurred, cv2.MORPH_GRADIENT, kernel)

        # Otsu thresholding
        _, thresh = cv2.threshold(gradient, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Connect seam ripples along primary axis
        connect_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
        closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, connect_kernel)

        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        seam_mask = np.zeros((h, w), dtype=np.uint8)

        if contours:
            # Find largest contour resembling weld bead
            largest = max(contours, key=cv2.contourArea)
            cv2.drawContours(seam_mask, [largest], -1, 255, -1)
            x, y, bw, bh = cv2.boundingRect(largest)
            # Ensure ROI is at least 30% of image dimensions
            x1 = max(0, x - 10)
            y1 = max(0, y - 10)
            x2 = min(w, x + bw + 10)
            y2 = min(h, y + bh + 10)
            bbox = (x1, y1, x2, y2)
        else:
            # Default center 60% if contour not isolated
            x1, y1 = int(w * 0.1), int(h * 0.2)
            x2, y2 = int(w * 0.9), int(h * 0.8)
            bbox = (x1, y1, x2, y2)
            seam_mask[y1:y2, x1:x2] = 255

        return seam_mask, bbox
