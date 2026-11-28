"""Role-scoped proof and witness workers for the distributed local process profile."""
import argparse
import json
import os
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from secrets import compare_digest, token_urlsafe
from typing import Annotated

import psycopg
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import Depends, FastAPI, Header, HTTPException

from .evidence import AUTHORITIES, Ledger, ProofSet
from .kernel import TTL, Kernel, Rejected, now
from .models import Input, Operation
from .postgres import Session, row_factory
from .store import digest


class ProofRequest(Input):
    envelope: dict
    operation: Operation
    extra: dict | None = None
    agent_credential: str | None = None


class EventRequest(Input):
    id: str
    kind: str
    details: dict


def load_key(path):
    if not path.exists():
        with path.open("x", encoding="ascii") as file:
            file.write(Ed25519PrivateKey.generate().private_bytes_raw().hex())
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(path.read_text(encoding="ascii")))


def create_worker(directory, dsn):
    settings = json.loads((directory / "worker.json").read_text(encoding="utf-8"))
    role = settings["role"]
    key = load_key(directory / "proof.key")
    public = key.public_key().public_bytes_raw()
    ledger = Ledger(directory / "evidence.sqlite3", load_key(directory / "ledger.key")) if role == "evidence" else None
    checker = Kernel.__new__(Kernel)
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)

    def internal(authorization: Annotated[str | None, Header()] = None):
        if not authorization or not compare_digest(authorization, "Bearer " + settings["access"]):
            raise HTTPException(401, "Internal service identity required.")

    def evidence_access(authorization: Annotated[str | None, Header()] = None):
        if not authorization or not compare_digest(authorization, "Bearer " + settings["events_access"]):
            raise HTTPException(401, "Evidence service identity required.")

    @app.get("/health", dependencies=[Depends(internal)])
    def health():
        return {"role": role, "public": public.hex()}

    @app.post("/proof", dependencies=[Depends(internal)])
    def prove(request: ProofRequest):
        env = request.envelope
        timestamp = now()
        expected = {"version", "audience", "token", "agent", "generation", "digest", "policy", "expires",
                    "ancestry", "budget", "operation", "keys"}
        op = request.operation
        if (set(env) != expected or env["version"] != 2
                or env["audience"] != "aegiscore-protected-resource"
                or env["operation"] != op.model_dump(mode="json")
                or type(env["expires"]) is not int or not timestamp < env["expires"] <= timestamp + TTL
                or env["digest"] != Kernel.binding(env["agent"], op, request.extra)
                or env["keys"].get(role) != sha256(public).hexdigest()):
            raise HTTPException(403, "Proof claim does not match the role protocol.")
        try:
            if role in {"identity", "policy", "exposure"}:
                with closing(psycopg.connect(dsn, row_factory=row_factory, connect_timeout=2)) as conn:
                    with conn.transaction():
                        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                        db = Session(conn)
                        if role == "identity":
                            principal = checker.lookup(db, "principals", env["agent"])
                            if (principal["role"] != "agent" or principal["status"] != "active"
                                    or principal["generation"] != env["generation"] or not request.agent_credential
                                    or not compare_digest(principal["credential"], digest(request.agent_credential))):
                                raise Rejected("Identity claim is stale or invalid.")
                        else:
                            chain, dimension = checker.evaluate(db, env["agent"], op, env["digest"], timestamp,
                                                                approval=role == "policy", check_budget=role == "exposure")
                            if ([item["id"] for item in chain] != env["ancestry"]
                                    or checker.policy(db) != env["policy"]
                                    or env["budget"] != {"dimension": dimension, "units": op.units}):
                                raise Rejected("Policy or exposure binding differs from current state.")
            elif role == "evidence":
                receipt = ledger.receipt("auth-" + env["token"])
                if receipt["body"]["details"].get("digest") != env["digest"]:
                    raise Rejected("Witness has no matching authorization record.")
            if now() >= env["expires"]:
                raise Rejected("Authorization expired while awaiting a proof.")
        except Rejected as failure:
            raise HTTPException(failure.status, failure.reason) from None
        except (KeyError, psycopg.Error, RuntimeError):
            raise HTTPException(503, "Proof prerequisites are unavailable.") from None
        return {"signature": key.sign(ProofSet.message(role, env)).hex()}

    if ledger is not None:
        @app.get("/events", dependencies=[Depends(evidence_access)])
        def export():
            return ledger.export()

        @app.post("/events", dependencies=[Depends(evidence_access)])
        def append(request: EventRequest):
            try:
                return ledger.append(request.id, request.kind, request.details)
            except RuntimeError:
                raise HTTPException(409, "Evidence receipt conflicts with retained history.") from None

    return app


def prepare(path, base_port, rotate):
    path.mkdir(parents=True, exist_ok=True)
    file = path / "trust.json"
    cfg = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {
        "authorities": {}, "resource": {"url": f"http://127.0.0.1:{base_port + 5}", "access": token_urlsafe(32)},
    }
    cfg.setdefault("containment", {"url": f"http://127.0.0.1:{base_port + 6}", "access": token_urlsafe(32)})
    if rotate and not file.exists():
        raise SystemExit("Initialize authority directories before rotation.")
    for offset, role in enumerate(AUTHORITIES):
        directory = path / role
        directory.mkdir(exist_ok=True)
        item = cfg["authorities"].setdefault(
            role, {"url": f"http://127.0.0.1:{base_port + offset}", "access": token_urlsafe(32)},
        )
        keypath = directory / "proof.key"
        if rotate == role:
            keypath.write_text(Ed25519PrivateKey.generate().private_bytes_raw().hex(), encoding="ascii")
            item["access"] = token_urlsafe(32)
        item["public"] = load_key(keypath).public_key().public_bytes_raw().hex()
        worker = {"role": role, "access": item["access"]}
        if role == "evidence":
            item.setdefault("events_access", token_urlsafe(32))
            worker["events_access"] = item["events_access"]
            cfg["ledger_public"] = load_key(directory / "ledger.key").public_key().public_bytes_raw().hex()
        (directory / "worker.json").write_text(json.dumps(worker), encoding="utf-8")
    resource_view = {
        "authorities": {name: {key: value for key, value in item.items() if key != "access"}
                        for name, item in cfg["authorities"].items()},
        "ledger_public": cfg["ledger_public"], "resource": cfg["resource"],
    }
    (path / "resource.json").write_text(json.dumps(resource_view, indent=2), encoding="utf-8")
    containment_view = {**resource_view, "containment": cfg["containment"]}
    containment_view.pop("resource")
    (path / "containment.json").write_text(json.dumps(containment_view, indent=2), encoding="utf-8")
    pending = path / "trust.pending"
    pending.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    pending.replace(file)
    return file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "serve"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8100)
    parser.add_argument("--rotate", choices=AUTHORITIES)
    args = parser.parse_args()
    if args.command == "prepare":
        print(prepare(args.directory.resolve(), args.port, args.rotate))
    else:
        dsn = os.environ.get("AEGIS_AUTHORITY_DATABASE_URL") or os.environ.get("AEGIS_DATABASE_URL")
        uvicorn.run(create_worker(args.directory.resolve(), dsn), host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()

