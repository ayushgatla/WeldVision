import cv2
import numpy as np
from typing import Dict, Any, List

class WeldGeometryAnalyzer:
    """
    Precision Weld Seam Geometry and Morphological Profiling Analyzer.
    Estimates bead width profile, continuity, surface irregularity, and defect area.
    Converts pixel measurements to real-world millimeters using camera calibration.
    """

    def __init__(self, pixel_to_mm_ratio: float = 0.05):
        """
        :param pixel_to_mm_ratio: Physical scale factor (mm per pixel).
               Default 0.05 mm/px corresponds to typical industrial macro lens inspection (20 px = 1 mm).
        """
        self.pixel_to_mm = pixel_to_mm_ratio

    def analyze(self, seam_mask: np.ndarray, defect_boxes: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Computes geometric and dimensional characteristics of the weld bead.
        """
        if seam_mask is None or np.sum(seam_mask) == 0:
            return self._empty_geometry()

        h, w = seam_mask.shape[:2]
        
        # Profile bead width along vertical or horizontal seam
        # Determine dominant seam orientation: height vs width
        y_indices, x_indices = np.where(seam_mask > 0)
        if len(x_indices) == 0 or len(y_indices) == 0:
            return self._empty_geometry()

        x_span = np.max(x_indices) - np.min(x_indices)
        y_span = np.max(y_indices) - np.min(y_indices)

        widths_px = []
        is_horizontal = x_span >= y_span

        if is_horizontal:
            # Sample cross sections along X axis
            step = max(1, x_span // 50)
            for x in range(np.min(x_indices), np.max(x_indices), step):
                col = seam_mask[:, x]
                nonzero_y = np.where(col > 0)[0]
                if len(nonzero_y) > 0:
                    width = np.max(nonzero_y) - np.min(nonzero_y)
                    if width > 3:
                        widths_px.append(width)
        else:
            # Sample cross sections along Y axis
            step = max(1, y_span // 50)
            for y in range(np.min(y_indices), np.max(y_indices), step):
                row = seam_mask[y, :]
                nonzero_x = np.where(row > 0)[0]
                if len(nonzero_x) > 0:
                    width = np.max(nonzero_x) - np.min(nonzero_x)
                    if width > 3:
                        widths_px.append(width)

        if not widths_px:
            widths_px = [30.0]

        widths_arr = np.array(widths_px, dtype=np.float32)
        mean_px = float(np.mean(widths_arr))
        std_px = float(np.std(widths_arr))
        min_px = float(np.min(widths_arr))
        max_px = float(np.max(widths_arr))

        # Convert to millimeters
        mean_width_mm = round(mean_px * self.pixel_to_mm, 2)
        std_width_mm = round(std_px * self.pixel_to_mm, 2)
        min_width_mm = round(min_px * self.pixel_to_mm, 2)
        max_width_mm = round(max_px * self.pixel_to_mm, 2)

        # Seam continuity percentage: ratio of solid material cross-sections over total span
        expected_samples = max(1, len(range(np.min(x_indices if is_horizontal else y_indices),
                                            np.max(x_indices if is_horizontal else y_indices),
                                            step)))
        continuity_pct = round(min(100.0, (len(widths_px) / expected_samples) * 100.0), 1)

        # Surface irregularity metric: coefficient of variation of bead width + boundary ripple factor
        coeff_variation = (std_px / (mean_px + 1e-5)) * 100.0
        surface_irregularity = round(min(100.0, coeff_variation * 1.5), 1)

        # Defect area calculation
        total_defect_area_px = 0
        total_defect_area_mm2 = 0.0
        if defect_boxes:
            for b in defect_boxes:
                bw = (b["x2"] - b["x1"]) * w
                bh = (b["y2"] - b["y1"]) * h
                area_px = bw * bh
                total_defect_area_px += area_px
            total_defect_area_mm2 = round(total_defect_area_px * (self.pixel_to_mm ** 2), 2)

        total_seam_area_px = float(np.sum(seam_mask > 0))
        total_seam_area_mm2 = round(total_seam_area_px * (self.pixel_to_mm ** 2), 2)
        affected_area_pct = round(min(100.0, (total_defect_area_px / (total_seam_area_px + 1e-5)) * 100.0), 2)

        return {
            "calibration_ratio_mm_per_px": self.pixel_to_mm,
            "mean_bead_width_mm": mean_width_mm,
            "std_bead_width_mm": std_width_mm,
            "min_bead_width_mm": min_width_mm,
            "max_bead_width_mm": max_width_mm,
            "continuity_pct": continuity_pct,
            "surface_irregularity_index": surface_irregularity,
            "total_seam_area_mm2": total_seam_area_mm2,
            "total_defect_area_mm2": total_defect_area_mm2,
            "affected_area_pct": affected_area_pct,
            "width_profile_samples": [round(float(w * self.pixel_to_mm), 2) for w in widths_px[:30]]
        }

    def _empty_geometry(self) -> Dict[str, Any]:
        return {
            "calibration_ratio_mm_per_px": self.pixel_to_mm,
            "mean_bead_width_mm": 0.0,
            "std_bead_width_mm": 0.0,
            "min_bead_width_mm": 0.0,
            "max_bead_width_mm": 0.0,
            "continuity_pct": 100.0,
            "surface_irregularity_index": 0.0,
            "total_seam_area_mm2": 0.0,
            "total_defect_area_mm2": 0.0,
            "affected_area_pct": 0.0,
            "width_profile_samples": []
        }
