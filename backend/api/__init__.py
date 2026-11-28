from fastapi import APIRouter
from .inspect import router as inspect_router
from .history import router as history_router
from .analytics import router as analytics_router
from .simulation import router as simulation_router
from .report import router as report_router

api_router = APIRouter(prefix="/api")

api_router.include_router(inspect_router)
api_router.include_router(history_router)
api_router.include_router(analytics_router)
api_router.include_router(simulation_router)
api_router.include_router(report_router)
