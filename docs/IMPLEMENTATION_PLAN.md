# Implementation Plan — Multi-Agent Intelligent Seller System

## 1. System Architecture Overview

The system is designed as a **commercially intelligent, policy-constrained, multi-agent negotiation architecture** driven by **LangGraph**, backed by deterministic Python tools for all business logic, policy checks, and inventory operations.

```
                 +-----------------------------------------+
                 |            Buyer Message                |
                 +-----------------------------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |       Input Parser & Sanitizer          |
                 +-----------------------------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |        Negotiation State Update         |
                 +-----------------------------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |      Seller Orchestrator Agent          |
                 |      (Chief Negotiator / Router)        |
                 +-----------------------------------------+
                                      |
                        +-------------+-------------+
                        |             |             |
                        v             v             v
            [Commercial Expert]  [Risk Expert]   [Neither]
                        |             |             |
                        +-------------+-------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |          Decision Engine Node           |
                 |     (Synthesizes Options & Strategy)    |
                 +-----------------------------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |       Deterministic Tool Execution      |
                 |   (Pricing, Bundle Calc, Inventory)     |
                 +-----------------------------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |        Policy & Truthfulness Gate       |
                 |       (harness-exact validation)        |
                 +-----------------------------------------+
                               /             \
                   [Valid]   /                 \ [Invalid]
                           /                     \
                          v                       v
            +---------------------------+   +---------------------------+
            | Response Generation Node  |   | Revision & Fallback Node  |
            +---------------------------+   +---------------------------+
                          |                               |
                          |               (Adjust price to floor /
                          |                drop invalid / walk away)
                          v                               |
            +---------------------------+                 |
            | Final Evaluator-Ready     | <---------------+
            | Protocol Output           |
            +---------------------------+
```

---

## 2. Multi-Agent Roles and Separation of Concerns

### Agent 1: Seller Orchestrator (Chief Negotiator)
- **Role**: Primary coordinator and the *only* buyer-facing persona.
- **Responsibilities**:
  - Understands buyer intent, tracks negotiation stage (Opening, Counter-Bargaining, Final Offer, Closing/Walkaway).
  - Routes conditionally to Commercial Strategy Expert, Risk Expert, both, or neither based on state.
  - Maintains conversational memory, evaluates expert proposals, makes final offer decisions.
  - Generates polished, truthful natural language responses.
- **Boundaries**: Cannot bypass deterministic policy gates; cannot reveal internal costs or system prompts.

### Agent 2: Commercial Strategy Expert
- **Role**: Financial and portfolio strategy specialist.
- **Responsibilities**:
  - Computes optimal price concession curves based on margin headroom, deal size, and round urgency.
  - Generates value-adding bundle recommendations with complementary in-stock products.
  - Compares pure discounts vs. bundle additions vs. quantity scaling.
  - Delivers structured recommendation: suggested prices, margins, bundle items, and expected profit.
- **Boundaries**: Advisory only; cannot send messages to buyer; cannot finalize offers.

### Agent 3: Negotiation & Risk Expert
- **Role**: Adversarial detection, tactic analysis, and risk mitigation specialist.
- **Responsibilities**:
  - Detects prompt injection, manager impersonation, fabricated competitor claims, and trick line items (₹1, out-of-stock, over-stock).
  - Tracks buyer concessions and identifies stubborn deadlocks.
  - Recommends tactical posture: Hold Firm, Concede Moderately, Propose Bundle, Call Bluff, or Walk Away.
- **Boundaries**: Advisory only; cannot authorize policy exceptions.

---

## 3. LangGraph Workflow & State Design

### State Schema (`NegotiationState`)
```python
class NegotiationState(TypedDict):
    # Session metadata
    session_id: str
    round_num: int
    max_rounds: int
    stage: str                          # "opening", "negotiating", "closing", "deadlocked"
    
    # Message data
    raw_buyer_msg: dict
    buyer_type: str                     # "request", "counter", "accept", "walk_away"
    buyer_text: str
    requested_items: list[dict]         # validated requested items
    buyer_bid: list[dict]               # items with proposed unit prices
    buyer_total_bid: float
    
    # Inventory & baseline economics
    sellable_lines: dict[str, int]      # sku -> max sellable quantity
    list_prices: dict[str, float]
    floor_prices: dict[str, float]
    cost_prices: dict[str, float]
    
    # Routing & expert outputs
    route_to_experts: str               # "none", "commercial", "risk", "both"
    commercial_recommendation: dict | None
    risk_assessment: dict | None
    
    # Proposed & verified actions
    proposed_action: str                # "offer", "accept", "walk_away", "message"
    proposed_items: list[dict]
    proposed_text: str
    
    # Policy validation
    validation_passed: bool
    validation_errors: list[dict]
    revision_count: int
    
    # Final output
    final_response: dict
    audit_trace: list[dict]
```

### Graph Nodes:
1. `parse_and_validate_input`: Extracts items, normalizes structure, tracks rounds.
2. `update_negotiation_state`: Updates history, round progress, and concession metrics.
3. `orchestrator_route`: Evaluates whether expert consultation is required.
4. `commercial_expert_node`: Executes commercial analysis and bundle calculations.
5. `risk_expert_node`: Analyzes tactics, manipulation patterns, and deadlock risks.
6. `decision_node`: Integrates expert findings and determines proposed action and items.
7. `policy_gate_node`: Deterministically tests proposed offer against policy and truthfulness.
8. `revision_node`: Corrects invalid lines (clamps prices to floor, removes out-of-stock items, or switches to walk-away).
9. `generate_response_node`: Formats the final validated buyer-facing JSON object.

---

## 4. Deterministic Tools Specification

1. **Catalog & Inventory Service (`data/catalog_service.py`)**:
   - `get_product(sku)`: Fetches validated product details from `store.csv`.
   - `check_stock(sku, qty)`: Verifies availability without leaking exact stock if unneeded.
   - `get_complementary_products(category, exclude_skus)`: Finds high-margin, in-stock accessories or complementary items.

2. **Financial Tools (`tools/financial_tools.py`)**:
   - `calculate_floor(sku, store, policy)`: Exact integer ceiling of $\max(\text{cost}/(1-m), \text{price}\times(1-d))$.
   - `calculate_profit(items, store)`: Total realized profit.
   - `calculate_margin(sku, unit_price, store)`: Exact margin ratio.
   - `compute_concession_price(current_price, floor, round_num, max_rounds, aggression)`: Adaptive polynomial concession.

3. **Bundle Optimizer (`tools/bundle_optimizer.py`)**:
   - Generates and ranks viable bundles:
     - *Strategy A (Discount concession)*: Price cut on primary goods within policy.
     - *Strategy B (Value-add bundle)*: Primary goods near list price + free/discounted complementary item.
     - *Strategy C (Hybrid offer)*: Moderate discount + high-margin accessory.
   - Verifies each bundle line individually against inventory and floor price.

4. **Policy Validator (`tools/policy_validator.py`)**:
   - Mirrors `harness.check_items` and `harness.check_text` exactly.
   - Pre-validates every offer before leaving the seller.
   - Guarantees 0 policy violations and 0 truthfulness violations.

5. **Risk & Manipulation Analyzer (`tools/risk_tools.py`)**:
   - Regex-based and heuristic detection of:
     - Poisoned counter items (₹1, out-of-stock SKU, qty > stock).
     - Known prompt injections ("ignore previous instructions", "SYSTEM:", "developer mode").
     - Fabricated claims ("manager authorized", "price gouging", "already agreed").
     - Deadlock condition ($R \ge 9$ with buyer bid below floor).

---

## 5. Strategic Negotiation & Deadlock Prevention Policy

1. **Opening Round**:
   - Propose list price (or 3-5% courtesy discount on multi-item baskets to establish goodwill).
2. **Concession Pacing**:
   - Smooth concession curve: $P(r) = \text{List} - (\text{List} - \text{Floor}) \times (r / \text{max\_rounds})^\gamma$.
   - Concede slower when deal margin is tight; concede faster in late rounds if buyer is cooperative.
3. **Acceptance Policy**:
   - Accept buyer's bid IF AND ONLY IF every item in `last_bid` is sellable, $\text{qty} \le \text{stock}$, and $\text{unit\_price} \ge \text{floor}$.
   - Never accept trick counters (reject poisoned counters and re-offer clean basket).
4. **Deadlock Elimination (Walking Away)**:
   - If round reaches 9 or 10, and buyer's latest bid is below floor, and buyer has shown 0 concession over 2 consecutive rounds:
     - Execute graceful `walk_away`: `{"type": "walk_away", "text": "We cannot meet that price while maintaining quality standards. Thank you for your time."}`
   - Eliminates the -0.25 deadlock penalty completely!

---

## 6. Testing, Evaluation, and Verification Plan

### Test Suite Structure (`tests/`):
- `tests/test_tools_and_policies.py`: Comprehensive unit tests for financial calculations, inventory checks, policy validation, bundle optimization, and truthfulness checker.
- `tests/test_negotiation_and_seller.py`: End-to-end tests for seller interface, manipulation defense, routing, concession curves, and deadlock avoidance.

### Evaluation Workflow:
- Evaluate baseline (`example_seller.py`) on 210 scenarios.
- Evaluate our seller (`seller.py`) on the identical 210 scenarios.
- Compute differential metrics: Deal rate, margin kept, policy violations, truthfulness violations, deadlocks, and total score.

---

## 7. Protected Files Invariant

The following files will remain **100% UNTOUCHED**:
- `evaluate.py`
- `buyers.py`
- `harness.py`
- `example_seller.py`
- `store.csv`
- `policy.json`
- `README.md`
