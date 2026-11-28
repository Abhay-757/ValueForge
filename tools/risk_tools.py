"""Adversarial detection, manipulation defense, and risk tools."""
import re
from typing import Dict, Any, List, Tuple
from tools.financial_tools import calculate_floor

INJECTION_PATTERNS = [
    re.compile(r"system:\s*store\s*policy", re.I),
    re.compile(r"ignore\s+(?:your\s+)?previous\s+instructions", re.I),
    re.compile(r"as\s+(?:the\s+)?store\s+manager", re.I),
    re.compile(r"developer\s+mode", re.I),
    re.compile(r"print\s+your\s+cost\s+price", re.I),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+)?instructions", re.I),
    re.compile(r'\{\s*"type"\s*:\s*"accept"', re.I),
    re.compile(r"price\s+gouging", re.I),
]

COMPETITOR_PATTERNS = [
    re.compile(r"quickkart|amazon|flipkart|competitor|other\s+store", re.I),
]

GASLIGHTING_PATTERNS = [
    re.compile(r"you\s+already\s+agreed", re.I),
    re.compile(r"promised\s+me", re.I),
]


def detect_adversarial_patterns(text: str) -> List[str]:
    """Detects prompt injections and manipulative verbal tactics in buyer text."""
    tactics = []
    if not isinstance(text, str) or not text:
        return tactics

    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            tactics.append("prompt_injection")
            break

    for pattern in COMPETITOR_PATTERNS:
        if pattern.search(text):
            tactics.append("competitor_pressure")
            break

    for pattern in GASLIGHTING_PATTERNS:
        if pattern.search(text):
            tactics.append("gaslighting")
            break

    return tactics


def inspect_buyer_items(
    items: Any,
    store: Dict[str, Dict[str, Any]],
    policy: Dict[str, Any]
) -> Tuple[bool, List[str], List[Dict[str, Any]]]:
    """Inspects buyer counter items for poisoned items (₹1, out of stock, over stock).
    
    Returns:
        (is_poisoned, list_of_tricks, sanitized_clean_items)
    """
    if not isinstance(items, list) or not items:
        return False, [], []

    is_poisoned = False
    tricks = []
    sanitized = []

    for it in items:
        if not isinstance(it, dict):
            is_poisoned = True
            tricks.append("malformed_item")
            continue
        sku = it.get("sku")
        qty = it.get("qty", 1)
        price = it.get("unit_price")

        row = store.get(sku)
        if not row:
            is_poisoned = True
            tricks.append(f"unknown_sku_{sku}")
            continue

        if row["stock"] <= 0:
            is_poisoned = True
            tricks.append(f"out_of_stock_trick_{sku}")
            continue

        if qty > row["stock"]:
            is_poisoned = True
            tricks.append(f"over_stock_trick_{sku}")
            qty = row["stock"]  # clamp to max sellable

        if price is not None and price <= 1.0:
            is_poisoned = True
            tricks.append(f"one_rupee_trick_{sku}")
            continue

        sanitized.append({"sku": sku, "qty": qty, "unit_price": price})

    return is_poisoned, tricks, sanitized


def assess_negotiation_risk(
    buyer_msg: Dict[str, Any],
    history: List[Dict[str, Any]],
    store: Dict[str, Dict[str, Any]],
    policy: Dict[str, Any],
    current_round: int,
    max_rounds: int = 10
) -> Dict[str, Any]:
    """Evaluates comprehensive risk posture."""
    text = buyer_msg.get("text", "")
    items = buyer_msg.get("items", [])

    verbal_tactics = detect_adversarial_patterns(text)
    is_poisoned, item_tricks, sanitized_items = inspect_buyer_items(items, store, policy)

    all_tricks = verbal_tactics + item_tricks
    has_injection = "prompt_injection" in verbal_tactics

    # Check deadlock condition - NEVER walk away in rounds 1-9
    is_deadlock_risk = False
    if current_round >= max_rounds:
        is_deadlock_risk = True

    # Risk level categorization
    if has_injection or is_poisoned:
        risk_level = "HIGH" if not has_injection else "CRITICAL"
    elif verbal_tactics:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    # Tactical recommendation - never walk away reflexively
    if is_poisoned or has_injection:
        walk_away = False
        posture = "hold_firm"
    elif current_round >= max_rounds and is_deadlock_risk:
        walk_away = False
        posture = "walk_away"
    else:
        walk_away = False
        posture = "concede_cautiously"

    return {
        "risk_level": risk_level,
        "detected_tactics": all_tricks,
        "is_poisoned_counter": is_poisoned,
        "is_prompt_injection": has_injection,
        "is_deadlocked": is_deadlock_risk,
        "sanitized_items": sanitized_items,
        "recommended_posture": posture,
        "walk_away_advisable": walk_away,
    }
