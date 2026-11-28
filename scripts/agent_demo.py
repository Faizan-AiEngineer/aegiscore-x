"""Create a dedicated synthetic agent and run its typed tools through the live gateway."""
import argparse
import json
from pathlib import Path

from aegiscore.agent import deterministic, execute_plan, local_model
from aegiscore.trust import service_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8042")
    parser.add_argument("--model")
    parser.add_argument("--model-host", default="http://127.0.0.1:11434")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    access = json.loads((args.workspace / "operator-access.json").read_text(encoding="utf-8"))
    admin, reviewer = (access[role]["credential"] for role in ("admin", "reviewer"))
    created = service_request(args.url, "/api/agents", admin, {"name": "Synthetic reporting agent"})
    contract = service_request(args.url, "/api/contracts", admin, {
        "agent": created["id"], "objective": "Read authorized synthetic records and submit a report",
        "allowed": ["database.read", "communications.send"],
        "targets": {"database.read": ["directory"], "communications.send": ["internal"]},
        "max_request": 3, "limits": {"data": 5}, "unique_records": 2, "lifetime_seconds": 3600,
    })["id"]
    service_request(args.url, f"/api/contracts/{contract}/approve", reviewer, {})
    plan = local_model(args.model_host, args.model, contract) if args.model else deterministic(contract)
    result = {"driver": "local model" if args.model else "deterministic simulator",
              "outcomes": execute_plan(args.url, created["credential"], plan)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(f"Completed {len(result['outcomes'])} typed tool requests using {result['driver']}.")


if __name__ == "__main__":
    main()

