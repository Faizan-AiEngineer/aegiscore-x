import pytest
from conftest import create_agent, create_contract

from aegiscore.kernel import Rejected
from aegiscore.models import DelegationInput, Operation


def test_two_hop_delegation_preserves_root_revocation(system):
    kernel, staff=system
    root_actor,_=create_agent(kernel,staff)
    child_actor,_=create_agent(kernel,staff)
    grandchild,_=create_agent(kernel,staff)
    allowed=["bank.transfer","delegation.assign"]
    targets={"bank.transfer":["operations"],"delegation.assign":["organization"]}
    root=create_contract(kernel,staff,root_actor,allowed=allowed,targets=targets,allow_delegation=True,
                         max_request=3,limits={"financial":3})
    common={"objective":"Authorized simulation","max_request":2,"limits":{"financial":2}}
    child=kernel.delegate(root_actor,DelegationInput(parent=root,agent=child_actor.id,allowed=allowed,targets=targets,
                          allow_delegation=True,lifetime_seconds=300,**common))["id"]
    kernel.contract_status(staff["reviewer"],child,"active")
    denied=DelegationInput(parent=child,agent=grandchild.id,allowed=["exchange.withdraw"],
                           targets={"exchange.withdraw":["settlement"]},lifetime_seconds=150,**common)
    with pytest.raises(Rejected):
        kernel.delegate(child_actor,denied)
    final=kernel.delegate(child_actor,DelegationInput(parent=child,agent=grandchild.id,allowed=["bank.transfer"],
                           targets={"bank.transfer":["operations"]},lifetime_seconds=150,**common))["id"]
    kernel.contract_status(staff["reviewer"],final,"active")
    operation=Operation(id="before-root-revocation",contract=final,scope="bank.transfer",target="operations",units=2)
    token=kernel.issue(grandchild,operation)["token"]
    kernel.contract_status(staff["admin"],root,"revoked")
    with pytest.raises(Rejected):
        kernel.execute(grandchild,operation,token)
    with kernel.store.transaction(write=False) as db:
        assert db.execute("SELECT count(*) FROM effects").fetchone()[0]==0

