import json

from fastapi.testclient import TestClient

from aegiscore.api import create_app
from aegiscore.kernel import Kernel
from aegiscore.research import PROFILES


def test_api_role_validation_and_research(tmp_path):
    kernel = Kernel(tmp_path)
    bootstrap = tmp_path / "access.json"
    kernel.bootstrap(bootstrap)
    keys = {role: {"Authorization": f"Bearer {data['credential']}"}
            for role, data in json.loads(bootstrap.read_text()).items()}
    with TestClient(create_app(tmp_path), base_url="http://localhost") as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/console").status_code == 401
        assert client.post("/api/agents", headers=keys["auditor"], json={"name": "Denied"}).status_code == 403
        assert client.post("/api/agents", headers=keys["admin"], json={"name": ""}).status_code == 422
        agent = client.post("/api/agents", headers=keys["admin"], json={"name": "Allowed"}).json()
        headers = {"Authorization": f"Bearer {agent['credential']}"}
        assert client.get("/api/console", headers=headers).status_code == 403
        assert client.get("/api/session", headers=headers).json()["role"] == "agent"
        schema = client.get("/openapi.json").json()
        assert schema["paths"]["/api/operations/execute"]["post"]["security"]
        result = client.post("/api/research/experiments", headers=keys["auditor"], json={"seed": 11}).json()
        assert set(result["results"]) == set(PROFILES)
        assert result["results"]["full"]["unauthorized"] == 0
        assert result["results"]["full"]["authorized"] > 0
        export = client.get("/api/evidence", headers=keys["auditor"])
        assert export.status_code == 200
        assert agent["credential"] not in export.text
        assert export.headers["cache-control"] == "no-store"

