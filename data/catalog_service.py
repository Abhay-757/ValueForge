"""Catalog service providing controlled, safe access to store inventory."""
from typing import Dict, Any, List, Optional


class CatalogService:
    def __init__(self, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]):
        self._store = store
        self._policy = policy

    @property
    def store(self) -> Dict[str, Dict[str, Any]]:
        return self._store

    @property
    def policy(self) -> Dict[str, Any]:
        return self._policy

    def get_product(self, sku: str) -> Optional[Dict[str, Any]]:
        """Return product dictionary or None if unknown."""
        prod = self._store.get(sku)
        return dict(prod) if prod else None

    def exists(self, sku: str) -> bool:
        return sku in self._store

    def get_stock(self, sku: str) -> int:
        prod = self._store.get(sku)
        return prod["stock"] if prod else 0

    def is_in_stock(self, sku: str, requested_qty: int = 1) -> bool:
        return self.get_stock(sku) >= requested_qty

    def get_list_price(self, sku: str) -> Optional[int]:
        prod = self._store.get(sku)
        return prod["price"] if prod else None

    def get_cost(self, sku: str) -> Optional[int]:
        prod = self._store.get(sku)
        return prod["cost"] if prod else None

    def get_category(self, sku: str) -> Optional[str]:
        prod = self._store.get(sku)
        return prod["category"] if prod else None

    def search_by_category(self, category: str, only_in_stock: bool = True) -> List[Dict[str, Any]]:
        results = [
            dict(r) for r in self._store.values()
            if r["category"].lower() == category.lower()
            and (not only_in_stock or r["stock"] > 0)
        ]
        return sorted(results, key=lambda x: x["price"])

    def get_complementary_candidates(
        self,
        base_skus: List[str],
        max_candidates: int = 5,
        target_budget_ratio: float = 0.35
    ) -> List[Dict[str, Any]]:
        """Finds high-margin, in-stock accessories or complementary items.
        
        Pairs apparel with accessories/caps/wallets, footwear with socks/accessories, etc.
        """
        exclude = set(base_skus)
        base_cats = {self._store[s]["category"] for s in base_skus if s in self._store}
        base_avg_price = (
            sum(self._store[s]["price"] for s in base_skus if s in self._store) / max(1, len(base_skus))
        )

        # Prioritize accessories or complementary categories
        priority_categories = ["accessories", "watches", "bags"]
        candidates = []

        for cat in priority_categories:
            cat_items = self.search_by_category(cat, only_in_stock=True)
            for item in cat_items:
                if item["sku"] in exclude:
                    continue
                # Keep complementary item at reasonable price relative to base
                if item["price"] <= base_avg_price * 1.5 and item["stock"] >= 2:
                    candidates.append(item)

        # If not enough, search same or other categories
        if len(candidates) < max_candidates:
            for item in self._store.values():
                if item["sku"] not in exclude and item["stock"] >= 2:
                    if item not in candidates:
                        candidates.append(dict(item))
                if len(candidates) >= max_candidates:
                    break

        return candidates[:max_candidates]
