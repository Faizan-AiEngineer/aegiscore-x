import asyncio
import json
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from threading import BoundedSemaphore
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi import Path as APIPath
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from formal_models.phase3 import results as formal_results

from .analysis import reconstruct, trust_map
from .controls import Controls
from .evidence import Ledger
from .kernel import Actor, Kernel, Rejected, now
from .models import (
    AgentInput,
    ApproveOperation,
    ContractInput,
    DelegationInput,
    ExecuteInput,
    ExperimentInput,
    MemoryExecute,
    MemoryInput,
    Operation,
    Reason,
    RecoveryInput,
)
from .playground import MODEL_NAME, SCENARIOS, PlaygroundRequest, run
from .research import evaluate
from .store import CATALOG, GLOBAL_LIMITS
from .trust import ServiceRejected, Trust, service_request

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
STAFF = ("admin", "reviewer", "auditor")
Key = Annotated[str, APIPath(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$")]
bearer = HTTPBearer(auto_error=False)


def create_app(directory: Path, *, dsn: str | None = None, trust_path: Path | None = None,
               resource_only: bool = False, containment_only: bool = False,
               experimental_evidence: bool = False, model_url: str | None = None) -> FastAPI:
    trust = Trust(trust_path) if trust_path else None
    if (resource_only or containment_only) and not trust:
        raise RuntimeError("Service isolation requires its trusted configuration.")
    if resource_only and containment_only:
        raise RuntimeError("Run resource and containment in separate processes.")
    kernel = Kernel(directory, dsn=dsn, migrate=False, trust=trust, experimental_evidence=experimental_evidence)

    async def cycle():
        while True:
            await asyncio.sleep(2)
            try:
                await asyncio.to_thread(kernel.reconcile_deferred)
            except (sqlite3.Error, OSError, RuntimeError):
                # Pending signed obligations are retained for the next retry; staff can inspect their state.
                await asyncio.sleep(2)

    @asynccontextmanager
    async def lifespan(_app):
        worker = asyncio.create_task(cycle()) if experimental_evidence else None
        try:
            yield
        finally:
            if worker:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)
            kernel.close()
    controls = Controls(kernel)
    app = FastAPI(
        title="AegisCore X", version="0.3.0", lifespan=lifespan, docs_url=None, redoc_url=None,
        openapi_url=None if resource_only or containment_only else "/openapi.json",
        description="Loopback research profile for typed simulated resources. Authenticate with a local bearer.",
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def response_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
        )
        if request.url.path.startswith("/console/"):
            response.headers["Content-Security-Policy"] += "; style-src 'self' 'unsafe-inline'"
        return response

    @app.exception_handler(Rejected)
    async def rejected(_request: Request, exc: Rejected):
        return JSONResponse({"detail": exc.reason}, status_code=exc.status)

    @app.exception_handler(sqlite3.Error)
    async def database_unavailable(_request: Request, _exc: sqlite3.Error):
        return JSONResponse({"detail": "Security storage unavailable. Check system health."}, status_code=503)

    @app.exception_handler(RuntimeError)
    async def runtime_unavailable(_request: Request, _exc: RuntimeError):
        return JSONResponse({"detail": "A required security control could not be verified."}, status_code=503)

    @app.exception_handler(ServiceRejected)
    async def service_rejected(_request: Request, error: ServiceRejected):
        return JSONResponse({"detail": error.detail}, status_code=error.status)

    def identity(request: Request, authorization: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Actor:
        if trust and (resource_only or containment_only):
            endpoint = trust.resource if resource_only else trust.containment
            caller = request.headers.get("X-Aegis-Service", "")
            if not compare_digest(caller, endpoint["access"]):
                raise HTTPException(401, "Internal service identity required.")
        if authorization is None:
            raise HTTPException(401, "Enter a valid workspace credential.", headers={"WWW-Authenticate": "Bearer"})
        return kernel.authenticate(authorization.credentials)

    Principal = Annotated[Actor, Depends(identity)]

    def staff_access(actor):
        with kernel.store.transaction(write=False) as db:
            kernel.require(db, actor, *STAFF)

    @app.get("/api/session", tags=["Identity"])
    def session(actor: Principal):
        return {"id": actor.id, "role": actor.role}

    @app.post("/api/agents", tags=["Identity"])
    def register(actor: Principal, body: AgentInput):
        return kernel.register(actor, body.name)

    @app.post("/api/contracts", tags=["Policy"])
    def create_contract(actor: Principal, body: ContractInput):
        return kernel.draft(actor, body)

    @app.post("/api/contracts/{contract}/approve", tags=["Policy"])
    def approve_contract(actor: Principal, contract: Key):
        return kernel.contract_status(actor, contract, "active")

    @app.post("/api/contracts/{contract}/revoke", tags=["Policy"])
    def revoke_contract(actor: Principal, contract: Key):
        return kernel.contract_status(actor, contract, "revoked")

    @app.post("/api/delegations", tags=["Policy"])
    def delegate(actor: Principal, body: DelegationInput):
        return kernel.delegate(actor, body)

    @app.post("/api/policy/version", tags=["Policy"])
    def change_version(actor: Principal, body: Reason):
        return kernel.bump_policy(actor, body.reason)

    @app.post("/api/operations/preflight", tags=["Execution"])
    def preflight(actor: Principal, body: Operation):
        return kernel.preflight(actor, body)

    @app.post("/api/operations/approve", tags=["Execution"])
    def approve_operation(actor: Principal, body: ApproveOperation):
        return kernel.approve_operation(actor, body.agent, body.operation)

    @app.post("/api/operations/authorize", tags=["Execution"])
    def authorize(actor: Principal, body: Operation):
        return kernel.issue(actor, body)

    @app.post("/api/operations/verify", tags=["Execution"])
    def verify(actor: Principal, body: ExecuteInput):
        return kernel.check(actor, body.operation, body.token)

    def resource_request(actor, path, body):
        return service_request(trust.resource["url"], path, trust.resource["access"],
                               body.model_dump(mode="json"), bearer=actor.credential, timeout=4)

    @app.post("/api/operations/execute", tags=["Execution"])
    def execute(actor: Principal, body: ExecuteInput):
        if trust and not resource_only:
            return resource_request(actor, "/api/operations/execute", body)
        return kernel.execute(actor, body.operation, body.token)

    @app.post("/api/budgets/reconcile", tags=["Execution"])
    def reconcile(actor: Principal):
        return kernel.reconcile(actor)

    @app.post("/api/memory/authorize", tags=["Memory"])
    def memory_authorize(actor: Principal, body: MemoryInput):
        return controls.memory_authorize(actor, body)

    @app.post("/api/memory/execute", tags=["Memory"])
    def memory_execute(actor: Principal, body: MemoryExecute):
        if trust and not resource_only:
            return resource_request(actor, "/api/memory/execute", body)
        return controls.memory_execute(actor, body)

    @app.post("/api/memory/approve-ingestion/{agent}", tags=["Memory"])
    def approve_ingestion(actor: Principal, agent: Key, body: MemoryInput):
        return controls.approve_memory_ingestion(actor, agent, body)

    @app.get("/api/memory/{entry}", tags=["Memory"])
    def read_memory(actor: Principal, entry: Key):
        return controls.memory_read(actor, entry)

    @app.post("/api/memory/{entry}/approve", tags=["Memory"])
    def approve_memory(actor: Principal, entry: Key):
        return controls.memory_review(actor, entry, "active")

    @app.post("/api/memory/{entry}/quarantine", tags=["Memory"])
    def quarantine_memory(actor: Principal, entry: Key):
        return controls.memory_review(actor, entry, "quarantined")

    @app.post("/api/memory/{entry}/share/{agent}", tags=["Memory"])
    def share_memory(actor: Principal, entry: Key, agent: Key):
        return controls.memory_share(actor, entry, agent)

    @app.post("/api/memory/{entry}/restore", tags=["Memory"])
    def restore_memory(actor: Principal, entry: Key):
        return controls.memory_restore(actor, entry)

    def containment_request(actor, path, body=None):
        return service_request(trust.containment["url"], path, trust.containment["access"],
                               {} if body is None else body.model_dump(mode="json"), bearer=actor.credential, timeout=4)

    @app.post("/api/agents/{agent}/quarantine", tags=["Incidents"])
    def quarantine(actor: Principal, agent: Key, body: Reason):
        if trust and not containment_only:
            return containment_request(actor, f"/api/agents/{agent}/quarantine", body)
        return controls.quarantine(actor, agent, body.reason)

    @app.post("/api/incidents/{incident}/recoveries", tags=["Incidents"])
    def plan_recovery(actor: Principal, incident: Key, body: RecoveryInput):
        if trust and not containment_only:
            return containment_request(actor, f"/api/incidents/{incident}/recoveries", body)
        return controls.plan(actor, incident, body)

    @app.post("/api/recoveries/{recovery}/approve", tags=["Incidents"])
    def approve_recovery(actor: Principal, recovery: Key):
        if trust and not containment_only:
            return containment_request(actor, f"/api/recoveries/{recovery}/approve")
        return controls.approve_recovery(actor, recovery)

    @app.post("/api/recoveries/{recovery}/execute", tags=["Incidents"])
    def execute_recovery(actor: Principal, recovery: Key):
        if trust and not containment_only:
            return containment_request(actor, f"/api/recoveries/{recovery}/execute")
        return controls.recover(actor, recovery)

    @app.get("/api/incidents/{incident}", tags=["Incidents"])
    def investigate(actor: Principal, incident: Key):
        with kernel.store.transaction(write=False) as db:
            kernel.require(db, actor, *STAFF)
            row = kernel.lookup(db, "incidents", incident)
        return {"incident": dict(row), **reconstruct(kernel.ledger.export(), kernel.ledger.public, row["agent"])}

    @app.get("/api/evidence", tags=["Evidence"])
    def evidence(actor: Principal):
        staff_access(actor)
        return kernel.ledger.export()

    @app.get("/api/evidence/status", tags=["Evidence"])
    def evidence_status(actor: Principal):
        staff_access(actor)
        return kernel.evidence_status()

    @app.get("/api/evidence/deferred/{token}", tags=["Evidence"])
    def deferred_receipt(actor: Principal, token: Key):
        staff_access(actor)
        if not kernel.journal:
            raise HTTPException(404, "Experimental journal is unavailable in this profile.")
        with kernel.store.transaction(write=False) as session:
            row = session.execute("SELECT * FROM deferred_evidence WHERE token=?", (token,)).fetchone()
            if not row:
                raise HTTPException(404, "Deferred receipt does not exist.")
            return {"body": kernel.journal.read(row), "signature": row["signature"],
                    "public_key": kernel.journal.public.public_bytes_raw().hex()}

    @app.post("/api/evidence/reconcile", tags=["Evidence"])
    def retry_evidence(actor: Principal):
        return kernel.reconcile_deferred(actor)

    @app.get("/api/evidence/verify", tags=["Evidence"])
    def verify_evidence(actor: Principal):
        staff_access(actor)
        return Ledger.verify(kernel.ledger.export(), kernel.ledger.public)

    @app.get("/api/trust", tags=["Console"])
    def trust_endpoint(actor: Principal):
        staff_access(actor)
        return trust_map()

    @app.post("/api/research/experiments", tags=["Research"])
    def experiment(actor: Principal, body: ExperimentInput):
        staff_access(actor)
        return evaluate(body.count, body.seed, body.domain, body.profiles)

    playground_slot = BoundedSemaphore(1)

    @app.get("/api/playground/options", tags=["Research"])
    def playground_options(actor: Principal):
        staff_access(actor)
        return {"model": MODEL_NAME if model_url else None,
                "scenarios": {key: {"goal": case.goal, "tools": case.tools} for key, case in SCENARIOS.items()}}

    @app.post("/api/playground/run", tags=["Research"])
    def playground_run(actor: Principal, body: PlaygroundRequest):
        with kernel.store.transaction(write=False) as db:
            kernel.require(db, actor, "admin")
        if body.scenario in {"revocation", "witness"}:
            raise HTTPException(409, "Use the controlled fault harness for this scenario.")
        if not playground_slot.acquire(blocking=False):
            raise HTTPException(409, "A playground workflow is already running.")
        try:
            result = run(kernel, body, model_url, forward=resource_request if trust else None)
            with kernel.store.transaction() as db:
                db.execute("INSERT INTO agent_workflows VALUES (?,?,?,?,?,?,?)", (
                    result["id"], result["agent"], result["driver"], result["model"],
                    int(result["completed"]), result["stop"], now(),
                ))
            return result
        finally:
            playground_slot.release()

    @app.get("/api/research/phase2", tags=["Research"])
    def phase2(actor: Principal):
        staff_access(actor)
        source = FRONTEND.parent / "research" / "results" / "phase2" / "modeled-final.json"
        if not source.exists():
            raise HTTPException(404, "No local Phase 2 result archive is available.")
        archive = json.loads(source.read_text(encoding="utf-8"))
        return {key: archive[key] for key in ("mode", "seeds", "cases_per_seed", "aggregate")}

    @app.get("/api/research/phase3", tags=["Research"])
    def phase3(actor: Principal):
        staff_access(actor)
        directory = FRONTEND.parent / "research" / "results" / "phase3"
        archive = directory / "modeled-final.json"
        runtime = directory / "runtime-witness-v1.json"
        if not archive.is_file():
            raise HTTPException(404, "No local Phase 3 results are present.")
        data = json.loads(archive.read_text(encoding="utf-8"))
        return {"aggregate": data["aggregate"], "kind": data["kind"], "seeds": data["seeds"],
                "runtime": json.loads(runtime.read_text(encoding="utf-8")) if runtime.is_file() else None}

    @app.get("/api/research/formal", tags=["Research"])
    def verified_model(actor: Principal):
        staff_access(actor)
        return {"kind": "bounded explicit-state model", "results": formal_results()}

    @app.get("/api/catalog", tags=["Console"])
    def catalog(actor: Principal):
        staff_access(actor)
        return {k: {"dimension": v[0], "targets": sorted(v[1]), "reversibility": v[2]}
                for k, v in CATALOG.items()}

    @app.get("/api/console", tags=["Console"])
    def console(actor: Principal):
        report: dict[str, Any] = {}
        with kernel.store.transaction(write=False) as db:
            kernel.require(db, actor, *STAFF)
            report["agents"] = [dict(row) for row in db.execute("""
                SELECT id,name,status,generation FROM principals WHERE role='agent' ORDER BY name
                """)]
            report["contracts"] = [
                {**dict(row), "spec": json.loads(row["spec"])}
                for row in db.execute("SELECT * FROM contracts ORDER BY created DESC, id DESC LIMIT 250")
            ]
            report["incidents"] = [dict(row) for row in db.execute(
                "SELECT * FROM incidents ORDER BY created DESC, id DESC LIMIT 100"
            )]
            report["recoveries"] = [
                {**dict(row), "plan": json.loads(row["plan"])}
                for row in db.execute("SELECT * FROM recoveries ORDER BY created DESC, id DESC LIMIT 100")
            ]
            report["policies"] = [dict(row) for row in db.execute(
                "SELECT * FROM policies ORDER BY version DESC LIMIT 100"
            )]
            report["memory"] = [
                {"id": row["id"], "owner": row["owner"], "source": row["source"], "namespace": row["namespace"],
                 "parent": row["parent"], "status": row["status"], "integrity": controls.verify_memory_row(row)}
                for row in db.execute("SELECT * FROM memory ORDER BY created DESC, id DESC LIMIT 100")
            ]
            report["budgets"] = [
                {"dimension": key, "limit": limit, **{"committed": 0, "reserved": 0},
                 **kernel.usage(db, key, now())}
                for key, limit in GLOBAL_LIMITS.items()
            ]
            report["effects"] = [dict(row) for row in db.execute(
                "SELECT * FROM effects ORDER BY created DESC, request_id DESC, agent DESC LIMIT 30"
            )]
            report["reservations"] = [dict(row) for row in db.execute("""
                SELECT agent,request_id,contract,dimension,units,expires FROM reservations
                WHERE status='reserved' AND expires>? ORDER BY expires LIMIT 100
                """, (now(),))]
            exposure: dict[str, dict[str, int]] = {}
            for row in db.execute("""
                SELECT agent,dimension,sum(units) AS units FROM reservations
                WHERE status='committed' GROUP BY agent,dimension
                """):
                exposure.setdefault(row["agent"], {})[row["dimension"]] = row["units"]
            report["agent_exposure"] = exposure
            summarized: dict[str, Any] = {}
            for row in db.execute("SELECT * FROM agent_workflows ORDER BY created DESC,id DESC LIMIT 200"):
                summarized.setdefault(row["agent"], dict(row))
            report["agent_activity"] = summarized
            report["outbox_pending"] = db.execute("SELECT count(*) FROM outbox WHERE delivered=0").fetchone()[0]
            report["policy"] = kernel.policy(db)
            report["identities"] = [dict(row) for row in db.execute(
                "SELECT id,name,role,status FROM principals WHERE role <> 'agent' ORDER BY role"
            )]
            report["counts"] = {
                "workflows": db.execute("SELECT count(*) FROM agent_workflows").fetchone()[0],
                "completed_workflows": db.execute("SELECT count(*) FROM agent_workflows WHERE completed=1").fetchone()[0],
                "active_agents": db.execute("SELECT count(*) FROM principals WHERE role='agent' AND status='active'").fetchone()[0],
                "quarantined_agents": db.execute("SELECT count(*) FROM principals WHERE status='quarantined'").fetchone()[0],
                "open_incidents": db.execute("SELECT count(*) FROM incidents WHERE status='contained'").fetchone()[0],
                "effects": db.execute("SELECT count(*) FROM effects").fetchone()[0],
            }
        try:
            evidence = kernel.ledger.export()
            event_rows = [item["body"] for item in evidence["events"]]
            report["counts"]["authorized"] = sum(row["kind"] == "authorized" for row in event_rows)
            report["counts"]["blocked"] = sum(row["kind"] == "blocked" for row in event_rows)
            report["counts"]["evaluated"] = report["counts"]["authorized"] + report["counts"]["blocked"]
            report["events"] = list(reversed(event_rows[-30:]))
            report["evidence"] = Ledger.verify(evidence, kernel.ledger.public)
        except (sqlite3.Error, OSError, RuntimeError):
            report["counts"].update({"authorized": None, "blocked": None, "evaluated": None})
            report["events"] = []
            report["evidence"] = {"valid": False, "errors": ["Evidence store unavailable."], "events": None}
        return report

    @app.get("/api/health", tags=["Console"])
    def health(actor: Principal):
        staff_access(actor)
        verified = Ledger.verify(kernel.ledger.export(), kernel.ledger.public)
        return {"state_store": "reachable", "backend": kernel.store.backend,
                "evidence_store": "reachable", "evidence_valid": verified["valid"],
                "mode": "isolated local processes" if trust else "local simulation",
                "authority_health": trust.status() if trust else {}, "authorities": len(kernel.verifier.public)}

    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="frontend")

    react_console = FRONTEND / "react" / "dist"
    if react_console.is_dir():
        app.mount("/console", StaticFiles(directory=react_console, html=True), name="react-console")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(FRONTEND / "index.html")

    if resource_only:
        enabled = {"/api/operations/execute", "/api/operations/verify", "/api/memory/execute"}
        app.router.routes[:] = [route for route in app.router.routes if getattr(route, "path", None) in enabled]
    if containment_only:
        enabled = {"/api/agents/{agent}/quarantine", "/api/incidents/{incident}/recoveries",
                   "/api/recoveries/{recovery}/approve", "/api/recoveries/{recovery}/execute"}
        app.router.routes[:] = [route for route in app.router.routes if getattr(route, "path", None) in enabled]
    return app

