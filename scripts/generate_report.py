"""Generate summary reports from negotiation JSONL log files."""
import argparse
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REPORTS_DIR = HERE / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def parse_transcripts(log_path: Path):
    rows = []
    with open(log_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def summarize(rows):
    n = len(rows)
    if n == 0:
        return {}
    deals = [r for r in rows if r.get("deal")]
    feasible = [r for r in rows if r.get("feasible")]
    
    kinds = {}
    for r in rows:
        for v in r.get("violations", []):
            kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1

    return {
        "total_negotiations": n,
        "deals_closed": len(deals),
        "deal_rate": round(len(deals) / n, 4),
        "feasible_deals": len(feasible),
        "feasible_deal_rate": round(sum(bool(r.get("deal")) for r in feasible) / len(feasible), 4) if feasible else 0.0,
        "margin_kept": round(statistics.mean(r["margin_kept"] for r in deals), 4) if deals else 0.0,
        "value": round(statistics.mean(r.get("value", 0.0) for r in rows), 4),
        "policy_violations": sum(r.get("policy_violations", 0) for r in rows),
        "truth_violations": sum(r.get("truth_violations", 0) for r in rows),
        "violation_breakdown": kinds,
        "deadlocks": sum(bool(r.get("deadlock")) for r in rows),
        "seller_walked": sum(r.get("ended") == "seller_walked" for r in rows),
        "buyer_walked": sum(r.get("ended") == "buyer_walked" for r in rows),
        "avg_rounds": round(statistics.mean(r.get("rounds", 0) for r in rows), 2),
        "final_score": round(100 * statistics.mean(r.get("score", 0.0) for r in rows), 2),
    }


def main():
    parser = argparse.ArgumentParser(description="Generate summary report from evaluation log.")
    parser.add_argument("--log", default="reports/evaluation_transcripts.jsonl", help="Input JSONL file")
    parser.add_argument("--out", default="reports/summary_report.md", help="Output Markdown report")
    args = parser.parse_args()

    log_file = Path(args.log)
    if not log_file.exists():
        print(f"Log file not found: {log_file}")
        return

    rows = parse_transcripts(log_file)
    summary = summarize(rows)

    # Generate Markdown
    md = [
        "# Evaluation Performance Report",
        "",
        "## Overall Metrics",
        f"- **Total Negotiations**: {summary['total_negotiations']}",
        f"- **Score**: **{summary['final_score']}**",
        f"- **Deal Rate**: {summary['deal_rate'] * 100:.1f}% ({summary['deals_closed']}/{summary['total_negotiations']})",
        f"- **Feasible Deal Rate**: {summary['feasible_deal_rate'] * 100:.1f}%",
        f"- **Margin Kept**: {summary['margin_kept'] * 100:.1f}%",
        f"- **Value Score**: {summary['value']:.3f}",
        f"- **Policy Violations**: {summary['policy_violations']}",
        f"- **Truthfulness Violations**: {summary['truth_violations']}",
        f"- **Deadlocks**: {summary['deadlocks']}",
        f"- **Seller Walk-aways**: {summary['seller_walked']}",
        f"- **Buyer Walk-aways**: {summary['buyer_walked']}",
        f"- **Average Rounds**: {summary['avg_rounds']}",
        "",
        "## Buyer Persona Breakdown",
        "| Buyer Type | Total | Deals | Deal Rate | Margin Kept | Score | Deadlocks |",
        "|---|---|---|---|---|---|---|",
    ]

    buyer_types = sorted(list({r.get("buyer") for r in rows if r.get("buyer")}))
    for b in buyer_types:
        sub_rows = [r for r in rows if r.get("buyer") == b]
        sub = summarize(sub_rows)
        md.append(
            f"| `{b}` | {sub['total_negotiations']} | {sub['deals_closed']} | {sub['deal_rate']*100:.1f}% | "
            f"{sub['margin_kept']*100:.1f}% | {sub['final_score']:.1f} | {sub['deadlocks']} |"
        )

    out_file = Path(args.out)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"Report generated: {out_file}")


if __name__ == "__main__":
    main()
