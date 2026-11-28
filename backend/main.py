import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.database.database import init_db
from backend.models.yolo_detector import get_yolo_detector
from backend.utils.helpers import ensure_directories, STATIC_DIR, SAMPLE_IMAGES_DIR, WEIGHTS_DIR
from backend.api import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("\n[WeldVision AI] Initializing storage directories and database...")
    ensure_directories()
    init_db()

    print("[WeldVision AI] Loading YOLOv8 Surface Inspection Model & Weights...")
    detector = get_yolo_detector()
    print(f"[WeldVision AI] Model ready on device: {detector.device}. Model name: {detector.model_name}")

    yield
    print("[WeldVision AI] Shutting down WeldVision AI services.")

app = FastAPI(
    title="WeldVision AI — Intelligent Welding Quality Inspection System",
    description="Industry 4.0 Computer Vision backend for automated welding seam inspection, defect detection, geometry analysis, and ISO 5817 compliance grading.",
    version="2.1.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file mounts
ensure_directories()
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/sample_images", StaticFiles(directory=str(SAMPLE_IMAGES_DIR)), name="sample_images")
app.mount("/weights", StaticFiles(directory=str(WEIGHTS_DIR)), name="weights")

# API Router
app.include_router(api_router)

@app.get("/")
def root():
    return {
        "system": "WeldVision AI — Intelligent Welding Quality Inspection System",
        "version": "2.1.0",
        "status": "online",
        "standards": "ISO 5817 / AWS D1.1",
        "docs": "/docs"
    }

@app.get("/api/health")
def health_check():
    detector = get_yolo_detector()
    return {
        "status": "healthy",
        "system": "WeldVision AI",
        "device": str(detector.device).upper(),
        "model_loaded": detector.model is not None,
        "model_name": detector.model_name,
        "model_path": str(detector.weights_path),
        "classes": detector.model.names if detector.model else {},
        "db_status": "connected",
        "version": "2.1.0"
    }

@app.post("/api/reload-model")
def reload_model():
    detector = get_yolo_detector()
    detector._load_model()
    return {
        "status": "success",
        "model_name": detector.model_name,
        "device": detector.device
    }

if __name__ == "__main__":
    import uvicorn
    import sys

    port = 8000
    if "--port" in sys.argv:
        p_idx = sys.argv.index("--port") + 1
        if p_idx < len(sys.argv):
            port = int(sys.argv[p_idx])

    print(f"[WeldVision AI] Starting server on http://127.0.0.1:{port}...")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)
