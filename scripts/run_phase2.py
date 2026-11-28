import argparse
import json
from pathlib import Path

from aegiscore.phase2_research import DEVELOPMENT, FINAL, run


def main():
    args = argparse.ArgumentParser(description="Run fixed Phase 2 modeled witness and policy comparisons.")
    args.add_argument("--output", type=Path, required=True)
    args.add_argument("--development", action="store_true")
    config = args.parse_args()
    result = run(DEVELOPMENT if config.development else FINAL, 400 if config.development else 4000)
    config.output.parent.mkdir(parents=True, exist_ok=True)
    with config.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    for name, profile in result["aggregate"].items():
        counts = profile["counts"]
        print(name, counts.get("allow_commit", 0), counts.get("allow_block", 0), counts.get("deny_commit", 0),
              counts.get("high_without_required_evidence", 0), counts.get("reconciled", 0))


if __name__ == "__main__":
    main()

