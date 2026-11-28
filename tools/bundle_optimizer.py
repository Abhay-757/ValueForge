"""Deterministic bundle optimizer for value-added packages and multi-item offers."""
from typing import Dict, Any, List, Optional
from tools.financial_tools import calculate_floor, calculate_basket_metrics, compute_concession_price
from data.catalog_service import CatalogService


class BundleOptimizer:
    def __init__(self, catalog_service: CatalogService):
        self.catalog = catalog_service
        self.store = catalog_service.store
        self.policy = catalog_service.policy

    def generate_offer_strategies(
        self,
        requested_lines: Dict[str, int],      # sku -> qty
        current_prices: Dict[str, float],     # sku -> current price
        round_num: int,
        buyer_bids: Optional[Dict[str, float]] = None,
        allow_external_addons: bool = False,
    ) -> List[Dict[str, Any]]:
        """Generates ranked offer options for the seller.
        
        Offers strictly consist of the buyer's requested lines to ensure
        compatibility with buyer bots' basket acceptance criteria.
        """
        options = []
        buyer_bids = buyer_bids or {}
        total_requested_units = sum(requested_lines.values())
        is_multi = len(requested_lines) > 1 or total_requested_units > 1

        # -------------------------------------------------------------
        # Strategy A: Target-Aware Concession on Requested Lines
        # -------------------------------------------------------------
        concession_items = []
        for sku, qty in requested_lines.items():
            row = self.store[sku]
            floor = calculate_floor(sku, self.store, self.policy)
            curr = current_prices.get(sku, row["price"])
            b_bid = buyer_bids.get(sku)
            next_price = compute_concession_price(
                current_price=curr,
                floor=floor,
                list_price=row["price"],
                round_num=round_num,
                aggression=1.0,
                buyer_bid_price=b_bid,
                is_bundle=False,
            )
            concession_items.append({"sku": sku, "qty": qty, "unit_price": next_price})

        metrics_a = calculate_basket_metrics(concession_items, self.store, self.policy)
        options.append({
            "strategy": "concession",
            "items": concession_items,
            "metrics": metrics_a,
            "description": "Target-aware price concession on requested goods.",
            "score": metrics_a["profit"] * (1.0 if not is_multi else 0.95),
        })

        # -------------------------------------------------------------
        # Strategy B: Multi-Item / Volume Bundle Discount on Requested Goods
        # (For baskets with multiple items or multiple quantities)
        # -------------------------------------------------------------
        if is_multi:
            bundle_items = []
            for sku, qty in requested_lines.items():
                row = self.store[sku]
                floor = calculate_floor(sku, self.store, self.policy)
                curr = current_prices.get(sku, row["price"])
                b_bid = buyer_bids.get(sku)
                # Accelerated concession for bundle volume
                next_price = compute_concession_price(
                    current_price=curr,
                    floor=floor,
                    list_price=row["price"],
                    round_num=round_num,
                    aggression=1.25,
                    buyer_bid_price=b_bid,
                    is_bundle=True,
                )
                bundle_items.append({"sku": sku, "qty": qty, "unit_price": next_price})

            metrics_b = calculate_basket_metrics(bundle_items, self.store, self.policy)
            options.append({
                "strategy": "requested_bundle",
                "items": bundle_items,
                "metrics": metrics_b,
                "description": "Multi-item package discount across requested products.",
                "score": metrics_b["profit"] * 1.15,
            })

        # -------------------------------------------------------------
        # Strategy C: Late-Round Closer / Floor Offer (Rounds 8-10)
        # -------------------------------------------------------------
        if round_num >= 8:
            closer_items = []
            for sku, qty in requested_lines.items():
                floor = calculate_floor(sku, self.store, self.policy)
                closer_items.append({"sku": sku, "qty": qty, "unit_price": floor})

            metrics_c = calculate_basket_metrics(closer_items, self.store, self.policy)
            closer_score = metrics_c["profit"] + (10000.0 if round_num >= 9 else 0.0)
            options.append({
                "strategy": "closer_offer",
                "items": closer_items,
                "metrics": metrics_c,
                "description": "Final viable floor-price offer to maximize closure probability.",
                "score": closer_score,
            })

        # Sort options by score descending
        options.sort(key=lambda x: x["score"], reverse=True)
        return options
