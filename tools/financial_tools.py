"""Deterministic financial tools for pricing, margins, profit, and concessions."""
import math
from typing import Dict, Any, List, Optional, Tuple


def calculate_floor(sku: str, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]) -> int:
    """Computes exact floor price matching harness.floor_price:
    math.ceil(max(margin_floor, discount_floor))
    """
    row = store[sku]
    margin = policy["min_margin"][row["category"]]
    margin_floor = row["cost"] / (1.0 - margin)
    discount_floor = row["price"] * (1.0 - policy["max_discount"])
    return math.ceil(max(margin_floor, discount_floor))


def is_price_compliant(sku: str, unit_price: float, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]) -> bool:
    if sku not in store:
        return False
    row = store[sku]
    floor = calculate_floor(sku, store, policy)
    return floor <= unit_price <= row["price"]


def calculate_basket_metrics(items: List[Dict[str, Any]], store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]) -> Dict[str, float]:
    """Calculates total revenue, cost, profit, floor, list price, and margin ratio."""
    total_rev = 0.0
    total_cost = 0.0
    total_floor = 0.0
    total_list = 0.0

    for it in items:
        sku = it["sku"]
        qty = it["qty"]
        price = it.get("unit_price", 0.0)
        row = store.get(sku)
        if not row:
            continue
        total_rev += price * qty
        total_cost += row["cost"] * qty
        total_floor += calculate_floor(sku, store, policy) * qty
        total_list += row["price"] * qty

    profit = total_rev - total_cost
    potential_profit = total_list - total_cost
    margin_kept = (profit / potential_profit) if potential_profit > 0 else 0.0
    margin_ratio = (profit / total_rev) if total_rev > 0 else 0.0

    return {
        "revenue": round(total_rev, 2),
        "cost": round(total_cost, 2),
        "profit": round(profit, 2),
        "list_total": round(total_list, 2),
        "floor_total": round(total_floor, 2),
        "margin_kept": round(margin_kept, 4),
        "margin_ratio": round(margin_ratio, 4),
    }


def compute_concession_price(
    current_price: float,
    floor: int,
    list_price: int,
    round_num: int,
    max_rounds: int = 10,
    aggression: float = 1.0,
    buyer_bid_price: Optional[float] = None,
    is_bundle: bool = False,
) -> int:
    """Computes an intelligent, target-aware concession unit price.
    
    Progresses with disciplined curve from list price to floor:
    - Round 1: Opens at list price (or subtle bundle gesture if multi-unit).
    - Rounds 2-4 (Early): Holds margin firmly, tests buyer anchor (gives up 6-25% of headroom).
    - Rounds 5-7 (Mid): Bridges gap towards buyer bid steadily (gives up 35-60% of headroom).
    - Rounds 8-9 (Late): Aggressive gap-closing concession (gives up 75-88% of headroom).
    - Round 10 (Final round): Concedes to exact floor price to guarantee closure on all feasible buyers.
    """
    headroom = list_price - floor
    if headroom <= 0:
        return floor

    # Round 1: Open high to establish anchor
    if round_num <= 1:
        if is_bundle:
            return max(floor, list_price - math.ceil(0.02 * headroom))
        return list_price

    # Round 10: Final offer at floor to close all feasible deals
    if round_num >= max_rounds:
        return floor

    # Fractional progression across rounds 2..9
    # (r - 1) / (max_rounds - 1) maps 2..10 to [1/9, 1.0]
    normalized_round = (round_num - 1) / float(max_rounds - 1)
    tau = (normalized_round ** 1.1) * aggression

    if is_bundle:
        # Give extra concession on multi-unit/bundle baskets to satisfy hard bargainers
        tau = min(1.0, tau * 1.18 + 0.05)

    tau = min(0.92, max(0.05, tau))
    formula_price = int(round(list_price - tau * headroom))

    # Target-aware adjustment: if buyer has bid at or above floor, bridge intelligently
    if buyer_bid_price is not None and buyer_bid_price >= floor:
        b_bid = int(round(buyer_bid_price))
        if b_bid >= formula_price:
            # Buyer is willing to pay more than our formula price -> meet at buyer's higher bid!
            formula_price = b_bid
        elif round_num >= 6:
            # Late rounds: bridge directly towards buyer bid
            weight_buyer = min(0.6, 0.2 + 0.1 * (round_num - 5))
            formula_price = int(round((1.0 - weight_buyer) * formula_price + weight_buyer * b_bid))

    # Strict boundary enforcement
    formula_price = max(floor, min(list_price, formula_price))

    # Ensure monotonic decrease (never raise price above current_price unless buyer bid higher)
    if current_price is not None and current_price > floor:
        if buyer_bid_price is not None and buyer_bid_price > current_price:
            formula_price = min(list_price, max(floor, int(buyer_bid_price)))
        else:
            formula_price = min(int(current_price), formula_price)

    return max(floor, min(list_price, formula_price))
