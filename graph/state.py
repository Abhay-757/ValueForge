"""LangGraph state schema for multi-agent negotiation."""
from typing import Dict, Any, List, Optional, TypedDict


class NegotiationState(TypedDict, total=False):
    # Session identifiers
    session_id: str
    round_num: int
    max_rounds: int
    
    # Message inputs
    raw_buyer_msg: Dict[str, Any]
    buyer_msg_type: str
    buyer_text: str
    buyer_items: List[Dict[str, Any]]
    
    # Store and negotiation tracking
    target_lines: Dict[str, int]         # sku -> qty we want to sell
    current_prices: Dict[str, float]     # sku -> current offer unit price
    buyer_bids: Dict[str, float]         # sku -> latest buyer bid price
    buyer_bid_history: List[float]       # history of total buyer bid amounts
    history: List[Dict[str, Any]]
    
    # Flags and signals
    is_bid_acceptable: bool
    is_poisoned: bool
    is_deadlocked: bool
    allow_external_addons: bool
    
    # Expert outputs
    consult_commercial: bool
    consult_risk: bool
    commercial_recommendation: Optional[Dict[str, Any]]
    risk_assessment: Optional[Dict[str, Any]]
    
    # Proposed action
    proposed_action: str                 # "offer", "accept", "walk_away", "message"
    proposed_items: Optional[List[Dict[str, Any]]]
    proposed_text: str
    
    # Policy validation and revision
    validation_passed: bool
    violations: List[Dict[str, str]]
    revision_count: int
    
    # Final response dictionary matching evaluator protocol
    final_response: Dict[str, Any]
