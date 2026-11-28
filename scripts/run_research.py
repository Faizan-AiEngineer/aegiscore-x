import argparse
import json
import statistics
import tempfile
import tracemalloc
from collections import defaultdict
from pathlib import Path
from time import perf_counter, process_time

from aegiscore.kernel import Kernel
from aegiscore.models import ContractInput, Operation
from aegiscore.research import evaluate
from formal_models.check import run


def benchmark(directory):
    """Measure real Ed25519 + SQLite grant and resource execution on a fresh workspace."""
    tracemalloc.start()
    with tempfile.TemporaryDirectory(prefix="kernel-", dir=directory) as location:
        workspace = Path(location)
        kernel = Kernel(workspace)
        access = workspace / "access.json"
        kernel.bootstrap(access)
        users = json.loads(access.read_text())
        admin = kernel.authenticate(users["admin"]["credential"])
        reviewer = kernel.authenticate(users["reviewer"]["credential"])
        subject = kernel.register(admin, "Benchmark worker")
        actor = kernel.authenticate(subject["credential"])
        contract = kernel.draft(admin, ContractInput(
            agent=actor.id, objective="Measure local grant and execution", allowed={"bank.transfer"},
            targets={"bank.transfer": {"operations"}}, max_request=1, limits={"financial": 100},
            lifetime_seconds=900,
        ))["id"]
        kernel.contract_status(reviewer, contract, "active")
        authorize_ms, execute_ms = [], []
        cpu = process_time()
        start = perf_counter()
        for index in range(100):
            operation = Operation(id=f"measure-{index}", contract=contract, scope="bank.transfer",
                                  target="operations", units=1)
            before = perf_counter()
            grant = kernel.issue(actor, operation)["token"]
            authorized = perf_counter()
            kernel.execute(actor, operation, grant)
            authorize_ms.append((authorized - before) * 1000)
            execute_ms.append((perf_counter() - authorized) * 1000)
        duration = perf_counter() - start
        report = {
            "operations": 100, "wall_seconds": round(duration, 6),
            "cpu_seconds": round(process_time() - cpu, 6),
            "throughput_per_second": round(100 / duration, 2),
            "state_bytes": kernel.store.path.stat().st_size,
            "ledger_bytes": kernel.ledger.store.path.stat().st_size,
            "peak_traced_python_bytes": tracemalloc.get_traced_memory()[1],
        }
    tracemalloc.stop()
    for name, samples in (("authorization", authorize_ms), ("execution", execute_ms),
                          ("end_to_end", [a + b for a, b in zip(authorize_ms, execute_ms, strict=True)])):
        report[f"{name}_p50_ms"] = round(statistics.median(samples), 3)
        report[f"{name}_p95_ms"] = round(statistics.quantiles(samples, n=20)[18], 3)
    return report


def summary(evaluations):
    totals = defaultdict(lambda: defaultdict(int))
    for case in evaluations:
        if case["count"] != max(item["count"] for item in evaluations):
            continue
        for profile, result in case["results"].items():
            for metric in ("authorized", "false_blocks", "unauthorized", "prevented"):
                totals[profile][metric] += result[metric]
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description="Preserve raw model, formal and local kernel outcomes.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, default=Path(".runtime") / "benchmark")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    seeds = (11, 17) if args.development else (101, 211, 307)
    sizes = (100, 1000, 10000) if args.development else (1000, 10000, 100000)
    evaluations = [evaluate(size, seed) for seed in seeds for size in sizes]
    kernel = benchmark(args.scratch)
    result = {
        "mode": "development" if args.development else "final",
        "evaluations": evaluations, "aggregate_largest": summary(evaluations),
        "formal": [run(x) for x in (None, "budget", "revocation", "evidence")],
        "kernel": kernel,
    }
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({"aggregate_largest": result["aggregate_largest"], "kernel": kernel}, indent=2))
    failed = any(
        evaluation["results"]["full"]["unauthorized"] > 0
        or evaluation["results"]["full"]["authorized"] == 0 for evaluation in evaluations
    )
    return 1 if failed or result["formal"][0]["violations"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

