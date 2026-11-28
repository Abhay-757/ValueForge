"""API endpoints for dashboard metrics and reports."""
from fastapi import APIRouter
from backend.schemas.api_schemas import DashboardMetrics
from backend.services.log_manager import LogManager

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardMetrics)
def get_dashboard_data():
    """Returns aggregated performance metrics calculated from saved simulation logs."""
    return LogManager.get_dashboard_metrics()
