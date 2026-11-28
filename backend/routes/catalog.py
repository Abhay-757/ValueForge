"""API endpoints for querying store products and inventory."""
from fastapi import APIRouter
from typing import List, Dict, Any
from backend.services.simulation_engine import SimulationRunner

router = APIRouter(prefix="/api/products", tags=["Catalog"])
runner = SimulationRunner()


@router.get("", response_model=List[Dict[str, Any]])
def list_products():
    """Returns store catalog products with categories, pricing, and stock."""
    return list(runner.store.values())
