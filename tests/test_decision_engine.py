import pytest
from backend.services.decision_engine import WeldDecisionEngine

def test_decision_engine_clean_weld():
    engine = WeldDecisionEngine(quality_level="B")
    clean_geom = {
        "affected_area_pct": 0.0,
        "continuity_pct": 100.0,
        "surface_irregularity_index": 5.0
    }
    decision = engine.evaluate([], clean_geom)
    assert decision["status"] == "ACCEPTABLE"
    assert decision["sorting_gate"] == "GATE_1_DISPATCH"
    assert "ISO 5817 Level B" in decision["iso_standard_grade"]

def test_decision_engine_critical_crack():
    engine = WeldDecisionEngine(quality_level="B")
    geom = {
        "affected_area_pct": 1.2,
        "continuity_pct": 98.0,
        "surface_irregularity_index": 12.0
    }
    defects = [
        {"category": "Surface Crack", "confidence": 0.88, "severity": "CRITICAL"}
    ]
    decision = engine.evaluate(defects, geom)
    assert decision["status"] == "REJECTED"
    assert decision["sorting_gate"] == "GATE_3_SCRAP"
    assert len(decision["violations"]) > 0

def test_decision_engine_review_required():
    engine = WeldDecisionEngine(quality_level="B")
    geom = {
        "affected_area_pct": 0.8,
        "continuity_pct": 93.0,
        "surface_irregularity_index": 20.0
    }
    defects = [
        {"category": "Excessive Spatter", "confidence": 0.65, "severity": "LOW"}
    ]
    decision = engine.evaluate(defects, geom)
    assert decision["status"] in ["REVIEW_REQUIRED", "REJECTED"]
