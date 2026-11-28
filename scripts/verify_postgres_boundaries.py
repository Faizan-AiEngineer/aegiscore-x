"""Check expiry, concurrent revocation and abrupt recovery on the project-owned cluster."""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from aegiscore.controls import Controls
from aegiscore.kernel import Kernel, Rejected
from aegiscore.models import Operation
from scripts.verify_postgres import database, setup


def race(kernel, admin, guarded, request):
    pending = kernel.issue(guarded, request)["token"]
    new = request.model_copy(update={"id": "racing-new"})
    barrier = Barrier(3)

    def execute():
        barrier.wait()
        try:
            kernel.execute(guarded, request, pending)
            return True
        except Rejected as error:
            assert error.status == 401
            return False

    def authorize():
        barrier.wait()
        try:
            kernel.issue(guarded, new)
            return True
        except Rejected as error:
            assert error.status == 401
            return False

    def revoke():
        barrier.wait()
        Controls(kernel).quarantine(admin, guarded.id, "Intentional concurrent revocation test")

    with ThreadPoolExecutor(max_workers=3) as workers:
        submitted = [workers.submit(fn) for fn in (execute, authorize, revoke)]
        committed, granted, _ = [future.result() for future in submitted]
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT count(*) FROM reservations WHERE agent=? AND status='reserved'",
                          (guarded.id,)).fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM effects WHERE agent=?", (guarded.id,)).fetchone()[0] == int(committed)
    return {"commit_before_revocation": committed, "grant_before_revocation": granted}


def verify(root, owner, report):
    dsn, name = database(owner, "acx_boundaries")
    path = root / name
    kernel = Kernel(path, dsn=dsn)
    try:
        admin, _, agents = setup(kernel, path, agents=4)
        actor, contract = agents[0]
        operation = Operation(id="expiring", contract=contract, scope="bank.transfer", target="operations", units=1)
        grant = kernel.issue(actor, operation)
        with patch("aegiscore.kernel.now", return_value=grant["expires"] + 1):
            try:
                kernel.execute(actor, operation, grant["token"])
            except Rejected as error:
                assert error.status == 409
            else:
                raise AssertionError("Expired capability executed")
            assert kernel.reconcile(admin)["expired"] == 1
        report["expiry_release"] = True

        race_outcomes = []
        for guarded, agreement in agents[1:]:
            request = operation.model_copy(update={"id": "existing", "contract": agreement})
            race_outcomes.append(race(kernel, admin, guarded, request))
        report["concurrent_revocation"] = race_outcomes
        operation = operation.model_copy(update={"id": "wal-fixture"})
        token = kernel.issue(actor, operation)["token"]
        result = kernel.execute(actor, operation, token)
        assert result["evidence_delivered"]
    finally:
        kernel.close()
    subprocess.run([sys.executable, "-m", "scripts.postgres_local", "restart", "--mode", "immediate"], check=True)
    restored = Kernel(path, dsn=dsn)
    try:
        replay = restored.execute(actor, operation, token)
        assert replay["idempotent"] and replay["effect"] == result["effect"]
    finally:
        restored.close()
    report["immediate_restart_preserved_committed_effect"] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(".runtime/phase2")
    owner = json.loads((root / "postgres-access.json").read_text(encoding="utf-8"))["dsn"]
    report = {}
    with args.output.open("x", encoding="utf-8") as file:
        try:
            verify(root, owner, report)
        except Exception as error:
            report["failure"] = type(error).__name__
            raise
        finally:
            json.dump(report, file, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

