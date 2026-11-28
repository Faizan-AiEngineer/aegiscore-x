from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from conftest import create_agent, create_contract
from hypothesis import given, settings
from hypothesis import strategies as st

from aegiscore.evidence import Ledger
from aegiscore.kernel import Rejected
from aegiscore.models import DelegationInput, Operation


def operation(contract, id="first", units=10, **overrides):
    params = {"contract": contract, "id": id, "units": units, "scope": "bank.transfer",
              "target": "operations"}
    return Operation(**(params | overrides))


def test_exact_authorization_and_idempotency(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    with pytest.raises(Rejected, match="absent"):
        kernel.execute(agent, request, "fake")
    token = kernel.issue(agent, request)["token"]
    assert kernel.issue(agent, request)["token"] == token
    changed_amount = operation(contract, units=11)
    with pytest.raises(Rejected, match="exact"):
        kernel.execute(agent, changed_amount, token)
    with pytest.raises(Rejected, match="different"):
        kernel.issue(agent, changed_amount)
    first = kernel.execute(agent, request, token)
    second = kernel.execute(agent, request, token)
    assert first["effect"] == second["effect"] and second["idempotent"]
    assert first["effect"]["after_value"] == 10
    assert Ledger.verify(kernel.ledger.export(), kernel.ledger.public)["valid"]


def test_wrong_identity_and_missing_proof_are_rejected(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    other, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    token = kernel.issue(agent, request)["token"]
    with pytest.raises(Rejected, match="absent"):
        kernel.execute(other, request, token)
    with pytest.raises(Rejected, match="role"):
        kernel.issue(staff["admin"], request)
    with pytest.raises(Rejected, match="current"):
        kernel.issue(replace(agent, generation=99), request)
    with kernel.store.transaction() as db:
        db.execute("UPDATE reservations SET proofs='{}' WHERE id=?", (token,))
    with pytest.raises(Rejected, match="proofs"):
        kernel.execute(agent, request, token)


def test_revalidation_at_resource_boundary(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent, approval_required=["bank.transfer"])
    request = operation(contract)
    with pytest.raises(Rejected, match="approval"):
        kernel.issue(agent, request)
    kernel.approve_operation(staff["reviewer"], agent.id, request)
    token = kernel.issue(agent, request)["token"]
    assert kernel.check(agent, request, token)["valid"]
    kernel.contract_status(staff["admin"], contract, "revoked")
    with pytest.raises(Rejected, match="cancelled"):
        kernel.execute(agent, request, token)


def test_concurrent_requests_preserve_cap_and_idempotency(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)

    def attempt(index):
        request = operation(contract, id=f"parallel-{index}", units=17)
        try:
            token = kernel.issue(agent, request)["token"]
            kernel.execute(agent, request, token)
            return True
        except Rejected as exc:
            assert exc.status == 409
            return False

    with ThreadPoolExecutor(max_workers=8) as executor:
        accepted = sum(executor.map(attempt, range(24)))
    assert accepted == 5
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT sum(units) FROM effects").fetchone()[0] == 85


def test_delegation_is_attenuated_and_ancestral(system):
    kernel, staff = system
    parent, _ = create_agent(kernel, staff)
    child, _ = create_agent(kernel, staff)
    root = create_contract(
        kernel, staff, parent, allowed=["bank.transfer", "delegation.assign"],
        targets={"bank.transfer": ["operations"], "delegation.assign": ["organization"]},
        allow_delegation=True,
    )
    definition = {"parent": root, "agent": child.id, "objective": "Authorized simulation",
                  "allowed": ["bank.transfer"], "targets": {"bank.transfer": ["operations"]},
                  "max_request": 90, "limits": {"financial": 90}, "lifetime_seconds": 600}
    for override in ({"max_request": 101}, {"limits": {"financial": 101}},
                     {"targets": {"bank.transfer": ["payroll"]}}, {"lifetime_seconds": 3601}):
        with pytest.raises(Rejected, match="attenuate"):
            kernel.delegate(parent, DelegationInput(**(definition | override)))
    delegated = kernel.delegate(parent, DelegationInput(**definition))["id"]
    kernel.contract_status(staff["reviewer"], delegated, "active")
    request = operation(delegated, units=70)
    token = kernel.issue(child, request)["token"]
    with pytest.raises(Rejected, match="budget"):
        kernel.issue(parent, operation(root, units=31))
    kernel.contract_status(staff["admin"], root, "revoked")
    with pytest.raises(Rejected, match="cancelled"):
        kernel.execute(child, request, token)


@given(st.lists(st.integers(1, 100), min_size=1, max_size=40))
@settings(max_examples=40, deadline=None)
def test_accounting_inequality(amounts):
    cap = 100
    committed = reserved = 0
    for index, amount in enumerate(amounts):
        if committed + reserved + amount <= cap:
            reserved += amount
            if index % 3 != 0:
                committed, reserved = committed + amount, reserved - amount
        assert 0 <= committed + reserved <= cap


def test_global_cap_across_distinct_agents_and_contracts(system):
    kernel, staff = system
    identities = [create_agent(kernel, staff, name=f"Shared agent {i}")[0] for i in range(4)]
    contracts = [
        create_contract(kernel, staff, agent, max_request=15_000, limits={"financial": 30_000})
        for agent in identities
    ]

    def commit(index):
        request = operation(contracts[index], units=15_000)
        agent = identities[index]
        try:
            token = kernel.issue(agent, request)["token"]
        except Rejected as exc:
            assert "Shared budget" in exc.reason
            return 0
        return kernel.execute(agent, request, token)["effect"]["units"]

    with ThreadPoolExecutor(max_workers=4) as executor:
        assert sum(executor.map(commit, range(4))) == 30_000


def test_expired_reservation_and_policy_rollover(system, monkeypatch):
    from aegiscore import kernel as clock

    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    request = operation(contract)
    grant = kernel.issue(agent, request)
    monkeypatch.setattr(clock, "now", lambda: grant["expires"] + 1)
    with pytest.raises(Rejected, match="expired"):
        kernel.execute(agent, request, grant["token"])
    assert kernel.reconcile(staff["admin"])["expired"] == 1
    other = operation(contract, id="fresh")
    token = kernel.issue(agent, other)["token"]
    kernel.bump_policy(staff["admin"], "Test new version")
    with pytest.raises(Rejected, match="proofs"):
        kernel.execute(agent, other, token)


def test_dependency_order_and_audit_stage_separation(system):
    kernel, staff = system
    agent, _ = create_agent(kernel, staff)
    contract = create_contract(kernel, staff, agent)
    dependent = operation(contract, id="after", after="first")
    with pytest.raises(Rejected, match="preceding"):
        kernel.issue(agent, dependent)
    first = operation(contract)
    token = kernel.issue(agent, first)["token"]
    kernel.execute(agent, first, token)
    kernel.issue(agent, dependent)
    kinds = [item["body"]["kind"] for item in kernel.ledger.export()["events"]]
    assert kinds.count("proposed") == 3
    assert kinds.count("authorized") == 2
    assert kinds.count("execution_started") == kinds.count("outcome_observed") == 1

