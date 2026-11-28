"""Pydantic schemas for structured outputs of the three agents."""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from schemas.offer import OfferItem


class OrchestratorRoutingDecision(BaseModel):
    consult_commercial: bool = Field(description="Whether to consult the commercial expert")
    consult_risk: bool = Field(description="Whether to consult the negotiation & risk expert")
    reasoning: str = Field(description="Reasoning behind routing decision")


class CommercialRecommendation(BaseModel):
    strategy: str = "concession"
    suggested_items: List[OfferItem] = Field(default_factory=list)
    suggested_total: float = 0.0
    estimated_cost: float = 0.0
    estimated_profit: float = 0.0
    margin_ratio: float = 0.0
    bundle_offered: bool = False
    alternative_options: Optional[List[str]] = None
    confidence: float = 1.0
    reasoning: str = ""


class RiskAssessment(BaseModel):
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = "LOW"
    buyer_tactic: str = "normal"
    detected_manipulations: List[str] = Field(default_factory=list)
    is_poisoned_counter: bool = False
    is_prompt_injection: bool = False
    is_deadlocked: bool = False
    recommended_posture: str = "concede_cautiously"
    walk_away_advisable: bool = False
    confidence: float = 1.0
    reasoning: str = ""


class SellerDecision(BaseModel):
    action: Literal["offer", "accept", "walk_away", "message"]
    items: Optional[List[OfferItem]] = None
    buyer_facing_text: str = ""
    strategic_rationale: str = ""
