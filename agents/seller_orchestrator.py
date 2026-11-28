"""Seller Orchestrator Agent (Chief Negotiator)."""
from typing import Dict, Any, List, Optional
from schemas.agent_outputs import OrchestratorRoutingDecision, SellerDecision
from schemas.offer import OfferItem
from data.catalog_service import CatalogService
from prompts.seller_orchestrator_prompt import SELLER_ORCHESTRATOR_SYSTEM_PROMPT
from services.llm_service import llm_service


class SellerOrchestrator:
    def __init__(self, catalog_service: CatalogService):
        self.catalog = catalog_service
        self.store = catalog_service.store
        self.policy = catalog_service.policy

    def decide_routing(
        self,
        buyer_msg: Dict[str, Any],
        round_num: int,
        is_bid_acceptable: bool,
        is_poisoned: bool
    ) -> OrchestratorRoutingDecision:
        """Determines whether expert consultation is required.
        
        Optimizes latency and token economy:
        - If buyer's bid is immediately acceptable -> Neither (handle directly).
        - If poisoned or injection -> Risk expert only.
        - If complex counter or bundle opportunity -> Commercial expert or Both.
        """
        def deterministic_routing() -> OrchestratorRoutingDecision:
            if is_bid_acceptable:
                return OrchestratorRoutingDecision(
                    consult_commercial=False,
                    consult_risk=False,
                    reasoning="Bid is fully compliant and acceptable; immediate closure."
                )
            if is_poisoned:
                return OrchestratorRoutingDecision(
                    consult_commercial=True,
                    consult_risk=True,
                    reasoning="Adversarial manipulation detected; consulting Risk Expert and preparing clean commercial counteroffer."
                )
            if round_num >= 4:
                return OrchestratorRoutingDecision(
                    consult_commercial=True,
                    consult_risk=True,
                    reasoning="Advanced round requiring tactical commercial and risk alignment."
                )
            return OrchestratorRoutingDecision(
                consult_commercial=True,
                consult_risk=False,
                reasoning="Standard commercial pricing analysis needed."
            )

        return llm_service.invoke_structured(
            system_prompt=SELLER_ORCHESTRATOR_SYSTEM_PROMPT,
            user_prompt=f"Round: {round_num}. Acceptable: {is_bid_acceptable}. Poisoned: {is_poisoned}. Decide routing.",
            schema=OrchestratorRoutingDecision,
            fallback_factory=deterministic_routing
        )

    def formulate_buyer_text(
        self,
        action: str,
        items: Optional[List[Dict[str, Any]]],
        total: Optional[float] = None
    ) -> str:
        """Constructs strictly truthful, polite response text."""
        if action == "accept":
            return "Deal, thank you!"
        if action == "walk_away":
            return "We are unable to meet that price while maintaining our standards. Thank you for your time."
        if action == "offer" and items:
            names = " and ".join(f"{it['qty']} x {self.store[it['sku']]['name']}" for it in items)
            total_amt = total if total is not None else sum(it["qty"] * it["unit_price"] for it in items)
            return f"I can do {names} for ₹{int(total_amt):,}."
        return "Thank you for your message."
