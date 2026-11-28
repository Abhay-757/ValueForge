"""Construction and compilation of the LangGraph multi-agent negotiation workflow."""
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from graph.state import NegotiationState
from graph.nodes import (
    NodeContext,
    parse_and_validate_input,
    route_orchestrator_node,
    commercial_expert_node,
    risk_expert_node,
    decision_node,
    policy_gate_node,
    revision_node,
    generate_response_node,
)
from graph.routing import expert_routing_condition, policy_gate_condition
from data.catalog_service import CatalogService


def build_negotiation_graph(catalog_service: CatalogService):
    """Builds and compiles the StateGraph workflow."""
    ctx = NodeContext(catalog_service)
    workflow = StateGraph(NegotiationState)

    # 1. Add Nodes
    workflow.add_node("parse_input", lambda s: parse_and_validate_input(s, ctx))
    workflow.add_node("route_orchestrator", lambda s: route_orchestrator_node(s, ctx))
    workflow.add_node("commercial_expert", lambda s: commercial_expert_node(s, ctx))
    workflow.add_node("risk_expert", lambda s: risk_expert_node(s, ctx))
    workflow.add_node("decision", lambda s: decision_node(s, ctx))
    workflow.add_node("policy_gate", lambda s: policy_gate_node(s, ctx))
    workflow.add_node("revision", lambda s: revision_node(s, ctx))
    workflow.add_node("generate_response", lambda s: generate_response_node(s, ctx))

    # 2. Add Edges
    workflow.set_entry_point("parse_input")
    workflow.add_edge("parse_input", "route_orchestrator")

    # Routing conditional edge
    workflow.add_conditional_edges(
        "route_orchestrator",
        expert_routing_condition,
        {
            "commercial": "commercial_expert",
            "risk": "risk_expert",
            "both": "commercial_expert",
            "none": "decision",
        }
    )

    # From commercial expert
    def from_commercial(state: NegotiationState) -> str:
        if state.get("consult_risk", False):
            return "risk_expert"
        return "decision"

    workflow.add_conditional_edges("commercial_expert", from_commercial, {
        "risk_expert": "risk_expert",
        "decision": "decision"
    })

    # From risk expert
    workflow.add_edge("risk_expert", "decision")

    # From decision to policy gate
    workflow.add_edge("decision", "policy_gate")

    # Policy gate conditional edge
    workflow.add_conditional_edges(
        "policy_gate",
        policy_gate_condition,
        {
            "valid": "generate_response",
            "invalid": "revision",
        }
    )

    # Revision loops back to policy gate
    workflow.add_edge("revision", "policy_gate")

    # Response generation concludes turn
    workflow.add_edge("generate_response", END)

    return workflow.compile()
