"""Measure local containment and recovery and verify a contended shared cap."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from aegiscore.controls import Controls
from aegiscore.kernel import Kernel, Rejected
from aegiscore.models import ContractInput, Operation, RecoveryInput


def measure(workspace):
    kernel = Kernel(workspace)
    controls = Controls(kernel)
    keys = workspace / "access.json"
    kernel.bootstrap(keys)
    access = json.loads(keys.read_text(encoding="utf-8"))
    admin, reviewer = (kernel.authenticate(access[role]["credential"]) for role in ("admin", "reviewer"))

    def configure(name, limit):
        raw = kernel.register(admin, name)["credential"]
        actor = kernel.authenticate(raw)
        draft = kernel.draft(admin, ContractInput(
            agent=actor.id, objective="Local resilience fixture", allowed={"bank.transfer"},
            targets={"bank.transfer": {"operations"}}, max_request=limit,
            limits={"financial": limit}, lifetime_seconds=600,
        ))["id"]
        kernel.contract_status(reviewer, draft, "active")
        return actor, draft

    containment, recovery, rejected = [], [], 0
    for i in range(10):
        actor, contract = configure(f"Resilience {i}", 50)
        operation = Operation(id="pending", contract=contract, scope="bank.transfer",
                              target="operations", units=10)
        token = kernel.issue(actor, operation)["token"]
        start = perf_counter()
        incident = controls.quarantine(admin, actor.id, "Local containment measurement")["id"]
        try:
            kernel.execute(actor, operation, token)
        except Rejected as error:
            if error.status != 401:
                raise
            rejected += 1
        containment.append(round((perf_counter() - start) * 1000, 3))
        plan = controls.plan(admin, incident, RecoveryInput(reason="Independent recovery review"))["id"]
        controls.approve_recovery(reviewer, plan)
        start = perf_counter()
        replacement = controls.recover(admin, plan)
        kernel.authenticate(replacement["credential"])
        recovery.append(round((perf_counter() - start) * 1000, 3))

    actors = [configure(f"Parallel {i}", 40_000) for i in range(4)]

    def concurrent(index):
        actor, contract = actors[index % len(actors)]
        operation = Operation(id=f"parallel-{index}", contract=contract, scope="bank.transfer",
                              target="operations", units=3000)
        try:
            token = kernel.issue(actor, operation)["token"]
        except Rejected as error:
            if "Shared budget" not in error.reason:
                raise
            return False
        return kernel.execute(actor, operation, token)["effect"]["units"] == 3000

    start = perf_counter()
    with ThreadPoolExecutor(max_workers=8) as workers:
        committed = sum(workers.map(concurrent, range(40)))
    elapsed = perf_counter() - start
    assert rejected == 10 and committed == 13
    return {"trials": 10, "post_containment_rejections": rejected,
            "containment_through_rejection_ms": containment,
            "containment_median_ms": median(containment), "approved_recovery_ms": recovery,
            "approved_recovery_median_ms": median(recovery),
            "concurrent_attempts": 40, "concurrent_commits": committed,
            "concurrent_blocks": 40 - committed, "committed_financial": committed * 3000,
            "global_financial_cap": 40_000, "concurrent_elapsed_seconds": round(elapsed, 4),
            "concurrent_attempts_per_second": round(40 / elapsed, 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scratch = Path(".runtime/resilience")
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch) as directory:
        result = measure(Path(directory))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

