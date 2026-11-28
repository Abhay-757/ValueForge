"""Helper wrapper to execute official evaluation with our Seller."""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description="Run official evaluation on Seller.")
    parser.add_argument("--seller", default="seller.py", help="Seller script path")
    parser.add_argument("--n", type=int, default=210, help="Number of scenarios")
    parser.add_argument("--seed", type=int, default=0, help="Random seed")
    parser.add_argument("--workers", type=int, default=4, help="Parallel workers")
    parser.add_argument("--log", default="reports/evaluation_transcripts.jsonl", help="Path to write log transcripts")
    parser.add_argument("--no-baseline", action="store_true", help="Skip baseline comparison")
    args = parser.parse_args()

    cmd = [
        sys.executable,
        str(HERE / "evaluate.py"),
        "--seller", args.seller,
        "--n", str(args.n),
        "--seed", str(args.seed),
        "--workers", str(args.workers),
        "--log", args.log
    ]
    if args.no_baseline:
        cmd.append("--no-baseline")

    print(f"Executing: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(HERE))


if __name__ == "__main__":
    main()
