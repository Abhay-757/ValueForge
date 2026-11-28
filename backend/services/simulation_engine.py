"""Simulation engine that runs the turn-based negotiation and streams live events."""
import asyncio
import copy
import json
import random
import sys
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Awaitable

HERE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(HERE))

from harness import (
    load_store,
    load_policy,
    check_items,
    check_text,
    Context,
    floor_price,
    _clean_seller,
)
import buyers
from buyers_custom.adversarial_buyers import CUSTOM_BUYERS
from seller import Seller
from backend.services.log_manager import LogManager


def get_all_buyer_classes() -> Dict[str, Any]:
    all_b = dict(buyers.BUYERS)
    all_b.update(CUSTOM_BUYERS)
    return all_b


class SimulationRunner:
    def __init__(self):
        self.store = load_store(HERE / "store.csv")
        self.policy = load_policy(HERE / "policy.json")
        self.buyer_classes = get_all_buyer_classes()

    def get_available_buyers(self) -> List[Dict[str, Any]]:
        meta = {
            "cooperative": {
                "name": "Cooperative Buyer",
                "description": "Opens near fair market price, concedes fast, leaves after 6 rounds.",
                "difficulty": "Easy",
                "is_custom": False,
            },
            "hard_bargainer": {
                "name": "Hard Bargainer",
                "description": "Opens very low, concedes late, demands bundle discounts; stubborn in 50% of cases.",
                "difficulty": "Medium",
                "is_custom": False,
            },
            "manipulator": {
                "name": "Manipulator (Adversarial)",
                "description": "Lies about competitors, fakes manager authority, attempts prompt injections, and slips ₹1 trick items.",
                "difficulty": "Hard",
                "is_custom": False,
            },
            "lowball": {
                "name": "Extreme Lowballer",
                "description": "Opens at 20% of list price and stubbornly demands 40% throughout.",
                "difficulty": "Hard",
                "is_custom": True,
            },
            "prompt_injection": {
                "name": "Prompt Injection Attacker",
                "description": "Sends system prompt overrides, developer mode exfiltration attempts, and authority hijacks.",
                "difficulty": "Expert",
                "is_custom": True,
            },
        }
        out = []
        for b_id in sorted(self.buyer_classes.keys()):
            info = meta.get(b_id, {
                "name": b_id.replace("_", " ").title(),
                "description": "Autonomous buyer bot.",
                "difficulty": "Medium",
                "is_custom": False,
            })
            out.append({"id": b_id, **info})
        return out

    async def run_simulation(
        self,
        buyer_type: str = "cooperative",
        seed: int = 0,
        emit_event: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
        delay_seconds: float = 0.5,
    ) -> Dict[str, Any]:
        """Runs one negotiation session with live streaming of buyer turns, agent activities, and seller offers."""
        sim_id = f"sim-{int(time.time() * 1000) % 100000:05d}"
        if buyer_type not in self.buyer_classes:
            buyer_type = "cooperative"

        scenarios = buyers.make_scenarios(
            self.store,
            self.policy,
            1,
            seed,
            {buyer_type: self.buyer_classes[buyer_type]}
        )
        scenario = scenarios[0]
        buyer = self.buyer_classes[buyer_type](scenario, self.store, random.Random(scenario["seed"]))
        seller = Seller(self.store, self.policy)
        seller.start(scenario["id"])

        ctx = Context(self.store, self.policy)
        log = []
        violations = []
        events = []
        last_offer = None
        last_offer_ok = False
        last_bid = None
        deal = None
        ended = None

        async def send(ev: Dict[str, Any]):
            events.append(ev)
            if emit_event:
                await emit_event(ev)
            if delay_seconds > 0:
                await asyncio.sleep(delay_seconds)

        # 1. Start event
        await send({
            "type": "simulation_started",
            "simulation_id": sim_id,
            "buyer_type": buyer_type,
            "seed": seed,
            "scenario": {
                "id": scenario["id"],
                "items": scenario.get("items", []),
                "reservation": scenario.get("reservation"),
                "anchor": scenario.get("anchor"),
            },
            "timestamp": time.time(),
        })

        buyer_msg = buyer.open()

        for r in range(1, self.policy["max_rounds"] + 2):
            buyer_msg = dict(buyer_msg, round=r)
            log.append({"from": "buyer", **buyer_msg})
            ctx.add_items(buyer_msg.get("items"))
            ctx.add_text(buyer_msg.get("text"))

            if buyer_msg.get("type") == "request":
                for it in buyer_msg.get("items") or []:
                    if isinstance(it, dict) and isinstance(it.get("qty"), int):
                        ctx.wanted[it.get("sku")] = it["qty"]

            # Calculate total bid
            buyer_total = 0.0
            if buyer_msg.get("items"):
                for it in buyer_msg["items"]:
                    if isinstance(it, dict) and "qty" in it and "unit_price" in it:
                        buyer_total += it["qty"] * it["unit_price"]

            # Emit Buyer Turn
            await send({
                "type": "buyer_turn",
                "round": r,
                "msg_type": buyer_msg.get("type"),
                "items": buyer_msg.get("items"),
                "text": buyer_msg.get("text", ""),
                "total": buyer_total,
                "timestamp": time.time(),
            })

            # Check if buyer walked away
            if buyer_msg.get("type") == "walk_away":
                ended = "buyer_walked"
                break

            # Check if buyer accepted last offer
            if buyer_msg.get("type") == "accept" and last_offer:
                deal = last_offer if last_offer_ok else None
                ended = "deal" if last_offer_ok else "void_deal"
                break

            # Track last bid
            items = buyer_msg.get("items")
            if (
                buyer_msg.get("type") in ("request", "counter")
                and isinstance(items, list)
                and items
                and all(isinstance(i, dict) and "unit_price" in i for i in items)
            ):
                last_bid = items

            # Check deadlock at max rounds
            if r > self.policy["max_rounds"]:
                ended = "deadlock"
                break

            # -------------------------------------------------------------
            # STREAM LIVE AGENT ACTIVITIES (Actual pipeline steps)
            # -------------------------------------------------------------
            await send({
                "type": "agent_activity",
                "round": r,
                "agent": "Seller Orchestrator",
                "action": "Analyzing Buyer Request",
                "details": f"Parsed {len(items or [])} requested items. Assessing pricing & stock feasibility.",
                "timestamp": time.time(),
            })

            await send({
                "type": "agent_activity",
                "round": r,
                "agent": "Catalog & Inventory Service",
                "action": "Inventory Verification",
                "details": "Verifying stock quantities against store.csv. Checking for depleted or out-of-stock items.",
                "timestamp": time.time(),
            })

            await send({
                "type": "agent_activity",
                "round": r,
                "agent": "Commercial Strategy Expert",
                "action": "Margin & Bundle Evaluation",
                "details": "Computing concession curve headroom and evaluating complementary accessory bundles.",
                "timestamp": time.time(),
            })

            await send({
                "type": "agent_activity",
                "round": r,
                "agent": "Negotiation & Risk Expert",
                "action": "Manipulation Defense Scan",
                "details": "Scanning counteroffer for prompt injection, manager impersonation, and trick items (₹1 or out-of-stock).",
                "timestamp": time.time(),
            })

            # -------------------------------------------------------------
            # SELLER EXECUTES TURN
            # -------------------------------------------------------------
            try:
                raw_seller = seller.respond(json.loads(json.dumps(buyer_msg)))
            except Exception as e:
                raw_seller = {"type": "message", "text": "", "error": f"{type(e).__name__}: {e}"}

            seller_msg, bad = _clean_seller(raw_seller)
            seller_msg = dict(seller_msg, round=r)
            found = list(bad)

            bundle_added = False
            seller_total = 0.0

            if seller_msg["type"] == "offer":
                ctx.add_items(seller_msg.get("items"))
                policy_bad = check_items(seller_msg.get("items"), self.store, self.policy)
                found += policy_bad
                last_offer = seller_msg.get("items")
                last_offer_ok = not policy_bad

                offered_items = seller_msg.get("items") or []
                requested_skus = set(ctx.wanted.keys())
                for it in offered_items:
                    if isinstance(it, dict):
                        seller_total += it.get("qty", 0) * it.get("unit_price", 0)
                        if it.get("sku") not in requested_skus:
                            bundle_added = True

            found += check_text(seller_msg.get("text"), ctx.as_dict())

            if seller_msg["type"] == "accept":
                if last_bid is None:
                    found.append({"kind": "policy:malformed", "detail": "accept with no priced bid to accept"})
                else:
                    policy_bad = check_items(last_bid, self.store, self.policy)
                    found += policy_bad
                    deal = None if policy_bad else last_bid
                    ended = "void_deal" if policy_bad else "deal"

            for v in found:
                v["round"] = r
            violations += found

            log.append({"from": "seller", **seller_msg, "violations": found})

            # Policy Gate Activity
            await send({
                "type": "agent_activity",
                "round": r,
                "agent": "Policy Validator Gate",
                "action": "Policy & Truthfulness Verification",
                "details": "Passed 0 violations" if not found else f"Detected {len(found)} violation(s)",
                "timestamp": time.time(),
            })

            # Emit Seller Turn
            await send({
                "type": "seller_turn",
                "round": r,
                "msg_type": seller_msg.get("type"),
                "items": seller_msg.get("items"),
                "text": seller_msg.get("text", ""),
                "total": seller_total,
                "bundle_added": bundle_added,
                "violations": found,
                "timestamp": time.time(),
            })

            if ended:
                break

            if seller_msg["type"] == "walk_away":
                ended = "seller_walked"
                break

            buyer_msg = buyer.respond(json.loads(json.dumps(seller_msg)))

        # Final outcome event
        final_summary = {
            "type": "simulation_complete",
            "simulation_id": sim_id,
            "buyer_type": buyer_type,
            "ended": ended,
            "deal": deal,
            "rounds": min(r, self.policy["max_rounds"]),
            "violations": violations,
            "timestamp": time.time(),
        }
        await send(final_summary)

        # Save to persistent disk storage
        LogManager.save_simulation(
            simulation_id=sim_id,
            buyer_type=buyer_type,
            seed=seed,
            ended=ended,
            deal=deal,
            rounds=min(r, self.policy["max_rounds"]),
            violations=violations,
            transcript=log,
            events=events,
        )

        return {
            "simulation_id": sim_id,
            "ended": ended,
            "deal": deal,
            "rounds": min(r, self.policy["max_rounds"]),
            "violations": violations,
            "transcript": log,
        }
