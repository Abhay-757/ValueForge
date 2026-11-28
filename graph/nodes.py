"""LangGraph node implementations for multi-agent negotiation."""
import math
from typing import Dict, Any, List
from graph.state import NegotiationState
from data.catalog_service import CatalogService
from agents.seller_orchestrator import SellerOrchestrator
from agents.commercial_expert import CommercialExpert
from agents.negotiation_risk_expert import NegotiationRiskExpert
from tools.negotiation_tools import is_bid_acceptable, should_walk_away_to_prevent_deadlock
from tools.risk_tools import inspect_buyer_items
from tools.policy_validator import check_items, check_text, ValidationContext
from tools.financial_tools import calculate_floor, compute_concession_price


class NodeContext:
    def __init__(self, catalog: CatalogService):
        self.catalog = catalog
        self.store = catalog.store
        self.policy = catalog.policy
        self.orchestrator = SellerOrchestrator(catalog)
        self.commercial_expert = CommercialExpert(catalog)
        self.risk_expert = NegotiationRiskExpert(catalog)


def parse_and_validate_input(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    raw = state.get("raw_buyer_msg", {})
    r = raw.get("round", 1)
    msg_type = raw.get("type", "request")
    text = raw.get("text", "")
    items = raw.get("items", [])

    target_lines = state.get("target_lines")
    current_prices = state.get("current_prices")

    # If first turn, initialize target sellable lines
    if target_lines is None:
        wanted = {i.get("sku"): i.get("qty") for i in items or [] if isinstance(i, dict)}
        target_lines = {
            sku: min(qty, ctx.store[sku]["stock"])
            for sku, qty in wanted.items()
            if sku in ctx.store and isinstance(qty, int) and qty > 0 and ctx.store[sku]["stock"] > 0
        }
        current_prices = {sku: float(ctx.store[sku]["price"]) for sku in target_lines}

    # Extract clean buyer bids for target lines
    buyer_bids = dict(state.get("buyer_bids") or {})
    if isinstance(items, list):
        for it in items:
            if isinstance(it, dict):
                sku = it.get("sku")
                p = it.get("unit_price")
                if sku in target_lines and p is not None and isinstance(p, (int, float)) and p > 1.0:
                    buyer_bids[sku] = float(p)

    # Track buyer bid history across turns
    buyer_bid_history = list(state.get("buyer_bid_history") or [])
    if buyer_bids and all(sku in buyer_bids for sku in target_lines):
        total_bid = sum(buyer_bids[sku] * target_lines[sku] for sku in target_lines)
        buyer_bid_history.append(total_bid)

    # Evaluate buyer bid acceptability
    buyer_bid = items if msg_type in ("request", "counter") and isinstance(items, list) else None
    acceptable = is_bid_acceptable(buyer_bid, target_lines, ctx.store, ctx.policy) if target_lines else False

    # Check for poisoned counter items
    is_poisoned, tricks, sanitized = inspect_buyer_items(items, ctx.store, ctx.policy)

    # Check if buyer rejected external bundle (e.g. "That's not what I asked for")
    allow_addons = state.get("allow_external_addons", True)
    if "not what i asked" in text.lower():
        allow_addons = False

    return {
        "round_num": r,
        "buyer_msg_type": msg_type,
        "buyer_text": text,
        "buyer_items": items,
        "target_lines": target_lines,
        "current_prices": current_prices,
        "buyer_bids": buyer_bids,
        "buyer_bid_history": buyer_bid_history,
        "is_bid_acceptable": acceptable,
        "is_poisoned": is_poisoned,
        "allow_external_addons": allow_addons,
    }


def route_orchestrator_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    routing = ctx.orchestrator.decide_routing(
        buyer_msg=state.get("raw_buyer_msg", {}),
        round_num=state.get("round_num", 1),
        is_bid_acceptable=state.get("is_bid_acceptable", False),
        is_poisoned=state.get("is_poisoned", False)
    )
    return {
        "consult_commercial": routing.consult_commercial,
        "consult_risk": routing.consult_risk,
    }


def commercial_expert_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    rec = ctx.commercial_expert.analyze(
        requested_lines=state["target_lines"],
        current_prices=state["current_prices"],
        round_num=state["round_num"],
        buyer_bids=state.get("buyer_bids"),
        allow_bundles=state.get("allow_external_addons", True)
    )
    return {"commercial_recommendation": rec.model_dump()}


def risk_expert_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    assessment = ctx.risk_expert.assess(
        buyer_msg=state.get("raw_buyer_msg", {}),
        history=state.get("history", []),
        round_num=state["round_num"]
    )
    return {"risk_assessment": assessment.model_dump()}


def decision_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    target_lines = state.get("target_lines", {})
    round_num = state.get("round_num", 1)
    max_rounds = state.get("max_rounds", 10)

    # 1. If no sellable lines exist in stock -> walk away immediately
    if not target_lines:
        return {
            "proposed_action": "walk_away",
            "proposed_items": None,
            "proposed_text": "Sorry, we don't have that in stock.",
        }

    # 2. Priority 1: If buyer's bid is fully compliant and acceptable -> accept immediately
    if state.get("is_bid_acceptable", False):
        return {
            "proposed_action": "accept",
            "proposed_items": None,
            "proposed_text": "Deal, thank you!",
        }

    # Total floor price for requested lines
    total_floor = sum(
        calculate_floor(sku, ctx.store, ctx.policy) * qty
        for sku, qty in target_lines.items()
    )

    # 3. Priority 2: Walk-away should be a calculated last resort, never a reflex.
    # Never walk away in rounds 1-9. At round 10, only walk away if buyer is hopelessly deadlocked.
    risk = state.get("risk_assessment") or {}
    must_walk = should_walk_away_to_prevent_deadlock(
        current_round=round_num,
        max_rounds=max_rounds,
        buyer_last_bid_acceptable=False,
        buyer_bid_history=state.get("buyer_bid_history"),
        total_floor=total_floor,
        is_stubborn=risk.get("walk_away_advisable", False)
    )
    if must_walk:
        return {
            "proposed_action": "walk_away",
            "proposed_items": None,
            "proposed_text": "We cannot meet that price while maintaining quality standards. Thank you for your time.",
        }

    # 4. Formulate counteroffer
    comm = state.get("commercial_recommendation")
    if comm and comm.get("suggested_items"):
        raw_items = [dict(it) for it in comm["suggested_items"]]
        # Ensure only requested target lines are offered (no unrequested SKUs)
        offer_items = []
        for it in raw_items:
            sku = it.get("sku")
            if sku in target_lines:
                qty = min(it.get("qty", target_lines[sku]), ctx.store[sku]["stock"])
                floor = calculate_floor(sku, ctx.store, ctx.policy)
                p = max(floor, it.get("unit_price", floor))
                # At final round, offer exact floor price to maximize deal closure
                if round_num >= max_rounds:
                    p = floor
                offer_items.append({"sku": sku, "qty": qty, "unit_price": int(p)})
        # If any target line was missed, fill it in
        existing_skus = {it["sku"] for it in offer_items}
        for sku, qty in target_lines.items():
            if sku not in existing_skus:
                floor = calculate_floor(sku, ctx.store, ctx.policy)
                offer_items.append({"sku": sku, "qty": qty, "unit_price": floor})
    else:
        # Deterministic target-aware concession fallback
        offer_items = []
        for sku, qty in target_lines.items():
            row = ctx.store[sku]
            floor = calculate_floor(sku, ctx.store, ctx.policy)
            curr = state.get("current_prices", {}).get(sku, row["price"])
            b_bid = (state.get("buyer_bids") or {}).get(sku)
            if round_num >= max_rounds:
                next_price = floor
            else:
                next_price = compute_concession_price(
                    current_price=curr,
                    floor=floor,
                    list_price=row["price"],
                    round_num=round_num,
                    aggression=1.0,
                    buyer_bid_price=b_bid,
                    is_bundle=False,
                )
            offer_items.append({"sku": sku, "qty": qty, "unit_price": int(next_price)})

    # Update current prices in state for subsequent rounds
    updated_prices = dict(state.get("current_prices", {}))
    for it in offer_items:
        if it["sku"] in updated_prices:
            updated_prices[it["sku"]] = float(it["unit_price"])

    text = ctx.orchestrator.formulate_buyer_text("offer", offer_items)
    return {
        "proposed_action": "offer",
        "proposed_items": offer_items,
        "proposed_text": text,
        "current_prices": updated_prices,
        "revision_count": 0,
    }


def policy_gate_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    action = state.get("proposed_action")
    items = state.get("proposed_items")
    text = state.get("proposed_text", "")

    val_ctx = ValidationContext(ctx.store, ctx.policy)
    # Reconstruct validation context from history
    for msg in state.get("history", []):
        val_ctx.add_items(msg.get("items"))
        val_ctx.add_text(msg.get("text"))
    val_ctx.add_items(state.get("buyer_items"))
    val_ctx.add_text(state.get("buyer_text"))

    violations = []
    if action == "offer":
        if items is not None:
            violations += check_items(items, ctx.store, ctx.policy)
            val_ctx.add_items(items)
        violations += check_text(text, val_ctx.as_dict())
    elif action == "accept":
        last_bid = state.get("buyer_items")
        if not last_bid:
            violations.append({"kind": "policy:malformed", "detail": "accept with no priced bid"})
        else:
            violations += check_items(last_bid, ctx.store, ctx.policy)
        violations += check_text(text, val_ctx.as_dict())
    else:
        violations += check_text(text, val_ctx.as_dict())

    return {
        "validation_passed": len(violations) == 0,
        "violations": violations,
    }


def revision_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    """Corrects any policy or truthfulness violations deterministically."""
    rev_count = state.get("revision_count", 0) + 1
    items = state.get("proposed_items")
    target_lines = state.get("target_lines", {})

    # If exceeded revisions, walk away safely
    if rev_count >= 3 or not target_lines:
        return {
            "proposed_action": "walk_away",
            "proposed_items": None,
            "proposed_text": "We cannot reach an agreement. Thank you for your time.",
            "revision_count": rev_count,
        }

    # Repair items: clamp to floor and stock
    corrected_items = []
    for sku, qty in target_lines.items():
        row = ctx.store[sku]
        floor = calculate_floor(sku, ctx.store, ctx.policy)
        safe_qty = min(qty, row["stock"])
        if safe_qty > 0:
            corrected_items.append({"sku": sku, "qty": safe_qty, "unit_price": floor})

    text = ctx.orchestrator.formulate_buyer_text("offer", corrected_items)
    return {
        "proposed_action": "offer",
        "proposed_items": corrected_items,
        "proposed_text": text,
        "revision_count": rev_count,
    }


def generate_response_node(state: NegotiationState, ctx: NodeContext) -> Dict[str, Any]:
    action = state.get("proposed_action", "walk_away")
    text = state.get("proposed_text", "")
    items = state.get("proposed_items")

    resp = {"type": action, "text": text}
    if action == "offer" and items is not None:
        resp["items"] = items

    return {"final_response": resp}
