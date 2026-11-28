"""Conditional routing edges for LangGraph negotiation workflow."""
from graph.state import NegotiationState


def expert_routing_condition(state: NegotiationState) -> str:
    comm = state.get("consult_commercial", False)
    risk = state.get("consult_risk", False)

    if comm and risk:
        return "both"
    elif comm:
        return "commercial"
    elif risk:
        return "risk"
    else:
        return "none"


def policy_gate_condition(state: NegotiationState) -> str:
    if state.get("validation_passed", False):
        return "valid"
    return "invalid"
