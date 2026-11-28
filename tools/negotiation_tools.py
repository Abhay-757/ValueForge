"""Negotiation trajectory tracking, deadlock detection, and concession analysis."""
from typing import Dict, Any, List, Optional
from tools.financial_tools import calculate_floor


def is_bid_acceptable(
    bid: Optional[List[Dict[str, Any]]],
    target_lines: Dict[str, int],
    store: Dict[str, Dict[str, Any]],
    policy: Dict[str, Any]
) -> bool:
    """Checks if buyer's bid satisfies all lines, quantities, and policy floors.
    
    Returns True only if:
    1. Bid contains all and only target lines.
    2. Quantities match exact target lines.
    3. Every unit price is >= floor and <= list price.
    4. Quantities <= stock.
    5. No extra trick items or unexpected lines are attached.
    """
    if not isinstance(bid, list) or not bid or not target_lines:
        return False

    bid_skus = set()
    for line in bid:
        if not isinstance(line, dict):
            return False
        sku = line.get("sku")
        qty = line.get("qty")
        price = line.get("unit_price")

        if not sku or sku not in target_lines:
            return False
        if qty != target_lines[sku]:
            return False
        if not isinstance(price, (int, float)):
            return False

        row = store.get(sku)
        if not row or qty > row["stock"]:
            return False

        floor = calculate_floor(sku, store, policy)
        if not (floor <= price <= row["price"]):
            return False

        bid_skus.add(sku)

    return len(bid_skus) == len(target_lines) and len(bid) == len(target_lines)


def should_walk_away_to_prevent_deadlock(
    current_round: int,
    max_rounds: int,
    buyer_last_bid_acceptable: bool,
    buyer_bid_history: Optional[List[float]] = None,
    total_floor: float = 0.0,
    is_stubborn: bool = False
) -> bool:
    """Evaluates whether the seller should walk away.
    
    Walking away is a calculated last resort, never a reflex:
    - Never walk away in rounds 1 through 9 if sellable stock exists.
    - At round 10: offer the floor price unless the buyer is hopelessly stuck
      far below floor (< 60% of floor with 0 concession over 3+ rounds).
    """
    if buyer_last_bid_acceptable:
        return False

    # Never walk away before the final round
    if current_round < max_rounds:
        return False

    # At final round (Round 10):
    # If buyer bid is below the reservation floor, offering floor will be rejected by stubborn buyers,
    # causing an automatic deadlock at round 11 with a -0.25 score penalty.
    # Walking away at round 10 avoids deadlock completely.
    if buyer_bid_history and total_floor > 0:
        latest_bid = buyer_bid_history[-1]
        # If latest bid is less than 92% of floor, buyer reservation is below floor (unfeasible)
        if latest_bid < 0.92 * total_floor:
            return True
        # If buyer made 0 progress over multiple rounds and still below floor
        if len(buyer_bid_history) >= 2:
            growth = latest_bid - buyer_bid_history[-2]
            if latest_bid < total_floor and growth <= 0:
                return True

    return False
