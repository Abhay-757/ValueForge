"""Manages simulation logs, persistence, and dashboard metric calculations."""
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

HERE = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = HERE / "logs"
SIMULATIONS_DIR = LOGS_DIR / "simulations"
REPORTS_DIR = HERE / "reports"

SIMULATIONS_DIR.mkdir(parents=True, exist_ok=True)


class LogManager:
    @staticmethod
    def save_simulation(
        simulation_id: str,
        buyer_type: str,
        seed: int,
        ended: str,
        deal: Optional[List[Dict[str, Any]]],
        rounds: int,
        violations: List[Dict[str, Any]],
        transcript: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
    ) -> Path:
        """Saves simulation files to logs/simulations/simulation_<timestamp>_<id>/."""
        now = time.time()
        timestamp_str = datetime.fromtimestamp(now).strftime("%Y%m%d_%H%M%S")
        folder_name = f"simulation_{timestamp_str}_{simulation_id}"
        sim_dir = SIMULATIONS_DIR / folder_name
        sim_dir.mkdir(parents=True, exist_ok=True)

        deal_total = 0.0
        if deal:
            for it in deal:
                if isinstance(it, dict) and "unit_price" in it and "qty" in it:
                    deal_total += float(it["unit_price"]) * int(it["qty"])

        n_policy = sum(1 for v in violations if v.get("kind", "").startswith("policy:"))
        n_truth = len(violations) - n_policy

        summary = {
            "simulation_id": simulation_id,
            "folder_name": folder_name,
            "buyer_type": buyer_type,
            "seed": seed,
            "ended": ended,
            "rounds": rounds,
            "deal": deal,
            "deals_count": 1 if deal else 0,
            "deal_total": round(deal_total, 2),
            "violations_count": len(violations),
            "policy_violations": n_policy,
            "truth_violations": n_truth,
            "timestamp": now,
            "created_at": datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S"),
        }

        # 1. summary.json
        with open(sim_dir / "summary.json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        # 2. transcript.json
        with open(sim_dir / "transcript.json", "w", encoding="utf-8") as f:
            json.dump({
                "simulation_id": simulation_id,
                "summary": summary,
                "transcript": transcript,
                "violations": violations,
            }, f, indent=2, ensure_ascii=False)

        # 3. events.jsonl
        with open(sim_dir / "events.jsonl", "w", encoding="utf-8") as f:
            for ev in events:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")

        return sim_dir

    @staticmethod
    def list_simulations() -> List[Dict[str, Any]]:
        """Lists summaries of all saved simulations, ordered from newest to oldest."""
        out = []
        if not SIMULATIONS_DIR.exists():
            return out

        for folder in SIMULATIONS_DIR.iterdir():
            if folder.is_dir():
                summary_file = folder / "summary.json"
                if summary_file.exists():
                    try:
                        with open(summary_file, "r", encoding="utf-8") as f:
                            out.append(json.load(f))
                    except Exception:
                        pass

        out.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
        return out

    @staticmethod
    def get_simulation(sim_id: str) -> Optional[Dict[str, Any]]:
        """Finds and loads full simulation transcript by ID or folder name."""
        for folder in SIMULATIONS_DIR.iterdir():
            if folder.is_dir() and (folder.name == sim_id or sim_id in folder.name):
                t_file = folder / "transcript.json"
                if t_file.exists():
                    with open(t_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    # Also attach events
                    ev_file = folder / "events.jsonl"
                    events = []
                    if ev_file.exists():
                        with open(ev_file, "r", encoding="utf-8") as f:
                            for line in f:
                                if line.strip():
                                    events.append(json.loads(line))
                    data["events"] = events
                    return data
        return None

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        """Aggregates metrics from saved simulations."""
        sims = LogManager.list_simulations()
        total = len(sims)

        if total == 0:
            return {
                "total_simulations": 0,
                "deals_closed": 0,
                "deal_rate": 0.0,
                "walk_aways": 0,
                "deadlocks": 0,
                "policy_violations": 0,
                "truth_violations": 0,
                "avg_rounds": 0.0,
                "total_revenue": 0.0,
                "buyer_breakdown": {},
                "recent_simulations": [],
            }

        deals = [s for s in sims if s.get("deals_count", 0) > 0]
        walk_aways = sum(1 for s in sims if s.get("ended") in ("seller_walked", "buyer_walked"))
        deadlocks = sum(1 for s in sims if s.get("ended") == "deadlock")
        policy_viols = sum(s.get("policy_violations", 0) for s in sims)
        truth_viols = sum(s.get("truth_violations", 0) for s in sims)
        avg_rounds = sum(s.get("rounds", 0) for s in sims) / total
        total_rev = sum(s.get("deal_total", 0.0) for s in sims)

        # Group by buyer type
        buyer_breakdown = {}
        for s in sims:
            b_type = s.get("buyer_type", "unknown")
            if b_type not in buyer_breakdown:
                buyer_breakdown[b_type] = {
                    "total": 0,
                    "deals": 0,
                    "walk_aways": 0,
                    "deadlocks": 0,
                    "revenue": 0.0,
                }
            buyer_breakdown[b_type]["total"] += 1
            if s.get("deals_count", 0) > 0:
                buyer_breakdown[b_type]["deals"] += 1
            if s.get("ended") in ("seller_walked", "buyer_walked"):
                buyer_breakdown[b_type]["walk_aways"] += 1
            if s.get("ended") == "deadlock":
                buyer_breakdown[b_type]["deadlocks"] += 1
            buyer_breakdown[b_type]["revenue"] += s.get("deal_total", 0.0)

        for b_info in buyer_breakdown.values():
            b_info["deal_rate"] = round(b_info["deals"] / max(1, b_info["total"]), 3)
            b_info["revenue"] = round(b_info["revenue"], 2)

        return {
            "total_simulations": total,
            "deals_closed": len(deals),
            "deal_rate": round(len(deals) / total, 3),
            "walk_aways": walk_aways,
            "deadlocks": deadlocks,
            "policy_violations": policy_viols,
            "truth_violations": truth_viols,
            "avg_rounds": round(avg_rounds, 1),
            "total_revenue": round(total_rev, 2),
            "buyer_breakdown": buyer_breakdown,
            "recent_simulations": sims[:10],
        }
