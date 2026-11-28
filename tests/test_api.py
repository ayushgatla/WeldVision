import pytest
from fastapi.testclient import TestClient
from backend.main import app
from pathlib import Path

client = TestClient(app)

def test_health_check():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["system"] == "WeldVision AI"

def test_analytics_summary():
    res = client.get("/api/analytics/summary")
    assert res.status_code == 200
    data = res.json()
    assert "total_inspections" in data
    assert "pass_rate" in data
    assert "defect_distribution" in data

def test_model_metrics():
    res = client.get("/api/analytics/model-metrics")
    assert res.status_code == 200
    data = res.json()
    assert "models_benchmark" in data
    assert len(data["models_benchmark"]) >= 2
    assert "confusion_matrix" in data

def test_simulation_sample():
    res = client.get("/api/simulation/sample?defect_preference=random")
    assert res.status_code == 200
    data = res.json()
    assert "part_id" in data
    assert "verdict" in data
    assert "sorting_gate" in data
    assert "geometry" in data

def test_image_inspection_endpoint():
    sample_path = Path("sample_images/weld_defect_crack.jpg")
    if sample_path.exists():
        with open(sample_path, "rb") as f:
            res = client.post(
                "/api/inspect/image",
                files={"file": ("test_weld.jpg", f, "image/jpeg")},
                data={"quality_level": "B"}
            )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert "inspection_id" in data
        assert "verdict" in data
        assert "geometry" in data

        # Test PDF Report generation for this inspection
        insp_id = data["inspection_id"]
        pdf_res = client.get(f"/api/report/pdf/{insp_id}")
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
