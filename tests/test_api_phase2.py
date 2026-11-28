import json

from fastapi.testclient import TestClient

from aegiscore.api import create_app
from aegiscore.kernel import Kernel


def test_resource_endpoint_executes_with_local_store_and_keeps_trust_route(tmp_path):
    kernel = Kernel(tmp_path)
    access = tmp_path / "operator-access.json"
    kernel.bootstrap(access)
    roles = json.loads(access.read_text(encoding="utf-8"))

    def auth(credential):
        return {"Authorization": "Bearer " + credential}

    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1") as client:
        admin = auth(roles["admin"]["credential"])
        reviewer = auth(roles["reviewer"]["credential"])
        agent = client.post("/api/agents", headers=admin, json={"name": "Resource regression"}).json()
        draft = client.post("/api/contracts", headers=admin, json={
            "agent": agent["id"], "objective": "Exact operation regression",
            "allowed": ["bank.transfer"], "targets": {"bank.transfer": ["operations"]},
            "max_request": 2, "limits": {"financial": 2}, "lifetime_seconds": 3600,
        }).json()["id"]
        assert client.post(f"/api/contracts/{draft}/approve", headers=reviewer).status_code == 200
        request = {"id": "fixture", "contract": draft, "scope": "bank.transfer", "target": "operations", "units": 1}
        headers = auth(agent["credential"])
        token = client.post("/api/operations/authorize", headers=headers, json=request).json()["token"]
        result = client.post("/api/operations/execute", headers=headers, json={"operation": request, "token": token})
        assert result.status_code == 200 and result.json()["effect"]["units"] == 1
        assert client.get("/api/trust", headers=admin).status_code == 200
        assert client.get("/api/health", headers=admin).json()["backend"] == "sqlite-restricted"

