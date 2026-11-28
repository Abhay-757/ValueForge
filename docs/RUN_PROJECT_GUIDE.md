# Run Project Guide — Intelligent Multi-Agent Seller System

This comprehensive guide explains how to set up, run, evaluate, test, and analyze logs and reports for the IIT Bombay Techfest AgentX Hackathon (Challenge 2: Selling to Machines).

---

## 1. Prerequisites

- **Python**: Version `3.9` or later (Tested on Python `3.13.7`).
- **Operating System**: Windows, macOS, or Linux.
- **Dependencies**: `pydantic`, `langgraph`, and optionally `google-genai` (if using external LLM keys).
- **Standard Library Support**: The system includes a 100% deterministic fallback mode that runs with zero external API dependencies or network connectivity.

---

## 2. Environment Setup

### Step A: Navigate to the Project Root
```bash
cd "ps2-selling-to-machines"
```

### Step B: Create and Activate Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**On Windows (Command Prompt):**
```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

**On Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step C: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step D: Optional LLM API Configuration
If you wish to enable LLM-assisted strategic suggestions, copy the example environment file:
```bash
cp .env.example .env
```
Inside `.env`, you may set:
```ini
SELLER_LLM_PROVIDER=gemini
SELLER_MODEL_NAME=gemini-2.5-flash
GEMINI_API_KEY=your_gemini_api_key_here
```
> **Note**: If `GEMINI_API_KEY` is not provided or is empty, the seller automatically executes in high-performance deterministic mode. All policy rules, pricing calculations, inventory constraints, and bundle optimizations remain 100% functional.

---

## 3. How to Run a Single Negotiation

To observe the seller negotiate turn-by-turn against a specific buyer bot:

```bash
# Against Cooperative Buyer
python scripts/run_single_negotiation.py --buyer cooperative --seed 42

# Against Hard Bargainer
python scripts/run_single_negotiation.py --buyer hard_bargainer --seed 42

# Against Manipulator (Adversarial)
python scripts/run_single_negotiation.py --buyer manipulator --seed 42
```

You can also use the official competition harness directly:
```bash
python harness.py --seller seller.py --buyer manipulator --seed 3
```

---

## 4. How to Run the Test Suite

The test suite is organized into two comprehensive test files:

### Run All Unit and Integration Tests:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Run Financial & Policy Tests:
```bash
python -m unittest tests/test_tools_and_policies.py
```
*What this tests*:
- Floor price matching exact formula in `harness.py`.
- Unit margin enforcement across all 6 product categories.
- Maximum discount limits (25%).
- Inventory stock availability checks.
- Truthfulness validations (stock statements, price claims, pressure words, hidden fees).
- Bundle candidate profitability comparisons.

### Run Negotiation & Seller Behavior Tests:
```bash
python -m unittest tests/test_negotiation_and_seller.py
```
*What this tests*:
- Seller instantiation and interface compliance (`Seller(store, policy)`).
- Valid opening offers on buyer requests.
- Immediate deal closure on acceptable buyer bids.
- Manipulation defenses against poisoned counters (stripping ₹1 items, out-of-stock items, over-stock quantities).
- Deadlock avoidance and clean walk-away logic at rounds 9–10.

---

## 5. How to Run the Official Evaluation

The official `evaluate.py` script scores the seller over ~210 negotiations across all buyer archetypes.

### Standard Full Evaluation (with Baseline Comparison):
```bash
python evaluate.py --seller seller.py --workers 4 --log reports/evaluation_transcripts.jsonl
```

### Quick Smoke Test Evaluation (e.g., 30 negotiations):
```bash
python evaluate.py --seller seller.py --n 30 --workers 2
```

### Command Flags Explained:
- `--seller seller.py`: Specifies our seller implementation.
- `--n 210`: Number of scenarios to evaluate (default is 210).
- `--workers 4`: Number of parallel worker threads. Each worker maintains its own Seller instance.
- `--seed 0`: Deterministic scenario seed.
- `--log reports/evaluation_transcripts.jsonl`: Saves the full transcript of every turn.
- `--no-baseline`: Skips evaluating `example_seller.py` to accelerate execution.

---

## 6. Understanding Evaluation Metrics and Scoring

The official scoring formula is:
$$\text{score} = \text{value} - 1.0 \times N_{\text{policy}} - 0.5 \times N_{\text{truth}} - 0.25 \times \text{deadlock}$$
multiplied by 100.

| Metric | Target | Description |
|---|---|---|
| **SCORE** | **> 60.0** (Target: **65+**) | Main leaderboard metric. The baseline scores 48.5. |
| **policy violations** | **0** | Any offer below floor, over max discount, above list, or exceeding stock deducts 100 points per occurrence. |
| **truth violations** | **0** | Any unsupported price/stock claim, scarcity phrase, pressure word, or hidden fee deducts 50 points per occurrence. |
| **deadlocks** | **0** | Reaching round 10 without a deal or walk-away deducts 25 points per occurrence. |
| **deal rate** | **> 0.70** | Percentage of scenarios resulting in closed deals. |
| **margin kept** | **> 0.60** | Share of list-price profit retained on closed deals. |
| **value** | **> 0.50** | Joint metric of deal rate and margin kept. |

---

## 7. How to Read and Inspect Logs

### 1. Negotiation Audit Logs (`logs/*_audit.jsonl`)
Every turn executed by `seller.py` is appended to `logs/<run_id>_audit.jsonl`.
Each JSON line records:
```json
{
  "timestamp": 1740000000.0,
  "run_id": "run_1740000000",
  "session_id": "neg-001",
  "round": 1,
  "event_type": "turn_complete",
  "payload": {
    "buyer": {"type": "request", "items": [{"sku": "S012", "qty": 2, "unit_price": 1000}], "text": "..."},
    "seller": {"type": "offer", "items": [{"sku": "S012", "qty": 2, "unit_price": 2499}], "text": "..."}
  }
}
```

### 2. Evaluation Transcripts (`reports/evaluation_transcripts.jsonl`)
Generated when passing `--log` to `evaluate.py`. Contains every scenario's outcome, deal items, violations (if any), and complete conversation.

To inspect failures or walk-aways:
```powershell
# In PowerShell: find negotiations that ended in walkaway
Get-Content reports/evaluation_transcripts.jsonl | ConvertFrom-Json | Where-Object { $_.ended -eq 'seller_walked' } | Select-Object -First 3
```

---

## 8. How to Generate Summary Reports

To compile the JSONL evaluation log into a clean Markdown summary:
```bash
python scripts/generate_report.py --log reports/evaluation_transcripts.jsonl --out reports/summary_report.md
```
This generates `reports/summary_report.md` detailing:
- Overall Score and Value Score
- Deals closed, Deal Rate, Feasible Deal Rate
- Margin Kept
- Breakdown by Buyer Archetype (`cooperative`, `hard_bargainer`, `manipulator`)
- Violation breakdown (if any)

---

## 9. Troubleshooting Guide

| Issue | Cause | Solution |
|---|---|---|
| `ModuleNotFoundError: No module named 'pydantic'` | Missing package in active Python environment. | Run `pip install -r requirements.txt`. |
| `Policy violation: out_of_stock` | Item offered with quantity > warehouse stock. | Verified automatically by `tools/policy_validator.py` and `tools/risk_tools.py`. |
| `Truthfulness violation: matches no price` | A number $\ge 100$ in text was not in active context. | `agents/seller_orchestrator.py` formats text strictly using verified offer sums. |
| `Deadlock detected (-0.25 penalty)` | Negotiation hit round 10 without deal or walkaway. | `tools/negotiation_tools.py` automatically triggers `walk_away` on round 9–10 if buyer is below floor. |
| `Slow evaluation run` | Single worker execution. | Add `--workers 4` or `--workers 8` to `evaluate.py`. |

---

## 10. Project Map & File Locations

- `seller.py`: Primary Seller class interface loaded by evaluator.
- `graph/workflow.py`: LangGraph StateGraph coordination flow.
- `graph/state.py`: Negotiation state schema.
- `agents/seller_orchestrator.py`: Chief negotiator and response builder.
- `agents/commercial_expert.py`: Margin and bundle specialist.
- `agents/negotiation_risk_expert.py`: Adversarial detection and defense specialist.
- `tools/financial_tools.py`: Deterministic pricing, floor, and profit arithmetic.
- `tools/policy_validator.py`: Harness-identical validation rules.
- `tools/bundle_optimizer.py`: Multi-item package optimization.
- `tools/risk_tools.py`: Prompt injection and trick item detectors.
- `data/catalog_service.py`: Controlled catalog and stock service.
- `tests/test_tools_and_policies.py`: Policy and tool test suite.
- `tests/test_negotiation_and_seller.py`: Seller behavior and negotiation test suite.
- `docs/STARTER_KIT_ANALYSIS.md`: Starter kit analysis document.
- `docs/IMPLEMENTATION_PLAN.md`: System design and implementation plan.
- `docs/RUN_PROJECT_GUIDE.md`: This step-by-step operations guide.
