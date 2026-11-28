import json

import pytest

from aegiscore.kernel import Kernel
from aegiscore.models import ContractInput


@pytest.fixture
def system(tmp_path):
    kernel = Kernel(tmp_path)
    bootstrap = tmp_path / "access.json"
    kernel.bootstrap(bootstrap)
    staff = {role: kernel.authenticate(item["credential"])
             for role, item in json.loads(bootstrap.read_text()).items()}
    return kernel, staff


def create_agent(kernel, staff, name="Test agent"):
    identity = kernel.register(staff["admin"], name)
    return kernel.authenticate(identity["credential"]), identity["credential"]


def create_contract(kernel, staff, actor, **overrides):
    base = {"agent": actor.id, "objective": "Authorized simulation", "allowed": ["bank.transfer"],
            "targets": {"bank.transfer": ["operations"]}, "max_request": 100,
            "limits": {"financial": 100}, "lifetime_seconds": 3600}
    contract = kernel.draft(staff["admin"], ContractInput(**(base | overrides)))["id"]
    kernel.contract_status(staff["reviewer"], contract, "active")
    return contract

