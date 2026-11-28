"""Verify the isolated gateway, resource, containment and five authority processes."""
import argparse
import json
import os
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from secrets import token_urlsafe
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from aegiscore.agent import deterministic, execute_plan
from aegiscore.authority import prepare
from aegiscore.evidence import AUTHORITIES
from aegiscore.kernel import Kernel
from aegiscore.trust import ServiceRejected, Trust, service_request
from scripts.verify_postgres import database

READERS = {
    "identity": ["principals"],
    "policy": ["principals", "policies", "contracts", "effects", "approvals"],
    "exposure": ["principals", "policies", "contracts", "effects", "reservations",
                 "reservation_scopes", "exposure_records"],
}


def spawn_roles(dsn, prefix):
    endpoints = {}
    with psycopg.connect(dsn) as admin:
        for role, objects in READERS.items():
            identity = sql.Identifier(prefix + "_" + role)
            password = token_urlsafe(24)
            admin.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(identity, sql.Literal(password)))
            admin.execute(sql.SQL("GRANT SELECT ON {} TO {}").format(
                sql.SQL(",").join(map(sql.Identifier, objects)), identity,
            ))
            endpoints[role] = make_conninfo(dsn, user=prefix + "_" + role, password=password)
        for role in ("gateway", "resource", "containment"):
            identity = sql.Identifier(prefix + "_" + role)
            password = token_urlsafe(24)
            admin.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(identity, sql.Literal(password)))
            if role == "resource":
                grants = {
                    "SELECT": ["schema_migrations", "settings", "transaction_guard", "principals", "policies",
                               "contracts", "effects", "approvals", "resources", "reservations", "reservation_scopes",
                               "exposure_records", "outbox", "memory"],
                    "UPDATE": ["transaction_guard", "resources", "reservations", "outbox"],
                    "INSERT": ["settings", "resources", "effects", "outbox", "memory"],
                }
                for permission, objects in grants.items():
                    admin.execute(sql.SQL("GRANT {} ON {} TO {}").format(
                        sql.SQL(permission), sql.SQL(",").join(map(sql.Identifier, objects)), identity,
                    ))
            else:
                admin.execute(sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}")
                              .format(identity))
            admin.execute(sql.SQL("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO {}").format(identity))
            endpoints[role] = make_conninfo(dsn, user=prefix + "_" + role, password=password)
    return endpoints


def check(work, owner, base_port, report):
    dsn, name = database(owner, "acx_trust")
    root = work / name
    auth = root / "authorities"
    workspace = root / "state"
    resource_workspace = root / "resource"
    containment_workspace = root / "containment"
    manifest = prepare(auth, base_port, None)
    logs = root / "logs"
    logs.mkdir()
    switches = {}

    def stop(name):
        proc, handle = switches.pop(name)
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=10)
        handle.close()

    def start(name, port, args, env):
        handle = (logs / (name + ".log")).open("a", encoding="utf-8")
        process = subprocess.Popen([sys.executable, *args, "--port", str(port)], env=os.environ | env,
                                   stdout=handle, stderr=handle)
        switches[name] = (process, handle)
        url = f"http://127.0.0.1:{port}"
        until = monotonic() + 15
        while monotonic() < until:
            if process.poll() is not None:
                raise RuntimeError(f"{name} exited. See {logs / (name + '.log')}")
            try:
                with urlopen(url, timeout=.5):
                    return url
            except HTTPError as response:
                response.close()
                return url
            except (URLError, OSError):
                sleep(.15)
        raise RuntimeError(f"{name} did not become ready.")

    def worker(role, credentials=None):
        return start(role, base_port + AUTHORITIES.index(role),
                     ["-m", "aegiscore.authority", "serve", "--directory", str(auth / role)],
                     {"AEGIS_AUTHORITY_DATABASE_URL": credentials or ""})

    def app(role, workspace, file, offset, isolated=None):
        extra = [isolated] if isolated else []
        return start(role, base_port + offset, ["-m", "aegiscore", "serve", "--directory", str(workspace),
                                               "--trust", str(auth / file), *extra],
                     {"AEGIS_DATABASE_URL": credentials[role]})

    def reject(call, wanted):
        try:
            call()
        except ServiceRejected as error:
            if error.status != wanted:
                raise AssertionError(f"Expected {wanted}; got {error.status}: {error.detail}") from error
            return error.status
        raise AssertionError("Expected authorization rejection")

    try:
        worker("evidence")
        kernel = Kernel(workspace, dsn=dsn, trust=Trust(manifest))
        operator_file = workspace / "operator-access.json"
        kernel.bootstrap(operator_file)
        kernel.close()
        for path in (resource_workspace, containment_workspace):
            path.mkdir()
            (path / "postgres-workspace.id").write_bytes((workspace / "postgres-workspace.id").read_bytes())
        credentials = spawn_roles(dsn, name)
        for role in AUTHORITIES:
            if role != "evidence":
                worker(role, credentials.get(role))
        resource_url = app("resource", resource_workspace, "resource.json", 5, "--resource-only")
        app("containment", containment_workspace, "containment.json", 6, "--containment-only")
        gateway = app("gateway", workspace, "trust.json", 7)
        report["processes"] = len(switches)
        operators = json.loads(operator_file.read_text(encoding="utf-8"))

        def invoke(kind, path, body=None):
            bearer = operators[kind]["credential"] if kind in operators else kind
            return service_request(gateway, path, bearer, body)

        health = invoke("admin", "/api/health")
        report["authority_health"] = health["authority_health"]
        assert set(health["authority_health"].values()) == {"reachable"}
        agent = invoke("admin", "/api/agents", {"name": "Scoped process test"})
        password = agent["credential"]
        contract = invoke("admin", "/api/contracts", {
            "agent": agent["id"], "objective": "Local synthetic transaction and data test",
            "allowed": ["bank.transfer", "database.read", "communications.send"],
            "targets": {"bank.transfer": ["operations"], "database.read": ["directory"],
                        "communications.send": ["internal"]},
            "max_request": 25, "limits": {"financial": 100, "data": 10}, "unique_records": 2,
            "lifetime_seconds": 1200,
        })["id"]
        invoke("reviewer", f"/api/contracts/{contract}/approve", {})
        operation = {"id": "case-1", "contract": contract, "scope": "bank.transfer", "target": "operations", "units": 2}
        grant = invoke(password, "/api/operations/authorize", operation)
        execution = {"operation": operation, "token": grant["token"]}
        report["direct_uncredentialed_resource"] = reject(
            lambda: service_request(resource_url, "/api/operations/execute", password, execution), 401)
        report["altered_action"] = reject(
            lambda: invoke(password, "/api/operations/execute", {**execution, "operation": {**operation, "units": 3}}), 403)
        stop("evidence")
        report["witness_outage"] = reject(lambda: invoke(password, "/api/operations/execute", execution), 503)
        worker("evidence")
        report["restart_then_commit"] = invoke(password, "/api/operations/execute", execution)["effect"]["units"]
        assert invoke(password, "/api/operations/execute", execution)["idempotent"]
        report["simulated_tool_results"] = [item["status"] for item in execute_plan(gateway, password, deterministic(contract))]
        assert report["simulated_tool_results"] == ["committed", "committed"]

        rotate_request = {**operation, "id": "before-rotation"}
        old = invoke(password, "/api/operations/authorize", rotate_request)["token"]
        for role in ("gateway", "resource", "containment", "policy"):
            stop(role)
        prepare(auth, base_port, "policy")
        worker("policy", credentials["policy"])
        app("resource", resource_workspace, "resource.json", 5, "--resource-only")
        app("containment", containment_workspace, "containment.json", 6, "--containment-only")
        app("gateway", workspace, "trust.json", 7)
        report["retired_key_grant"] = reject(lambda: invoke(password, "/api/operations/execute",
                                                          {"operation": rotate_request, "token": old}), 403)
        after = {**operation, "id": "after-rotation"}
        token = invoke(password, "/api/operations/authorize", after)["token"]
        incident = invoke("admin", f"/api/agents/{agent['id']}/quarantine", {"reason": "Verify isolated revocation"})
        assert incident["status"] == "contained"
        report["after_containment"] = reject(lambda: invoke(password, "/api/operations/execute",
                                                          {"operation": after, "token": token}), 401)
        report["signed_evidence"] = invoke("admin", "/api/evidence/verify")["valid"]
        assert report["signed_evidence"]
        with psycopg.connect(dsn) as conn:
            report["private_signing_keys_in_state"] = conn.execute(
                "SELECT count(*) FROM settings WHERE name LIKE 'key/%'"
            ).fetchone()[0]
            assert report["private_signing_keys_in_state"] == 0
    finally:
        for name in list(reversed(switches)):
            with suppress(OSError, subprocess.SubprocessError):
                stop(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8110)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    work = Path(".runtime/phase2").resolve()
    owner = json.loads((work / "postgres-access.json").read_text(encoding="utf-8"))["dsn"]
    report = {}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as hold:
        try:
            check(work, owner, args.port, report)
        except Exception as exc:
            report["failure"] = type(exc).__name__
            raise
        finally:
            json.dump(report, hold, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

