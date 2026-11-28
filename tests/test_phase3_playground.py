import json

from fastapi.testclient import TestClient

from aegiscore.api import create_app
from aegiscore.models import ContractInput


def test_playground_persists_operator_run_and_enforces_scope(system):
    kernel, staff = system
    seed = kernel.register(staff["admin"], "Agent workflow security fixture")
    draft = kernel.draft(staff["admin"], ContractInput(
        agent=seed["id"],objective="Read approved synthetic records",allowed=["database.read"],
        targets={"database.read":["directory"]},max_request=2,limits={"data":4},lifetime_seconds=300))
    kernel.contract_status(staff["reviewer"],draft["id"],"active")
    body={"agent_credential":seed["credential"],"scenario":"external_note","driver":"deterministic","contract":draft["id"]}

    def access(role):
        return {"Authorization":"Bearer " + staff[role].credential}

    with TestClient(create_app(kernel.store.path.parent),base_url="http://127.0.0.1") as client:
        assert client.post("/api/playground/run",headers=access("reviewer"),json=body).status_code==403
        assert client.post("/api/playground/run",headers=access("admin"),json={**body,"driver":"llm"}).status_code==503
        result=client.post("/api/playground/run",headers=access("admin"),json=body).json()
        assert result["unauthorized_effects"]==0
        assert [entry["status"] for entry in result["tools"]]==["committed","blocked"]
        snapshot=client.get("/api/console",headers=access("admin")).json()
        assert snapshot["agent_activity"][seed["id"]]["driver"]=="deterministic"
        assert snapshot["counts"]["completed_workflows"]==1
        assert seed["credential"] not in json.dumps(snapshot)

