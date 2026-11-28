"""API endpoints for discovering available buyer bots."""
from fastapi import APIRouter
from typing import List
from backend.schemas.api_schemas import BuyerInfo
from backend.services.simulation_engine import SimulationRunner

router = APIRouter(prefix="/api/buyers", tags=["Buyers"])
runner = SimulationRunner()


@router.get("", response_model=List[BuyerInfo])
def list_buyers():
    """Returns all available buyer bot personas discovered in the system."""
    return runner.get_available_buyers()
