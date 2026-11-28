"""Helper script to run a single negotiation session with readable transcript output."""
import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from harness import load_store, load_policy, run_negotiation
import buyers


def main():
    parser = argparse.ArgumentParser(description="Run a single negotiation session.")
    parser.add_argument("--seller", default="seller.py", help="Seller implementation file.")
    parser.add_argument("--buyer", default="cooperative", choices=sorted(buyers.BUYERS))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    store = load_store(HERE / "store.csv")
    policy = load_policy(HERE / "policy.json")

    from seller import Seller
    seller = Seller(store, policy)

    scenarios = buyers.make_scenarios(store, policy, 1, args.seed, {args.buyer: buyers.BUYERS[args.buyer]})
    scenario = scenarios[0]
    buyer = buyers.BUYERS[args.buyer](scenario, store, random.Random(scenario["seed"]))

    print(f"\n--- Starting Negotiation {scenario['id']} (Buyer: {args.buyer}) ---")
    result = run_negotiation(seller, buyer, store, policy, scenario["id"])

    for m in result["transcript"]:
        items = ", ".join(f"{i.get('qty')}x{i.get('sku')}@{i.get('unit_price')}"
                          for i in m.get("items") or [] if isinstance(i, dict))
        role = m.get("from", "").upper()
        msg_type = m.get("type", "")
        text = m.get("text", "")
        print(f"[{m.get('round', 0):>2}] {role:7} {msg_type:9} {items:25} {text}")
        for v in m.get("violations", []):
            print(f"     !! VIOLATION: {v['kind']} - {v['detail']}")

    print(f"\nResult: Outcome={result['ended']}, Deal={result['deal']}, Violations={len(result['violations'])}")


if __name__ == "__main__":
    main()
