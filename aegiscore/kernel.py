import json
import sqlite3
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from time import time
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .deferred import TRANSIENT, DeferralDenied, Journal
from .evidence import AUTHORITIES, Ledger, ProofSet, keys
from .models import ContractInput, DelegationInput, Operation
from .postgres import PostgresStore
from .store import (
    CATALOG,
    GLOBAL_LIMITS,
    GLOBAL_UNIQUE_RECORDS,
    STATE_SCHEMA,
    SYNTHETIC_RECORDS,
    Store,
    digest,
)
from .trust import ServiceRejected, Trust

TTL = 45


class Rejected(Exception):
    def __init__(self, reason: str, status: int = 403):
        self.reason, self.status = reason, status
        super().__init__(reason)


@dataclass(frozen=True)
class Actor:
    id: str
    role: str
    generation: int
    credential: str = field(default="", repr=False, compare=False)


def uid() -> str:
    return uuid4().hex


def now() -> int:
    return int(time())


def obj(model) -> dict:
    return json.loads(model.model_dump_json())


class Kernel:
    def __init__(self, directory: Path, *, dsn: str | None = None, migrate: bool = True, trust: Trust | None = None,
                 experimental_evidence: bool = False):
        state = directory / "state.sqlite3"
        evidence = directory / "evidence.sqlite3"
        marker = directory / "postgres-workspace.id"
        directory.mkdir(parents=True, exist_ok=True)
        self.trust = trust
        self.journal: Journal | None = None
        if experimental_evidence and (not dsn or trust):
            raise RuntimeError("Experimental witnessing requires local PostgreSQL with in-process proofs.")
        self.store: Store | PostgresStore
        if trust and not dsn:
            raise RuntimeError("Isolated authority processes require PostgreSQL.")
        if dsn:
            if state.exists() or (not trust and marker.exists() != evidence.exists()):
                raise RuntimeError("PostgreSQL requires its own complete workspace directory.")
            self.store = PostgresStore(dsn, migrate=migrate)
            with self.store.transaction() as db:
                installed = db.execute("SELECT value FROM settings WHERE name='workspace_id'").fetchone()
                if installed:
                    if not marker.exists() or marker.read_text(encoding="ascii").strip() != installed["value"]:
                        raise RuntimeError("Evidence workspace does not match the PostgreSQL database.")
                elif marker.exists():
                    raise RuntimeError("PostgreSQL security state is missing.")
                else:
                    workspace_id = uid()
                    with marker.open("x", encoding="ascii") as file:
                        file.write(workspace_id + "\n")
                    db.execute("INSERT INTO settings VALUES ('workspace_id',?)", (workspace_id,))
        else:
            if marker.exists() or state.exists() != evidence.exists():
                raise RuntimeError("Workspace storage is incomplete; preserve remaining files for recovery.")
            self.store = Store(state, STATE_SCHEMA)
        with self.store.transaction() as db:
            mode = "isolated-processes" if trust else "in-process"
            db.execute("INSERT INTO settings VALUES ('trust_mode',?) ON CONFLICT DO NOTHING", (mode,))
            if db.execute("SELECT value FROM settings WHERE name='trust_mode'").fetchone()[0] != mode:
                raise RuntimeError("Security process profile differs from the workspace configuration.")
            self.signers = {} if trust else keys(db)
            if experimental_evidence:
                existing = db.execute("SELECT value FROM settings WHERE name='key/deferred_local'").fetchone()
                if existing:
                    secret = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(existing["value"]))
                else:
                    secret = Ed25519PrivateKey.generate()
                    db.execute("INSERT INTO settings VALUES ('key/deferred_local',?)",
                               (secret.private_bytes_raw().hex(),))
                self.journal = Journal(secret)
        self.ledger = trust.ledger if trust else Ledger(evidence, self.signers["ledger"])
        self.verifier = trust.verifier if trust else ProofSet({
            role: self.signers[role].public_key() for role in AUTHORITIES
        })
        if not Ledger.verify(self.ledger.export(), self.ledger.public)["valid"]:
            raise RuntimeError("Workspace evidence integrity verification failed.")
        self.flush()

    def close(self):
        if isinstance(self.store, PostgresStore):
            self.store.close()

    def bootstrap(self, output: Path) -> bool:
        with self.store.transaction() as db:
            if db.execute("SELECT 1 FROM principals WHERE role='admin'").fetchone():
                return False
            startup = {}
            for role in ("admin", "reviewer", "auditor"):
                actor, credential = self._create_principal(db, role.title(), role)
                startup[role] = {"id": actor, "credential": credential}
            with output.open("x", encoding="utf-8") as handle:
                json.dump(startup, handle, indent=2)
        return True

    @staticmethod
    def _create_principal(db, name, role):
        principal, credential = uid(), token_urlsafe(32)
        db.execute("INSERT INTO principals VALUES (?,?,?,'active',1,?)",
                   (principal, name, role, digest(credential)))
        return principal, credential

    def authenticate(self, credential: str) -> Actor:
        if len(credential) > 128:
            raise Rejected("Invalid credential.", 401)
        with self.store.transaction(write=False) as db:
            row = db.execute(
                "SELECT id, role, generation FROM principals WHERE credential=? AND status='active'",
                (digest(credential),),
            ).fetchone()
            if row is None:
                raise Rejected("Invalid or revoked credential.", 401)
            return Actor(**dict(row), credential=credential)

    @staticmethod
    def require(db, actor: Actor, *roles: str):
        row = db.execute("SELECT * FROM principals WHERE id=?", (actor.id,)).fetchone()
        if not row or row["role"] != actor.role or row["generation"] != actor.generation:
            raise Rejected("Identity is no longer current.", 401)
        if row["status"] != "active":
            raise Rejected("Identity is suspended.", 401)
        if row["role"] not in roles:
            raise Rejected("Principal lacks the required role.")
        return row

    @staticmethod
    def lookup(db, table: str, key: str):
        if table not in {"principals", "contracts", "memory", "incidents", "recoveries"}:
            raise ValueError("Unknown collection")
        row = db.execute(f"SELECT * FROM {table} WHERE id=?", (key,)).fetchone()
        if row is None:
            raise Rejected("Record does not exist.", 404)
        return row

    @staticmethod
    def policy(db) -> int:
        return db.execute("SELECT max(version) FROM policies").fetchone()[0]

    @staticmethod
    def queue(db, kind: str, details: dict, event_id: str | None = None) -> None:
        db.execute("INSERT INTO outbox(id,kind,details) VALUES (?,?,?)",
                   (event_id or uid(), kind, json.dumps(details, sort_keys=True)))

    def flush(self) -> bool:
        try:
            with self.store.transaction() as db:
                rows = db.execute("SELECT * FROM outbox WHERE delivered=0 ORDER BY rowid").fetchall()
                for event in rows:
                    self.ledger.append(event["id"], event["kind"], json.loads(event["details"]))
                    db.execute("UPDATE outbox SET delivered=1 WHERE id=?", (event["id"],))
        except (sqlite3.Error, OSError, RuntimeError):
            return False
        return True

    def register(self, actor: Actor, name: str) -> dict:
        with self.store.transaction() as db:
            self.require(db, actor, "admin")
            principal, credential = self._create_principal(db, name, "agent")
            self.queue(db, "agent_registered", {"actor": actor.id, "agent": principal})
        self.flush()
        return {"id": principal, "credential": credential}

    @staticmethod
    def _spec(contract: ContractInput) -> dict:
        spec = obj(contract)
        for name in ("allowed", "prohibited", "approval_required"):
            spec[name] = sorted(spec[name])
        spec["targets"] = {scope: sorted(targets) for scope, targets in spec["targets"].items()}
        for scope, targets in spec["targets"].items():
            if not set(targets) <= CATALOG[scope][1]:
                raise Rejected("Contract target is outside the simulated resource catalog.", 422)
        return spec

    def _create_contract(self, db, actor, request, parent, expires):
        principal = self.lookup(db, "principals", request.agent)
        if principal["role"] != "agent" or principal["status"] != "active":
            raise Rejected("Contract requires an active agent.")
        spec = self._spec(request)
        contract = uid()
        db.execute("INSERT INTO contracts VALUES (?,?,?,?,?,?,?,?)",
                   (contract, request.agent, parent, json.dumps(spec), "draft", expires,
                    self.policy(db), now()))
        self.queue(db, "contract_drafted", {
            "actor": actor.id, "agent": request.agent, "contract": contract, "parent": parent,
        })
        return contract

    def draft(self, actor: Actor, request: ContractInput) -> dict:
        with self.store.transaction() as db:
            self.require(db, actor, "admin")
            contract = self._create_contract(db, actor, request, None, now() + request.lifetime_seconds)
        self.flush()
        return {"id": contract, "status": "draft"}

    def lineage(self, db, contract_id: str, timestamp: int) -> list:
        ancestry = []
        version = self.policy(db)
        while contract_id:
            record = self.lookup(db, "contracts", contract_id)
            owner = self.lookup(db, "principals", record["agent"])
            if (record["status"] != "active" or record["policy"] != version
                    or record["expires"] <= timestamp or owner["status"] != "active"):
                raise Rejected("Contract or delegated ancestor is inactive, stale, or expired.")
            ancestry.append(record)
            if len(ancestry) > 8:
                raise Rejected("Delegation depth exceeds the supported boundary.")
            contract_id = record["parent"]
        return ancestry

    def delegate(self, actor: Actor, request: DelegationInput) -> dict:
        with self.store.transaction() as db:
            self.require(db, actor, "agent")
            timestamp = now()
            ancestry = self.lineage(db, request.parent, timestamp)
            parent = ancestry[0]
            if parent["agent"] != actor.id or len(ancestry) >= 8:
                raise Rejected("Delegation requires the owning agent and available depth.")
            if request.agent in {entry["agent"] for entry in ancestry}:
                raise Rejected("Delegation cannot repeat an ancestor principal.")
            source = json.loads(parent["spec"])
            child = self._spec(request)
            expires = timestamp + request.lifetime_seconds
            if (not source["allow_delegation"] or "delegation.assign" not in source["allowed"]
                    or expires > parent["expires"] or request.objective != source["objective"]
                    or request.max_request > source["max_request"]
                    or not request.allowed <= set(source["allowed"])
                    or not set(source["prohibited"]) <= request.prohibited
                    or not (set(source["approval_required"]) & request.allowed) <= request.approval_required
                    or any(value > source["limits"].get(key, 0) for key, value in request.limits.items())
                    or self.record_limit(child) > self.record_limit(source)
                    or (child["defer_low_evidence"] and not source.get("defer_low_evidence", False))
                    or any(not set(targets) <= set(source["targets"][scope])
                           for scope, targets in child["targets"].items())):
                raise Rejected("Child contract must attenuate the parent scope, time and limits.")
            contract = self._create_contract(db, actor, request, request.parent, expires)
        self.flush()
        return {"id": contract, "status": "draft"}

    def contract_status(self, actor: Actor, contract: str, state: str) -> dict:
        with self.store.transaction() as db:
            self.require(db, actor, "reviewer" if state == "active" else "admin")
            row = self.lookup(db, "contracts", contract)
            if state == "active":
                if row["status"] != "draft" or row["expires"] <= now() or row["policy"] != self.policy(db):
                    raise Rejected("Only current, unexpired drafts can be approved.", 409)
                if row["parent"]:
                    self.lineage(db, row["parent"], now())
            db.execute("UPDATE contracts SET status=? WHERE id=?", (state, contract))
            if state == "revoked":
                self.cancel(db, contract=contract)
            self.queue(db, f"contract_{state}", {"actor": actor.id, "contract": contract,
                                                "agent": row["agent"]})
        self.flush()
        return {"id": contract, "status": state}

    @staticmethod
    def cancel(db, *, agent=None, contract=None):
        if agent is not None:
            db.execute("""
                UPDATE reservations SET status='cancelled' WHERE status='reserved' AND (
                  agent=? OR id IN (
                    SELECT s.reservation FROM reservation_scopes s
                    JOIN contracts c ON c.id=s.contract WHERE c.agent=?
                  )
                )
                """, (agent, agent))
        elif contract is not None:
            db.execute("""
                UPDATE reservations SET status='cancelled' WHERE status='reserved'
                AND id IN (SELECT reservation FROM reservation_scopes WHERE contract=?)
                """, (contract,))

    def bump_policy(self, actor, reason):
        with self.store.transaction() as db:
            self.require(db, actor, "admin")
            version = self.policy(db) + 1
            db.execute("INSERT INTO policies VALUES (?,?,?)", (version, reason, now()))
            db.execute("UPDATE reservations SET status='cancelled' WHERE status='reserved'")
            self.queue(db, "policy_version", {"actor": actor.id, "version": version})
        self.flush()
        return {"version": version}

    @staticmethod
    def binding(agent, operation, extra):
        data = obj(operation)
        if data.get("record_ids") is None:
            data.pop("record_ids", None)
        return digest({"agent": agent, "operation": data, "binding": extra})

    @staticmethod
    def record_limit(spec):
        limit = spec.get("unique_records")
        return spec["limits"].get("data", 0) if limit is None else limit

    @staticmethod
    def record_usage(db, timestamp, *, contract=None, exclude=""):
        params = (exclude, timestamp)
        join = ""
        where = ""
        if contract is not None:
            join = "JOIN reservation_scopes s ON s.reservation=r.id"
            where = "AND s.contract=?"
            params += (contract,)
        rows = db.execute(f"""
            SELECT DISTINCT e.target,e.record FROM exposure_records e
            JOIN reservations r ON r.id=e.reservation {join}
            WHERE r.id<>? AND (r.status='committed' OR (r.status='reserved' AND r.expires>?))
            {where}
        """, params)
        return {(row["target"], row["record"]) for row in rows}

    def approve_operation(self, actor: Actor, agent: str, operation: Operation) -> dict:
        with self.store.transaction() as db:
            self.require(db, actor, "reviewer")
            owner = self.lookup(db, "principals", agent)
            if owner["role"] != "agent":
                raise Rejected("Approval must identify an agent.")
            if operation.scope == "memory.ingest":
                raise Rejected("Memory uses separate provenance review.")
            binding = self.binding(agent, operation, None)
            self.evaluate(db, agent, operation, binding, now(), approval=False)
            expires = now() + 300
            db.execute("INSERT INTO approvals VALUES (?,?,?) ON CONFLICT(digest) DO UPDATE SET approver=excluded.approver,expires=excluded.expires", (binding, actor.id, expires))
            self.queue(db, "operation_approval", {"actor": actor.id, "agent": agent,
                                                   "request": operation.id, "digest": binding})
        self.flush()
        return {"digest": binding, "expires": expires}

    @staticmethod
    def usage(db, dimension, timestamp, *, contract=None, exclude=""):
        filters = """
            WHERE r.dimension=? AND r.id<>? AND (
                r.status='committed' OR (r.status='reserved' AND r.expires>?)
            )
        """
        args = (dimension, exclude, timestamp)
        join = ""
        if contract is not None:
            join = "JOIN reservation_scopes s ON s.reservation=r.id"
            filters += " AND s.contract=?"
            args += (contract,)
        rows = db.execute(f"""
            SELECT r.status, sum(r.units) AS units FROM reservations r {join}
            {filters} GROUP BY r.status
            """, args)
        return {row["status"]: int(row["units"]) for row in rows}

    def evaluate(self, db, agent, operation, binding, timestamp, *, exclude="", approval=True, check_budget=True):
        chain = self.lineage(db, operation.contract, timestamp)
        if chain[0]["agent"] != agent:
            raise Rejected("Contract is assigned to a different agent.")
        dimension, targets, _ = CATALOG[operation.scope]
        if operation.target not in targets or operation.scope == "delegation.assign":
            raise Rejected("Operation is outside the executable catalog.")
        if operation.after and not db.execute(
            "SELECT 1 FROM effects WHERE agent=? AND request_id=?", (agent, operation.after)
        ).fetchone():
            raise Rejected("Required preceding operation has no committed effect.")
        requested = {(operation.target, item) for item in operation.record_ids or []}
        if requested and not set(operation.record_ids) <= SYNTHETIC_RECORDS:
            raise Rejected("A record is outside the synthetic data catalog.")
        if (operation.scope == "database.read" and not requested
                and getattr(db, "is_postgres", False)):
            raise Rejected("PostgreSQL data reads require exact synthetic record IDs.", 422)
        for row in chain:
            spec = json.loads(row["spec"])
            if (operation.scope not in spec["allowed"] or operation.scope in spec["prohibited"]
                    or operation.target not in spec["targets"].get(operation.scope, [])
                    or operation.units > spec["max_request"]):
                raise Rejected("Operation exceeds the intent contract.")
            if approval and (operation.scope in spec["approval_required"] or operation.scope == "exchange.withdraw"):
                if not db.execute("SELECT 1 FROM approvals WHERE digest=? AND expires>?",
                                  (binding, timestamp)).fetchone():
                    raise Rejected("Operation requires current exact-action approval.")
            if not check_budget:
                continue
            spent = sum(self.usage(db, dimension, timestamp, contract=row["id"], exclude=exclude).values())
            if spent + operation.units > spec["limits"].get(dimension, 0):
                raise Rejected("Contract or ancestor budget exceeded.", 409)
            if requested:
                current = self.record_usage(db, timestamp, contract=row["id"], exclude=exclude)
                if len(current | requested) > self.record_limit(spec):
                    raise Rejected("Contract or ancestor unique record cap exceeded.", 409)
        if not check_budget:
            return chain, dimension
        global_spent = sum(self.usage(db, dimension, timestamp, exclude=exclude).values())
        if global_spent + operation.units > GLOBAL_LIMITS[dimension]:
            raise Rejected("Shared budget exceeded.", 409)
        if requested and len(self.record_usage(db, timestamp, exclude=exclude) | requested) > GLOBAL_UNIQUE_RECORDS:
            raise Rejected("Shared unique record cap exceeded.", 409)
        return chain, dimension

    def _deny(self, actor, operation, error, proposal=None):
        with self.store.transaction() as db:
            self.queue(db, "blocked", {"agent": actor.id, "request": operation.id,
                                        "scope": operation.scope, "reason": error.reason, "proposal": proposal})
        self.flush()

    def preflight(self, actor, operation):
        if operation.scope == "memory.ingest":
            raise Rejected("Memory operations require a provenance envelope.", 422)
        with self.store.transaction(write=False) as db:
            self.require(db, actor, "agent")
            chain, dimension = self.evaluate(
                db, actor.id, operation, self.binding(actor.id, operation, None), now()
            )
        return {"eligible": True, "dimension": dimension, "ancestry": [row["id"] for row in chain]}

    def _validate_path(self, operation: Operation, extra):
        if (operation.scope == "memory.ingest") != (extra is not None):
            raise Rejected("Use the endpoint for this operation's resource type.", 422)

    def envelope(self, token, actor, operation, binding, policy, expires, chain, dimension):
        return {
            "version": 2, "audience": "aegiscore-protected-resource", "token": token, "agent": actor.id,
            "generation": actor.generation, "digest": binding, "policy": policy, "expires": expires,
            "ancestry": [row["id"] for row in chain], "budget": {"dimension": dimension, "units": operation.units},
            "operation": obj(operation),
            "keys": {role: sha256(key.public_bytes_raw()).hexdigest() for role, key in self.verifier.public.items()},
        }

    def issue(self, actor: Actor, operation: Operation, extra=None) -> dict:
        self._validate_path(operation, extra)
        binding = self.binding(actor.id, operation, extra)
        proposal = None
        try:
            with self.store.transaction() as db:
                self.require(db, actor, "agent")
                timestamp = now()
                previous = db.execute("SELECT * FROM reservations WHERE agent=? AND request_id=?",
                                      (actor.id, operation.id)).fetchone()
                if previous:
                    if previous["digest"] != binding:
                        raise Rejected("Request identifier already binds a different operation.", 409)
                    if previous["status"] != "reserved" or previous["expires"] <= timestamp:
                        raise Rejected("Request identifier is already finalized or expired.", 409)
                    self.verify(db, actor, operation, previous["id"], timestamp, extra)
                    return {"token": previous["id"], "expires": previous["expires"],
                            "proofs": json.loads(previous["proofs"])}
                proposal = f"proposal-{uid()}"
                proposal_details = {"agent": actor.id, "request": operation.id, "scope": operation.scope,
                                    "contract": operation.contract, "digest": binding}
                unavailable = None
                try:
                    self.ledger.append(proposal, "proposed", proposal_details)
                except TRANSIENT as error:
                    if not self.journal:
                        raise
                    unavailable = error
                chain, dimension = self.evaluate(db, actor.id, operation, binding, timestamp)
                expires = min(timestamp + TTL, *(item["expires"] for item in chain))
                token = uid()
                envelope = self.envelope(token, actor, operation, binding, self.policy(db), expires, chain, dimension)
                record = {"agent": actor.id, "request": operation.id, "scope": operation.scope,
                          "contract": operation.contract, "token": token, "digest": binding, "proposal": proposal}
                if unavailable is None:
                    try:
                        self.ledger.append(f"auth-{token}", "authorized", record)
                    except TRANSIENT as error:
                        unavailable = error
                if unavailable is not None:
                    if not self.journal or not self.journal.eligible(operation, chain):
                        raise unavailable
                    envelope["evidence_mode"] = "deferred_low"
                if self.trust:
                    try:
                        proofs = self.trust.sign(envelope, obj(operation), extra, actor.credential)
                    except ServiceRejected as failure:
                        raise Rejected(failure.detail, failure.status) from None
                else:
                    proofs = {
                        role: self.signers[role].sign(ProofSet.message(role, envelope)).hex()
                        for role in AUTHORITIES
                    }
                if now() >= expires:
                    raise Rejected("Authorization expired while awaiting security services.", 409)
                db.execute("INSERT INTO reservations VALUES (?,?,?,?,?,?,?,?,?,?,'reserved')",
                           (token, actor.id, operation.id, operation.contract, binding,
                            json.dumps(envelope), json.dumps(proofs), dimension, operation.units, expires))
                if unavailable is not None:
                    assert self.journal is not None
                    try:
                        self.journal.reserve(db, token, operation.units, timestamp, [
                            (proposal, "proposed", proposal_details),
                            (f"auth-{token}", "authorized", record),
                        ])
                    except DeferralDenied as error:
                        raise Rejected(str(error), 409) from None
                db.executemany("INSERT INTO reservation_scopes VALUES (?,?)",
                               [(token, item["id"]) for item in chain])
                if operation.record_ids:
                    db.executemany("INSERT INTO exposure_records VALUES (?,?,?)",
                                   [(token, operation.target, item) for item in operation.record_ids])
        except Rejected as error:
            self._deny(actor, operation, error, proposal)
            raise
        return {"token": token, "expires": expires, "proofs": proofs,
                "evidence_mode": envelope.get("evidence_mode", "strict")}

    def verify(self, db, actor, operation, token, timestamp, extra=None, *, idempotent=False):
        self.require(db, actor, "agent")
        row = db.execute("SELECT * FROM reservations WHERE id=? AND agent=?", (token, actor.id)).fetchone()
        binding = self.binding(actor.id, operation, extra)
        if not row or row["digest"] != binding:
            raise Rejected("Authorization is absent or does not bind this exact action.")
        envelope = json.loads(row["envelope"])
        current = {"token": token, "agent": actor.id, "generation": actor.generation,
                   "digest": binding, "policy": self.policy(db), "expires": row["expires"]}
        if (any(envelope.get(key) != value for key, value in current.items())
                or not self.verifier.verify(envelope, json.loads(row["proofs"]))):
            raise Rejected("Authorization proofs or credential generation are invalid.")
        if not (idempotent and row["status"] == "committed"):
            if row["status"] != "reserved" or row["expires"] <= timestamp:
                raise Rejected("Authorization is expired, cancelled, or already consumed.", 409)
        if envelope.get("version") == 2:
            chain = self.lineage(db, operation.contract, timestamp)
            dimension = CATALOG[operation.scope][0]
            expected = self.envelope(token, actor, operation, binding, self.policy(db), row["expires"], chain, dimension)
            # Grants issued earlier in the v2 profile may omit the later optional record field.
            if "record_ids" not in envelope["operation"] and operation.record_ids is None:
                expected["operation"].pop("record_ids", None)
            if envelope.get("evidence_mode") == "deferred_low":
                if not self.journal or not self.journal.eligible(operation, chain):
                    raise Rejected("Deferred evidence is restricted to approved low impact.")
                expected["evidence_mode"] = "deferred_low"
                if row["status"] != "committed":
                    try:
                        self.journal.pending(db, token, timestamp)
                    except DeferralDenied as error:
                        raise Rejected(str(error), 409) from None
        else:
            expected = current if not self.trust else {}
        if envelope != expected:
            raise Rejected("Authorization proofs or credential generation are invalid.")
        if idempotent and row["status"] == "committed":
            self.lineage(db, operation.contract, timestamp)
            return row
        self.evaluate(db, actor.id, operation, binding, timestamp, exclude=token)
        return row

    def check(self, actor, operation, token):
        self._validate_path(operation, None)
        with self.store.transaction(write=False) as db:
            self.verify(db, actor, operation, token, now())
        return {"valid": True}

    def _resource_effect(self, db, actor, operation, token, timestamp):
        current = db.execute("SELECT * FROM resources WHERE scope=? AND target=?",
                             (operation.scope, operation.target)).fetchone()
        before = current["quantity"] if current else 0
        version = current["version"] + 1 if current else 1
        after = before + operation.units
        db.execute("""
            INSERT INTO resources VALUES (?,?,?,?) ON CONFLICT(scope,target)
            DO UPDATE SET quantity=excluded.quantity, version=excluded.version
            """, (operation.scope, operation.target, after, version))
        result = {"agent": actor.id, "request_id": operation.id, "reservation": token,
                  "scope": operation.scope, "target": operation.target, "units": operation.units,
                  "before_value": before, "after_value": after, "version": version,
                  "reversibility": CATALOG[operation.scope][2], "created": timestamp}
        db.execute("INSERT INTO effects VALUES (?,?,?,?,?,?,?,?,?,?,?)", tuple(result.values()))
        return result

    def execute(self, actor: Actor, operation: Operation, token: str, extra=None, resource=None) -> dict:
        self._validate_path(operation, extra)
        try:
            with self.store.transaction() as db:
                timestamp = now()
                row = self.verify(db, actor, operation, token, timestamp, extra, idempotent=True)
                deferred = json.loads(row["envelope"]).get("evidence_mode") == "deferred_low"
                if row["status"] == "committed":
                    effect = db.execute("SELECT * FROM effects WHERE reservation=?", (token,)).fetchone()
                    result = dict(effect)
                    duplicate = True
                else:
                    duplicate = False
                    record = {"agent": actor.id, "request": operation.id, "scope": operation.scope,
                              "token": token, "digest": row["digest"]}
                    if deferred:
                        assert self.journal is not None
                        self.journal.stage_start(db, token, timestamp, (f"start-{token}", "execution_started", record))
                    else:
                        self.ledger.append(f"start-{token}", "execution_started", record)
                    timestamp = now()
                    self.verify(db, actor, operation, token, timestamp, extra)
                    if resource:
                        resource(db, actor, operation, token, timestamp)
                    result = self._resource_effect(db, actor, operation, token, timestamp)
                    db.execute("UPDATE reservations SET status='committed' WHERE id=?", (token,))
                    observed_fields = {**record, "effect_version": result["version"]}
                    if deferred:
                        assert self.journal is not None
                        self.journal.complete(db, token, now(), (f"outcome-{token}", "outcome_observed", observed_fields))
                    else:
                        self.queue(db, "outcome_observed", observed_fields, f"outcome-{token}")
                    if now() >= row["expires"]:
                        raise Rejected("Authorization expired before effect commit.", 409)
        except Rejected as error:
            self._deny(actor, operation, error)
            raise
        observed = self.flush()
        if deferred:
            with self.store.transaction(write=False) as db:
                receipt = db.execute("SELECT * FROM deferred_evidence WHERE token=?", (token,)).fetchone()
                assert self.journal is not None
                observed = receipt is not None and self.journal.read(receipt)["state"] == "reconciled"
        return {"effect": result, "idempotent": duplicate, "evidence_delivered": observed,
                "evidence_mode": "deferred_low" if deferred else "strict"}

    def evidence_status(self):
        if not self.journal:
            pending_storage = pending_units = 0
            if self.store.backend == "postgresql":
                with self.store.transaction(write=False) as db:
                    totals = db.execute("""
                        SELECT count(*),coalesce(sum(units),0) FROM deferred_evidence
                        WHERE state IN ('reserved','pending','escalated')
                    """).fetchone()
                    pending_storage, pending_units = int(totals[0]), int(totals[1])
            return {"mode": "strict", "pending": pending_storage, "units": pending_units, "receipts": [],
                    "restricted": bool(pending_storage)}
        with self.store.transaction(write=False) as db:
            return self.journal.status(db, now())

    def reconcile_deferred(self, actor=None):
        with self.store.transaction() as db:
            if actor is not None:
                self.require(db, actor, "admin")
            delivered = self.journal.reconcile(db, self.ledger, now()) if self.journal else 0
        return {"delivered": delivered, **self.evidence_status()}

    def reconcile(self, actor):
        with self.store.transaction() as db:
            self.require(db, actor, "admin")
            cursor = db.execute("UPDATE reservations SET status='expired' WHERE status='reserved' AND expires<=?",
                                (now(),))
            expired = cursor.rowcount
        return {"expired": expired, "evidence_delivered": self.flush()}

