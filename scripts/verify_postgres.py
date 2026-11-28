"""Exercise real PostgreSQL against isolated synthetic databases on Windows."""
import argparse
import json
import subprocess
import sys
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from secrets import token_hex
from sqlite3 import OperationalError
from statistics import median
from time import perf_counter, process_time

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from aegiscore.controls import Controls
from aegiscore.kernel import Kernel, Rejected
from aegiscore.models import ContractInput, Operation


def database(owner, stem):
    name = stem + "_" + token_hex(4)
    with psycopg.connect(owner, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    return make_conninfo(owner, dbname=name), name


def setup(kernel, path, limits=40_000, agents=4):
    credentials = path / "operator-access.json"
    kernel.bootstrap(credentials)
    roles = json.loads(credentials.read_text(encoding="utf-8"))
    admin = kernel.authenticate(roles["admin"]["credential"])
    reviewer = kernel.authenticate(roles["reviewer"]["credential"])
    actor_contracts = []
    for index in range(agents):
        registration = kernel.register(admin, f"Concurrency participant {index}")
        actor = kernel.authenticate(registration["credential"])
        contract = kernel.draft(admin, ContractInput(
            agent=actor.id, objective="Synthetic cumulative reservation", allowed=["bank.transfer"],
            targets={"bank.transfer": ["operations"]}, max_request=3000,
            limits={"financial": limits}, lifetime_seconds=3600,
        ))["id"]
        kernel.contract_status(reviewer, contract, "active")
        actor_contracts.append((actor, contract))
    return admin, reviewer, actor_contracts


def percentile(values, q):
    return round(sorted(values)[round((len(values) - 1) * q)], 3)


def concurrency(owner, scratch, count):
    dsn, variant = database(owner, "acx_load")
    path = scratch / variant
    kernel = Kernel(path, dsn=dsn)
    try:
        _, _, provisioned = setup(kernel, path)
        tracemalloc.start()
        start, cpu = perf_counter(), process_time()

        def attempt(index):
            actor, contract = provisioned[index % len(provisioned)]
            operation = Operation(id=f"load-{index}", contract=contract, scope="bank.transfer",
                                  target="operations", units=3000)
            begin = perf_counter()
            try:
                token = kernel.issue(actor, operation)["token"]
            except Rejected as error:
                assert error.status == 409 and "budget" in error.reason.lower(), error.reason
                end = perf_counter()
                return False, (end - begin) * 1000, (end - begin) * 1000
            granted = perf_counter()
            result = kernel.execute(actor, operation, token)
            assert result["evidence_delivered"]
            return True, (granted - begin) * 1000, (perf_counter() - begin) * 1000

        with ThreadPoolExecutor(max_workers=8) as workers:
            outcomes = list(workers.map(attempt, range(count)))
        duration = perf_counter() - start
        cpu_seconds = process_time() - cpu
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        with kernel.store.transaction(write=False) as db:
            committed, gross = db.execute("SELECT COUNT(*),sum(units) FROM effects").fetchone().ordered
            size = db.execute("SELECT pg_database_size(current_database())").fetchone()[0]
        assert committed == sum(outcome[0] for outcome in outcomes) == 13
        assert gross == 39_000
        report = {"requests": count, "workers": 8, "committed": committed, "blocked": count - committed,
                  "gross": int(gross), "cap": 40_000, "seconds": duration, "throughput": count / duration,
                  "client_cpu_seconds": cpu_seconds, "peak_traced_python": peak, "database_bytes": size,
                  "witness_bytes": kernel.ledger.store.path.stat().st_size}
        for metric, samples in (
            ("authorization", [row[1] for row in outcomes]),
            ("end_to_end_commit", [row[2] for row in outcomes if row[0]]),
        ):
            report[f"{metric}_p50_ms"] = round(median(samples), 3)
            report[f"{metric}_p95_ms"] = percentile(samples, .95)
            report[f"{metric}_p99_ms"] = percentile(samples, .99)
        return report
    finally:
        kernel.close()


def resilience(owner, work, restart):
    dsn, variant = database(owner, "acx_resilience")
    path = work / variant
    kernel = Kernel(path, dsn=dsn)
    admin, _, provisioned = setup(kernel, path, agents=1)
    actor, contract = provisioned[0]
    operation = Operation(id="restart", contract=contract, scope="bank.transfer", target="operations", units=100)
    token = kernel.issue(actor, operation)["token"]
    try:
        def interrupted(*_):
            raise OperationalError("Controlled effect failure")
        try:
            kernel.execute(actor, operation, token, resource=interrupted)
        except OperationalError:
            pass
        else:
            raise AssertionError("Injected failed execution unexpectedly returned")
        with kernel.store.transaction(write=False) as db:
            assert db.execute("SELECT COUNT(*) FROM effects").fetchone()[0] == 0
    finally:
        kernel.close()
    if restart:
        subprocess.run([sys.executable, "-m", "scripts.postgres_local", "restart"], check=True)
    kernel = Kernel(path, dsn=dsn)
    try:
        result = kernel.execute(actor, operation, token)
        assert result["effect"]["units"] == 100
        duplicate = kernel.execute(actor, operation, token)
        assert duplicate["idempotent"] and duplicate["effect"] == result["effect"]
        second = operation.model_copy(update={"id": "after-quarantine"})
        pending = kernel.issue(actor, second)["token"]
        Controls(kernel).quarantine(admin, actor.id, "Verified revocation boundary")
        try:
            kernel.execute(actor, second, pending)
        except Rejected as error:
            assert error.status == 401
        else:
            raise AssertionError("Revoked credential executed")
        with kernel.store.transaction(write=False) as db:
            assert db.execute("SELECT COUNT(*) FROM effects").fetchone()[0] == 1
    finally:
        kernel.close()
    return {"transaction_rollback": True, "server_restarted": restart, "reservation_survived": True,
            "duplicate_effects": 0, "post_revocation_commits": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--counts", nargs="+", type=int, default=[40, 100, 500, 1000])
    parser.add_argument("--restart", action="store_true")
    args = parser.parse_args()
    work = Path(".runtime/phase2")
    owner = json.loads((work / "postgres-access.json").read_text(encoding="utf-8"))["dsn"]
    with psycopg.connect(owner) as db:
        version = db.execute("SELECT version()").fetchone()[0]
    report = {"backend": version, "runs": []}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        try:
            for count in args.counts:
                row = concurrency(owner, work, count)
                print(json.dumps(row), flush=True)
                report["runs"].append(row)
            report["resilience"] = resilience(owner, work, args.restart)
        except Exception as error:
            report["failure"] = type(error).__name__
            raise
        finally:
            json.dump(report, stream, indent=2)


if __name__ == "__main__":
    main()

