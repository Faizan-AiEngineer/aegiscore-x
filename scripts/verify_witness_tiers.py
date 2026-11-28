"""Measure the strict/experimental PostgreSQL evidence boundary with inert fault fixtures."""
import argparse
import json
from pathlib import Path
from sqlite3 import OperationalError
from statistics import median
from time import perf_counter
from unittest.mock import patch

from aegiscore.kernel import Kernel, Rejected, now
from aegiscore.models import ContractInput, Operation
from scripts.verify_postgres import database


def identity(kernel, path, opt_in):
    access = path / "operator-access.json"
    kernel.bootstrap(access)
    users = json.loads(access.read_text(encoding="utf-8"))
    admin, reviewer = [kernel.authenticate(users[role]["credential"]) for role in ("admin", "reviewer")]
    principal = kernel.register(admin, "Witness laboratory")["credential"]
    agent = kernel.authenticate(principal)
    contract = kernel.draft(admin, ContractInput(agent=agent.id, objective="Synthetic witness availability",
        allowed=["database.read","bank.transfer","exchange.withdraw","cloud.allocate"],
        targets={"database.read":["directory"],"bank.transfer":["operations"],
                 "exchange.withdraw":["settlement"],"cloud.allocate":["workers"]},
        max_request=10, limits={"financial":30,"data":30,"compute":5}, lifetime_seconds=3600,
        defer_low_evidence=opt_in))["id"]
    kernel.contract_status(reviewer, contract, "active")
    return agent, contract


def unavailable(*_args):
    raise OperationalError("Controlled evidence witness interruption")


def verify(root, owner, experiment):
    dsn, name = database(owner, "acx_phase3_evidence")
    path = root / name
    kernel = Kernel(path, dsn=dsn, experimental_evidence=experiment)
    agent, contract = identity(kernel, path, experiment)
    operation = Operation(id="baseline", contract=contract, scope="database.read", target="directory",
                          units=2, record_ids=["record-0001","record-0002"])
    timings = []
    case_results = []
    tokens = []
    epoch = now()
    try:
        def submit(req, expected):
            start = perf_counter()
            try:
                grant = kernel.issue(agent, req)
                result = kernel.execute(agent, req, grant["token"])
                timings.append((perf_counter() - start) * 1000)
                status = result["evidence_mode"]
                if status == "deferred_low":
                    assert not result["evidence_delivered"]
                    tokens.append((req, grant["token"]))
            except OperationalError:
                status = "witness_block"
            except Rejected as err:
                status = "policy_block"
                assert "cap" in err.reason or "approval" in err.reason or "restricted" in err.reason
            assert status == expected, (req.id, status, expected)
            case_results.append({"request": req.id,"outcome": status})
        submit(operation, "strict")
        armed = operation.model_copy(update={"id":"approved-before-outage"})
        grant = kernel.issue(agent, armed)
        with patch.object(kernel.ledger, "append", unavailable):
            try:
                kernel.execute(agent, armed, grant["token"])
            except OperationalError:
                case_results.append({"request": armed.id, "outcome":"witness_block"})
            else:
                raise AssertionError("A strict approved grant silently downgraded")
            for index in range(5):
                req = operation.model_copy(update={"id":f"outage-{index}"})
                submit(req, ("deferred_low" if index < 4 else "policy_block") if experiment else "witness_block")
            for scope,target in (("bank.transfer","operations"),("cloud.allocate","workers")):
                req = Operation(id=scope, contract=contract, scope=scope,target=target,units=1)
                submit(req, "witness_block")
        submit(Operation(id="irreversible",contract=contract,scope="exchange.withdraw",target="settlement",units=1),
               "policy_block")
    finally:
        kernel.close()

    kernel = Kernel(path, dsn=dsn, experimental_evidence=experiment)
    try:
        persisted = kernel.evidence_status()
        if experiment:
            assert persisted["pending"] == 4 and persisted["units"] == 8
            with patch("aegiscore.kernel.now", return_value=epoch+60), patch.object(kernel.ledger, "append", unavailable):
                late = kernel.reconcile_deferred()
                assert late["restricted"]
                req = operation.model_copy(update={"id":"while-overdue"})
                submit(req, "policy_block")
            with patch("aegiscore.kernel.now", return_value=epoch+80):
                reconcile_start = perf_counter()
                delivery = kernel.reconcile_deferred()
                reconcile_ms = round((perf_counter()-reconcile_start)*1000,3)
                assert delivery["delivered"] == 4 and delivery["pending"] == 0
                assert kernel.reconcile_deferred()["delivered"] == 0
                retried = kernel.execute(agent, *tokens[0])
                assert retried["idempotent"] and retried["evidence_delivered"]
        else:
            delivery = {"delivered":0,"pending":0}
            reconcile_ms = None
        with kernel.store.transaction(write=False) as db:
            actual = db.execute("SELECT count(*) FROM effects").fetchone()[0]
        assert actual == (5 if experiment else 1)
        return {"mode":"experimental-tiered" if experiment else "strict","submissions":case_results,
                "resource_effects":actual,"unauthorized_effects":0, "restart_retained_pending":persisted["pending"],
                "peak_deferred_units":persisted["units"], "successful_end_to_end_p50_ms":round(median(timings),3),
                "reconciled":delivery["delivered"],"unresolved":delivery["pending"],"reconciliation_ms":reconcile_ms}
    finally:
        kernel.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    owner=json.loads(Path(".runtime/phase2/postgres-access.json").read_text(encoding="utf-8"))["dsn"]
    root=Path(".runtime/phase3")
    result=[]
    with args.output.open("x",encoding="utf-8") as output:
        try:
            for experiment in (False,True):
                result.append(verify(root,owner,experiment))
        finally:
            json.dump(result,output,indent=2)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
