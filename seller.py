"""Main Seller entrypoint compliant with IIT Bombay AgentX Challenge 2 evaluator."""
import copy
import logging
import sys
from pathlib import Path
import importlib.util
from typing import Dict, Any

# Windows compatibility patch for harness.load_class drive letter partition
import harness
def _compat_load_class(spec, default):
    if len(spec) > 2 and spec[1] == ":" and spec[0].isalpha() and spec[2] in ("\\", "/"):
        rest, sep, name = spec[2:].partition(":")
        path_str = spec[:2] + rest
    else:
        path_str, sep, name = spec.partition(":")
    path = Path(path_str).resolve()
    sys.path.insert(0, str(path.parent))
    mod_spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(module)
    return getattr(module, name or default)

harness.load_class = _compat_load_class
for _m in list(sys.modules.values()):
    if hasattr(_m, "load_class"):
        _m.load_class = _compat_load_class

from data.catalog_service import CatalogService
from graph.workflow import build_negotiation_graph
from services.logging_service import default_logger

logger = logging.getLogger(__name__)


class Seller:
    """Intelligent, multi-agent AI seller agent."""

    def __init__(self, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]):
        self.store = store
        self.policy = policy
        self.catalog_service = CatalogService(store, policy)
        self.graph = build_negotiation_graph(self.catalog_service)
        self.negotiation_id = "default"
        self.state: Dict[str, Any] = {}

    def start(self, negotiation_id: str):
        """Signals the start of a new negotiation with a fresh buyer."""
        self.negotiation_id = negotiation_id
        self.state = {
            "session_id": negotiation_id,
            "round_num": 1,
            "max_rounds": self.policy.get("max_rounds", 10),
            "target_lines": None,
            "current_prices": None,
            "buyer_bids": {},
            "buyer_bid_history": [],
            "history": [],
            "allow_external_addons": True,
            "revision_count": 0,
        }

    def respond(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Receives buyer message and returns compliant seller response."""
        try:
            # 1. Update state with current message
            self.state["raw_buyer_msg"] = copy.deepcopy(message)
            self.state["round_num"] = message.get("round", 1)

            # 2. Execute LangGraph workflow
            graph_output = self.graph.invoke(self.state)

            # 3. Preserve session state for next round
            self.state["target_lines"] = graph_output.get("target_lines")
            self.state["current_prices"] = graph_output.get("current_prices")
            self.state["buyer_bids"] = graph_output.get("buyer_bids", {})
            self.state["buyer_bid_history"] = graph_output.get("buyer_bid_history", [])
            self.state["allow_external_addons"] = graph_output.get("allow_external_addons", True)

            final_resp = graph_output.get("final_response", {"type": "walk_away", "text": "Thank you."})

            # Record history
            self.state["history"].append({"from": "buyer", **message})
            self.state["history"].append({"from": "seller", **final_resp})

            # Log audit trace with execution mode
            from services.llm_service import llm_service
            exec_mode = "llm" if getattr(llm_service, "last_call_used_llm", False) else "deterministic_fallback"

            default_logger.log_event(
                event_type="turn_complete",
                session_id=self.negotiation_id,
                round_num=message.get("round", 1),
                payload={"buyer": message, "seller": final_resp, "execution_mode": exec_mode}
            )

            return final_resp

        except Exception as e:
            logger.error(f"Error in Seller.respond: {e}", exc_info=True)
            # Deterministic safe fallback
            target_lines = self.state.get("target_lines") or {}
            if not target_lines:
                return {"type": "walk_away", "text": "Sorry, we don't have that in stock."}
            items = [{"sku": s, "qty": q, "unit_price": self.store[s]["price"]} for s, q in target_lines.items()]
            total = sum(it["qty"] * it["unit_price"] for it in items)
            names = " and ".join(f"{it['qty']} x {self.store[it['sku']]['name']}" for it in items)
            return {"type": "offer", "items": items, "text": f"I can do {names} for ₹{total:,}."}
