"""Commercial Strategy Expert Agent."""
from typing import Dict, Any, List, Optional
from schemas.agent_outputs import CommercialRecommendation
from schemas.offer import OfferItem
from tools.bundle_optimizer import BundleOptimizer
from data.catalog_service import CatalogService
from prompts.commercial_expert_prompt import COMMERCIAL_EXPERT_SYSTEM_PROMPT
from services.llm_service import llm_service


class CommercialExpert:
    def __init__(self, catalog_service: CatalogService):
        self.catalog = catalog_service
        self.store = catalog_service.store
        self.policy = catalog_service.policy
        self.bundle_optimizer = BundleOptimizer(catalog_service)

    def analyze(
        self,
        requested_lines: Dict[str, int],
        current_prices: Dict[str, float],
        round_num: int,
        buyer_bids: Optional[Dict[str, float]] = None,
        allow_bundles: bool = True
    ) -> CommercialRecommendation:
        """Produces a structured commercial recommendation."""
        # 1. Generate mathematically verified strategy candidates
        candidates = self.bundle_optimizer.generate_offer_strategies(
            requested_lines=requested_lines,
            current_prices=current_prices,
            round_num=round_num,
            buyer_bids=buyer_bids,
            allow_external_addons=allow_bundles
        )

        def deterministic_fallback() -> CommercialRecommendation:
            if not candidates:
                return CommercialRecommendation(
                    strategy="walk_away",
                    suggested_items=[],
                    reasoning="No sellable items in stock."
                )

            # Choose highest scoring option
            best = candidates[0]
            items = [OfferItem(sku=it["sku"], qty=it["qty"], unit_price=it["unit_price"]) for it in best["items"]]
            metrics = best["metrics"]
            return CommercialRecommendation(
                strategy=best["strategy"],
                suggested_items=items,
                suggested_total=metrics["revenue"],
                estimated_cost=metrics["cost"],
                estimated_profit=metrics["profit"],
                margin_ratio=metrics["margin_ratio"],
                bundle_offered=(len(items) > len(requested_lines)),
                reasoning=best["description"],
                confidence=0.95
            )

        # 2. Invoke LLM if available or execute fallback
        return llm_service.invoke_structured(
            system_prompt=COMMERCIAL_EXPERT_SYSTEM_PROMPT,
            user_prompt=f"Round: {round_num}. Requested lines: {requested_lines}. Strategy candidates: {candidates}",
            schema=CommercialRecommendation,
            fallback_factory=deterministic_fallback
        )
