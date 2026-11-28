from typing import List, Dict, Any

class WeldDecisionEngine:
    """
    Industrial Quality Decision Engine for Welded Joints.
    Implements configurable thresholding inspired by ISO 5817:2023 (Quality Levels B, C, D)
    and AWS D1.1 structural welding requirements.

    Note: The engine flags visible surface flaws. NDT (radiographic/ultrasonic) validation
    is required for internal defects.
    """

    def __init__(self, quality_level: str = "B"):
        """
        :param quality_level: 'B' (Stringent / Aerospace / Pressure), 
                              'C' (Intermediate / Heavy Structural), 
                              'D' (Moderate / General Fabrication)
        """
        self.quality_level = quality_level.upper()
        self.thresholds = self._load_thresholds(self.quality_level)

    def _load_thresholds(self, level: str) -> Dict[str, Any]:
        configs = {
            "B": { # Stringent
                "max_defect_count": 0,
                "max_affected_area_pct": 0.5,
                "allow_surface_cracks": False,
                "allow_undercut": False,
                "max_porosity_count": 0,
                "min_continuity_pct": 98.0,
                "max_irregularity_index": 18.0,
                "critical_defects": ["Crack", "Hot crack", "Cold crack", "Lack of Fusion", "Burn Through"]
            },
            "C": { # Intermediate
                "max_defect_count": 1,
                "max_affected_area_pct": 2.0,
                "allow_surface_cracks": False,
                "allow_undercut": True, # shallow undercut permitted
                "max_porosity_count": 2,
                "min_continuity_pct": 92.0,
                "max_irregularity_index": 28.0,
                "critical_defects": ["Crack", "Hot crack", "Cold crack", "Burn Through"]
            },
            "D": { # Moderate
                "max_defect_count": 3,
                "max_affected_area_pct": 5.0,
                "allow_surface_cracks": False,
                "allow_undercut": True,
                "max_porosity_count": 5,
                "min_continuity_pct": 85.0,
                "max_irregularity_index": 40.0,
                "critical_defects": ["Crack", "Hot crack", "Cold crack"]
            }
        }
        return configs.get(level, configs["B"])

    def evaluate(self, detections: List[Dict[str, Any]], geometry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluates detection bounding boxes and geometry metrics against criteria.
        Returns:
            - status: "ACCEPTABLE" | "REVIEW_REQUIRED" | "REJECTED"
            - severity_score: float 0-100
            - iso_standard_grade: "ISO 5817 Level B" | "Level C" | "Level D" | "Non-Compliant"
            - violations: list of specific failure reasons
            - recommendation: actionable guidance for welding technician
        """
        violations = []
        warnings = []
        severity_points = 0.0

        defect_count = len(detections)
        affected_area_pct = geometry.get("affected_area_pct", 0.0)
        continuity_pct = geometry.get("continuity_pct", 100.0)
        irregularity = geometry.get("surface_irregularity_index", 0.0)

        # 1. Evaluate Defect Categories
        has_critical = False
        porosity_count = 0
        undercut_count = 0
        spatter_count = 0

        for d in detections:
            cat = d.get("category", "Defect")
            conf = d.get("confidence", 0.0)

            if any(crit.lower() in cat.lower() for crit in self.thresholds["critical_defects"]):
                has_critical = True
                violations.append(f"Critical defect identified: {cat} (Confidence: {conf:.1%})")
                severity_points += 60.0

            elif "porosity" in cat.lower():
                porosity_count += 1
                severity_points += 15.0

            elif "undercut" in cat.lower():
                undercut_count += 1
                severity_points += 20.0

            elif "spatter" in cat.lower():
                spatter_count += 1
                severity_points += 8.0

            else:
                severity_points += 12.0

        # Porosity limits
        if porosity_count > self.thresholds["max_porosity_count"]:
            violations.append(f"Porosity count ({porosity_count}) exceeds ISO Level {self.quality_level} allowance ({self.thresholds['max_porosity_count']})")

        # Undercut limits
        if undercut_count > 0 and not self.thresholds["allow_undercut"]:
            violations.append(f"Undercut detected ({undercut_count}), prohibited in stringent Level {self.quality_level}")

        # 2. Geometric evaluations
        if affected_area_pct > self.thresholds["max_affected_area_pct"]:
            violations.append(f"Total defect area ({affected_area_pct:.2f}%) exceeds maximum limit ({self.thresholds['max_affected_area_pct']}%)")
            severity_points += min(30.0, affected_area_pct * 8.0)

        if continuity_pct < self.thresholds["min_continuity_pct"]:
            warnings.append(f"Bead continuity ({continuity_pct:.1f}%) is below nominal threshold ({self.thresholds['min_continuity_pct']}%)")
            severity_points += (100.0 - continuity_pct) * 0.8

        if irregularity > self.thresholds["max_irregularity_index"]:
            warnings.append(f"Bead surface irregularity ({irregularity:.1f}) exceeds acceptable tolerance ({self.thresholds['max_irregularity_index']})")
            severity_points += 15.0

        # Cap severity score at 100
        severity_score = round(min(100.0, max(0.0, severity_points)), 1)

        # 3. Determine Overall Decision
        if has_critical or len(violations) >= 2 or severity_score >= 60.0:
            status = "REJECTED"
            iso_grade = "Non-Compliant"
            recommendation = "REJECT PART: Critical flaw or severe specification breach. Grind out defect and re-weld or scrap part."
            sorting_gate = "GATE_3_SCRAP"
        elif len(violations) == 1 or len(warnings) > 0 or (25.0 <= severity_score < 60.0):
            status = "REVIEW_REQUIRED"
            iso_grade = f"Level D (Marginal for Level {self.quality_level})"
            recommendation = "HOLD FOR REVIEW: Visual indications require manual inspector verification, secondary NDT, or mechanical dressing."
            sorting_gate = "GATE_2_REWORK"
        else:
            status = "ACCEPTABLE"
            iso_grade = f"ISO 5817 Level {self.quality_level}"
            recommendation = "ACCEPT: Weld seam satisfies geometric and visual defect acceptance criteria for selected quality tier."
            sorting_gate = "GATE_1_DISPATCH"

        return {
            "status": status,
            "quality_level_applied": self.quality_level,
            "iso_standard_grade": iso_grade,
            "severity_score": severity_score,
            "sorting_gate": sorting_gate,
            "violations": violations,
            "warnings": warnings,
            "recommendation": recommendation,
            "summary_metrics": {
                "defect_count": defect_count,
                "porosity_count": porosity_count,
                "undercut_count": undercut_count,
                "spatter_count": spatter_count,
                "affected_area_pct": affected_area_pct,
                "continuity_pct": continuity_pct,
                "surface_irregularity": irregularity
            }
        }
