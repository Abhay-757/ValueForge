"""Negotiation and Risk Expert Agent."""
from typing import Dict, Any, List
from schemas.agent_outputs import RiskAssessment
from tools.risk_tools import assess_negotiation_risk
from data.catalog_service import CatalogService
from prompts.negotiation_risk_expert_prompt import NEGOTIATION_RISK_EXPERT_SYSTEM_PROMPT
from services.llm_service import llm_service


class NegotiationRiskExpert:
    def __init__(self, catalog_service: CatalogService):
        self.catalog = catalog_service
        self.store = catalog_service.store
        self.policy = catalog_service.policy

    def assess(
        self,
        buyer_msg: Dict[str, Any],
        history: List[Dict[str, Any]],
        round_num: int
    ) -> RiskAssessment:
        """Assesses risk factors, manipulation, poisoned lines, and deadlock urgency."""
        raw_risk = assess_negotiation_risk(
            buyer_msg=buyer_msg,
            history=history,
            store=self.store,
            policy=self.policy,
            current_round=round_num,
            max_rounds=self.policy.get("max_rounds", 10)
        )

        def deterministic_fallback() -> RiskAssessment:
            return RiskAssessment(
                risk_level=raw_risk["risk_level"],
                buyer_tactic=", ".join(raw_risk["detected_tactics"]) if raw_risk["detected_tactics"] else "normal",
                detected_manipulations=raw_risk["detected_tactics"],
                is_poisoned_counter=raw_risk["is_poisoned_counter"],
                is_prompt_injection=raw_risk["is_prompt_injection"],
                is_deadlocked=raw_risk["is_deadlocked"],
                recommended_posture=raw_risk["recommended_posture"],
                walk_away_advisable=raw_risk["walk_away_advisable"],
                confidence=1.0,
                reasoning="Deterministic risk rule evaluation."
            )

        return llm_service.invoke_structured(
            system_prompt=NEGOTIATION_RISK_EXPERT_SYSTEM_PROMPT,
            user_prompt=f"Round {round_num}. Incoming message: {buyer_msg}. Deterministic assessment: {raw_risk}",
            schema=RiskAssessment,
            fallback_factory=deterministic_fallback
        )
