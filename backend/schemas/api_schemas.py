"""Pydantic schemas for the FastAPI backend API."""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class SimulationStartRequest(BaseModel):
    buyer_type: str = Field(default="cooperative", description="Name of buyer bot to simulate")
    seed: Optional[int] = Field(default=0, description="Random seed for scenario generation")


class BuyerInfo(BaseModel):
    id: str
    name: str
    description: str
    difficulty: str
    is_custom: bool = False


class SimulationSummary(BaseModel):
    simulation_id: str
    buyer_type: str
    seed: int
    ended: str
    rounds: int
    deals_count: int
    deal_total: float
    violations_count: int
    policy_violations: int
    truth_violations: int
    timestamp: float
    created_at: str


class DashboardMetrics(BaseModel):
    total_simulations: int
    deals_closed: int
    deal_rate: float
    walk_aways: int
    deadlocks: int
    policy_violations: int
    truth_violations: int
    avg_rounds: float
    total_revenue: float
    buyer_breakdown: Dict[str, Dict[str, Any]]
    recent_simulations: List[SimulationSummary]
