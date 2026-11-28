import sqlite3

import pytest
from conftest import create_agent, create_contract
from hypothesis import given
from hypothesis import strategies as st

from aegiscore import kernel as clock
from aegiscore.kernel import Rejected
from aegiscore.models import Operation
from aegiscore.phase2_research import DEVELOPMENT, run
from formal_models.phase2 import results


def test_resource_rechecks_ttl_after_witness(system, monkeypatch):
    kernel, staff = system
    actor, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, actor)
    operation = Operation(id="slow-witness", scope="bank.transfer", target="operations",
                          units=1, contract=contract)
    grant = kernel.issue(actor, operation)
    append = kernel.ledger.append

    def delayed(event_id, kind, payload):
        receipt = append(event_id, kind, payload)
        if kind == "execution_started":
            monkeypatch.setattr(clock, "now", lambda: grant["expires"] + 1)
        return receipt

    monkeypatch.setattr(kernel.ledger, "append", delayed)
    with pytest.raises(Rejected, match="expired"):
        kernel.execute(actor, operation, grant["token"])
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT COUNT(*) FROM effects").fetchone()[0] == 0


def test_retained_witness_conflict_and_corrupt_duplicate(system):
    kernel, _ = system
    event = kernel.ledger.append("receipt", "fixture", {"units": 1})
    assert kernel.ledger.append("receipt", "fixture", {"units": 1}) == event
    with pytest.raises(RuntimeError, match="different content"):
        kernel.ledger.append("receipt", "fixture", {"units": 2})
    with kernel.ledger.store.transaction() as db:
        db.execute("UPDATE evidence SET signature='bad' WHERE id='receipt'")
    with pytest.raises(RuntimeError, match="failed verification"):
        kernel.ledger.append("receipt", "fixture", {"units": 1})


def test_gross_and_unique_records_use_the_same_reservations(system):
    kernel, staff = system
    actor, _ = create_agent(kernel, staff)
    contract = create_contract(
        kernel, staff, actor, allowed=["database.read"], targets={"database.read": ["directory"]},
        max_request=5, limits={"data": 5}, unique_records=2,
    )

    def operation(identifier, number):
        return Operation(id=identifier, contract=contract, scope="database.read", target="directory",
                         units=1, record_ids=[f"record-{number:04}"])

    first = operation("first", 1)
    grant = kernel.issue(actor, first)
    different = operation("first", 3)
    with pytest.raises(Rejected, match="exact action"):
        kernel.execute(actor, different, grant["token"])
    kernel.execute(actor, first, grant["token"])
    same = operation("repeated", 1)
    kernel.execute(actor, same, kernel.issue(actor, same)["token"])
    kernel.issue(actor, operation("pending", 2))
    with pytest.raises(Rejected, match="unique record"):
        kernel.issue(actor, operation("outside", 3))
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT count(*) FROM exposure_records").fetchone()[0] == 3


@given(st.lists(st.integers(min_value=1, max_value=64), min_size=1, max_size=24, unique=True))
def test_record_binding_is_canonical_but_distinguishes_different_records(numbers):
    fields = {"id": "record", "scope": "database.read", "target": "directory",
              "units": len(numbers), "contract": "intent"}
    records = [f"record-{n:04d}" for n in numbers]
    original = Operation(**fields, record_ids=records)
    reordered = Operation(**fields, record_ids=list(reversed(records)))
    changed = Operation(**fields, record_ids=[*records[1:], "record-0070"])
    assert clock.Kernel.binding("agent", original, None) == clock.Kernel.binding("agent", reordered, None)
    assert clock.Kernel.binding("agent", original, None) != clock.Kernel.binding("agent", changed, None)


def test_model_controls_and_bounded_witness_hold():
    outcomes = results()
    assert outcomes[0]["violation"] is None and outcomes[0]["reconciliation_reachable_from_all_states"]
    assert all(item["counterexample"] for item in outcomes[1:])
    report = run(DEVELOPMENT, 400)["aggregate"]
    assert report["full"]["counts"].get("deny_commit", 0) == 0
    assert report["risk_tiered"]["counts"]["peak_pending_units"] <= 8
    assert report["risk_tiered"]["counts"].get("high_without_required_evidence", 0) == 0


def test_separate_witness_outage_prevents_the_local_effect(system, monkeypatch):
    kernel, staff = system
    actor, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, actor)
    operation = Operation(id="interruption", contract=contract, scope="bank.transfer", target="operations", units=1)
    token = kernel.issue(actor, operation)["token"]
    def outage(*_):
        raise sqlite3.OperationalError("controlled storage interruption")
    monkeypatch.setattr(kernel.ledger, "append", outage)
    with pytest.raises(sqlite3.OperationalError, match="interruption"):
        kernel.execute(actor, operation, token)
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT COUNT(*) FROM effects").fetchone()[0] == 0

