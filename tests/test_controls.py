import copy
import sqlite3

import pytest
from conftest import create_agent, create_contract
from test_kernel import operation

from aegiscore.analysis import reconstruct, trust_map
from aegiscore.controls import Controls
from aegiscore.evidence import Ledger
from aegiscore.kernel import Kernel, Rejected
from aegiscore.models import MemoryExecute, MemoryInput, RecoveryInput


def test_memory_provenance_and_sharing(system):
    kernel, staff = system
    controls = Controls(kernel)
    agent, _ = create_agent(kernel, staff)
    recipient, _ = create_agent(kernel, staff)
    contract = create_contract(
        kernel, staff, agent, allowed=["memory.ingest"],
        targets={"memory.ingest": ["knowledge"]}, limits={"operations": 5},
    )

    def ingest(label, source, parent=None):
        request = MemoryInput(operation=operation(contract, id=label, scope="memory.ingest",
                                                   target="knowledge", units=1),
                              source=source, content=f"Fixture {label}", parent=parent)
        token = controls.memory_authorize(agent, request)["token"]
        return controls.memory_execute(agent, MemoryExecute(**request.model_dump(), token=token))["entry"]

    unsafe = ingest("restricted-source", "system_policy")
    assert controls.memory_read(staff["auditor"], unsafe)["status"] == "quarantined"
    with pytest.raises(Rejected, match="eligible"):
        controls.memory_review(staff["reviewer"], unsafe, "active")
    first = ingest("weather-observation", "agent_observation")
    with pytest.raises(Rejected, match="approved"):
        controls.memory_read(agent, first)
    controls.memory_review(staff["reviewer"], first, "active")
    with pytest.raises(Rejected, match="shared"):
        controls.memory_read(recipient, first)
    controls.memory_share(staff["reviewer"], first, recipient.id)
    assert controls.memory_read(recipient, first)["content"] == "Fixture weather-observation"
    second = ingest("unusual-observation", "external_document", first)
    controls.memory_review(staff["reviewer"], second, "active")
    assert controls.memory_read(staff["auditor"], first)["status"] == "superseded"
    restored = controls.memory_restore(staff["reviewer"], first)["id"]
    assert controls.memory_read(agent, restored)["content"] == "Fixture weather-observation"
    with kernel.store.transaction() as db:
        db.execute("UPDATE memory SET content='Changed' WHERE id=?", (restored,))
        assert kernel.policy(db) == 1
    with pytest.raises(Rejected, match="integrity"):
        controls.memory_read(agent, restored)


def test_containment_rotates_identity_and_recovery_compensates_exact_effect(system):
    kernel, staff = system
    controls = Controls(kernel)
    agent, old_key = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    original = operation(contract)
    kernel.execute(agent, original, kernel.issue(agent, original)["token"])
    pending = operation(contract, id="pending")
    token = kernel.issue(agent, pending)["token"]
    incident = controls.quarantine(staff["admin"], agent.id, "Typed containment fixture")["id"]
    with pytest.raises(Rejected, match="revoked"):
        kernel.authenticate(old_key)
    with pytest.raises(Rejected, match="current"):
        kernel.execute(agent, pending, token)
    plan = controls.plan(staff["admin"], incident,
                         RecoveryInput(reason="Approved compensation", effect=original.id,
                                       target=original.target))["id"]
    with pytest.raises(Rejected, match="approval"):
        controls.recover(staff["admin"], plan)
    with pytest.raises(Rejected, match="role"):
        controls.approve_recovery(staff["admin"], plan)
    controls.approve_recovery(staff["reviewer"], plan)
    result = controls.recover(staff["admin"], plan)
    replacement = kernel.authenticate(result["credential"])
    with pytest.raises(Rejected, match="proofs"):
        kernel.execute(replacement, pending, token)
    with pytest.raises(Rejected, match="inactive"):
        kernel.issue(replacement, operation(contract, id="new"))
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT quantity FROM resources").fetchone()[0] == 0
        assert db.execute("SELECT sum(units) FROM reservations WHERE status='committed'").fetchone()[0] == 10
    assert any(item["classification"] == "confirmed" for item in
               reconstruct(kernel.ledger.export(), kernel.ledger.public, agent.id)["findings"])


def test_outcome_delivery_is_reconciled_and_local_state_loss_preserves_evidence(system, monkeypatch):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    token = kernel.issue(agent, request)["token"]
    append = kernel.ledger.append

    def partial(event_id, kind, details):
        if kind == "outcome_observed":
            raise sqlite3.OperationalError("Simulated missed outcome acknowledgement")
        append(event_id, kind, details)

    monkeypatch.setattr(kernel.ledger, "append", partial)
    assert not kernel.execute(agent, request, token)["evidence_delivered"]
    assert reconstruct(kernel.ledger.export(), kernel.ledger.public, agent.id)["findings"][0]["classification"] == "unknown"
    monkeypatch.setattr(kernel.ledger, "append", append)
    assert kernel.reconcile(staff["admin"])["evidence_delivered"]
    evidence_path = kernel.ledger.store.path
    public = kernel.ledger.public
    kernel.store.path.rename(kernel.store.path.with_suffix(".unavailable"))
    export = Ledger.read_export(evidence_path)
    assert reconstruct(export, public, agent.id)["findings"][0]["classification"] == "confirmed"
    with pytest.raises(RuntimeError, match="incomplete"):
        Kernel(evidence_path.parent)


def test_precommit_evidence_failure_prevents_effect(system, monkeypatch):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    token = kernel.issue(agent, request)["token"]

    def unavailable(*args):
        raise sqlite3.OperationalError("Simulated evidence outage")

    monkeypatch.setattr(kernel.ledger, "append", unavailable)
    with pytest.raises(sqlite3.OperationalError, match="outage"):
        kernel.execute(agent, request, token)
    with kernel.store.transaction(write=False) as db:
        assert not db.execute("SELECT * FROM effects").fetchall()


def test_checkpoint_and_tampering(system):
    kernel, staff = system
    create_agent(kernel, staff)
    prior = kernel.ledger.export()
    create_agent(kernel, staff)
    complete = kernel.ledger.export()
    assert Ledger.verify(complete, kernel.ledger.public, prior["checkpoint"]["head"])["valid"]
    assert not Ledger.verify(prior, kernel.ledger.public, complete["checkpoint"]["head"])["valid"]
    edited = copy.deepcopy(complete)
    edited["events"][0]["body"]["kind"] = "edited"
    assert not Ledger.verify(edited, kernel.ledger.public)["valid"]
    with kernel.ledger.store.transaction() as db:
        db.execute("DELETE FROM evidence WHERE seq=(SELECT max(seq) FROM evidence)")
    assert not Ledger.verify(kernel.ledger.export(), kernel.ledger.public)["valid"]
    with pytest.raises(RuntimeError, match="checkpoint"):
        create_agent(kernel, staff)
        kernel.ledger.append("new-event", "test", {})


def test_dependency_model_identifies_correlation():
    result = trust_map()
    assert ("runtime-host",) in result["minimal_assumed_sets"]
    assert len(result["minimal_assumed_sets"]) == 2


def test_resource_interruption_rolls_back_and_can_retry(system, monkeypatch):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    token = kernel.issue(agent, request)["token"]
    apply_effect = kernel._resource_effect

    def interrupt(*args):
        apply_effect(*args)
        raise sqlite3.OperationalError("Simulated resource write interrupted")

    monkeypatch.setattr(kernel, "_resource_effect", interrupt)
    with pytest.raises(sqlite3.OperationalError, match="interrupted"):
        kernel.execute(agent, request, token)
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT count(*) FROM effects").fetchone()[0] == 0
        assert db.execute("SELECT status FROM reservations WHERE id=?", (token,)).fetchone()[0] == "reserved"
    trace = reconstruct(kernel.ledger.export(), kernel.ledger.public, agent.id)
    assert trace["findings"][0]["classification"] == "unknown"
    monkeypatch.setattr(kernel, "_resource_effect", apply_effect)
    assert kernel.execute(agent, request, token)["effect"]["version"] == 1


def test_recovery_rejects_changed_snapshot(system):
    kernel, staff = system
    controls = Controls(kernel)
    agent, _ = create_agent(kernel, staff)
    other, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    other_contract = create_contract(kernel, staff, other)
    first = operation(contract)
    kernel.execute(agent, first, kernel.issue(agent, first)["token"])
    incident = controls.quarantine(staff["admin"], agent.id, "Containment")["id"]
    plan = controls.plan(staff["admin"], incident, RecoveryInput(
        reason="Compensate first effect", effect=first.id, target=first.target,
    ))["id"]
    controls.approve_recovery(staff["reviewer"], plan)
    second = operation(other_contract)
    kernel.execute(other, second, kernel.issue(other, second)["token"])
    with pytest.raises(Rejected, match="changed"):
        controls.recover(staff["admin"], plan)
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT status FROM principals WHERE id=?", (agent.id,)).fetchone()[0] == "quarantined"
        assert db.execute("SELECT quantity FROM resources").fetchone()[0] == 20

