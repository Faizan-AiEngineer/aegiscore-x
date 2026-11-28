from sqlite3 import OperationalError

import pytest
from conftest import create_agent, create_contract

from aegiscore.deferred import DeferralDenied, Journal, tier
from aegiscore.kernel import Rejected
from aegiscore.models import Operation


@pytest.fixture
def candidate(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent, allowed=["exchange.withdraw","database.read","cloud.allocate"],
                               targets={"exchange.withdraw":["settlement"],"database.read":["directory"],"cloud.allocate":["workers"]},
                               defer_low_evidence=True, limits={"data":20,"financial":20,"compute":20})
    return kernel, staff, agent, contract


def test_irreversible_requires_exact_reviewer_approval(candidate):
    kernel, staff, agent, contract = candidate
    request = Operation(id="withdraw",contract=contract,scope="exchange.withdraw",target="settlement",units=1)
    with pytest.raises(Rejected, match="approval"):
        kernel.issue(agent, request)
    kernel.approve_operation(staff["reviewer"],agent.id,request)
    changed = request.model_copy(update={"units":2})
    with pytest.raises(Rejected, match="approval"):
        kernel.issue(agent, changed)
    grant = kernel.issue(agent, request)
    assert kernel.execute(agent,request,grant["token"])["effect"]["units"] == 1


def test_risk_tier_is_server_classified(candidate):
    _, _, _, contract = candidate
    low = Operation(id="reading",contract=contract,scope="database.read",target="directory",units=2,record_ids=["record-0001"])
    assert tier(low) == 1
    assert tier(low.model_copy(update={"target":"reports"})) == 3
    assert tier(low.model_copy(update={"units":5})) == 3
    moderate = Operation(id="compute",contract=contract,scope="cloud.allocate",target="workers",units=1)
    assert tier(moderate) == 2
    assert "risk_tier" not in Operation.model_fields


def test_conflicting_deferred_receipt_escalates_without_releasing_exposure(candidate, monkeypatch):
    kernel, _, agent, contract = candidate
    with kernel.store.transaction() as db:
        db.execute("CREATE TABLE deferred_evidence(token,units,deadline,state,body,signature,attempts,next_retry)")
    kernel.journal = Journal(kernel.signers["evidence"])
    request = Operation(id="fixture",contract=contract,scope="database.read",target="directory",units=1,record_ids=["record-0001"])
    def offline(*_):
        raise OperationalError("fixture outage")
    with monkeypatch.context() as holder:
        holder.setattr(kernel.ledger,"append",offline)
        authorization = kernel.issue(agent,request)
        assert kernel.execute(agent,request,authorization["token"])["evidence_mode"] == "deferred_low"
    def conflict(*_):
        raise RuntimeError("fixture receipt conflict")
    monkeypatch.setattr(kernel.ledger,"append",conflict)
    status = kernel.reconcile_deferred()
    assert status["restricted"] and status["pending"] == 1 and status["units"] == 1
    with kernel.store.transaction() as db:
        with pytest.raises(DeferralDenied, match="restricted"):
            kernel.journal.reserve(db,"other",1,0,[])

