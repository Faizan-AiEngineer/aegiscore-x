import json
from contextlib import closing
from pathlib import Path
from sqlite3 import Connection, connect
from time import time
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from .store import Store, canonical, digest

if TYPE_CHECKING:
    from .postgres import Session

AUTHORITIES = ("identity", "policy", "exposure", "environment", "evidence")
GENESIS = "0" * 64
SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, body TEXT NOT NULL,
    hash TEXT UNIQUE NOT NULL, signature TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (seq INTEGER PRIMARY KEY, head TEXT NOT NULL, signature TEXT NOT NULL);
"""


def keys(db: "Connection | Session") -> dict[str, Ed25519PrivateKey]:
    result = {}
    for name in (*AUTHORITIES, "ledger"):
        row = db.execute("SELECT value FROM settings WHERE name=?", (f"key/{name}",)).fetchone()
        if row:
            key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(row["value"]))
        else:
            key = Ed25519PrivateKey.generate()
            db.execute("INSERT INTO settings VALUES (?,?)",
                       (f"key/{name}", key.private_bytes_raw().hex()))
        result[name] = key
    return result


def signature_valid(public: Ed25519PublicKey, message: bytes, signature: str) -> bool:
    try:
        public.verify(bytes.fromhex(signature), message)
    except (InvalidSignature, ValueError, TypeError):
        return False
    return True


class ProofSet:
    def __init__(self, public: dict[str, Ed25519PublicKey]):
        self.public = public

    @staticmethod
    def message(role: str, envelope: dict) -> bytes:
        return canonical({"protocol": "aegis-operation-v1", "role": role, "envelope": envelope})

    def verify(self, envelope: dict, proofs: dict[str, str]) -> bool:
        return set(proofs) == set(AUTHORITIES) and all(
            signature_valid(self.public[role], self.message(role, envelope), proofs[role])
            for role in AUTHORITIES
        )


class Ledger:
    def __init__(self, path: Path, signer: Ed25519PrivateKey):
        self.store = Store(path, SCHEMA)
        self.signer = signer
        self.public = signer.public_key()
        with self.store.transaction() as db:
            if not db.execute("SELECT 1 FROM checkpoints LIMIT 1").fetchone():
                prior = db.execute("SELECT seq,hash FROM evidence ORDER BY seq DESC LIMIT 1").fetchone()
                self._checkpoint(db, prior["seq"] if prior else 0, prior["hash"] if prior else GENESIS)

    def _checkpoint(self, db, sequence, fingerprint):
        head = {"sequence": sequence, "hash": fingerprint,
                "public_key": self.public.public_bytes_raw().hex()}
        body = canonical(head)
        db.execute("INSERT INTO checkpoints VALUES (?,?,?)",
                   (sequence, body.decode(), self.signer.sign(body).hex()))

    def _receipt(self, row):
        body = json.loads(row["body"])
        if digest(body) != row["hash"] or not signature_valid(self.public, canonical(body), row["signature"]):
            raise RuntimeError("Retained evidence receipt failed verification.")
        return {"body": body, "hash": row["hash"], "signature": row["signature"]}

    def receipt(self, event_id: str) -> dict:
        with self.store.transaction(write=False) as db:
            row = db.execute("SELECT * FROM evidence WHERE id=?", (event_id,)).fetchone()
            if row is None:
                raise RuntimeError("Evidence receipt is missing.")
            return self._receipt(row)

    def append(self, event_id: str, kind: str, details: dict) -> dict:
        with self.store.transaction() as db:
            prior = db.execute("SELECT seq,hash FROM evidence ORDER BY seq DESC LIMIT 1").fetchone()
            seq = prior["seq"] + 1 if prior else 1
            checkpoint = db.execute("SELECT head,signature FROM checkpoints ORDER BY seq DESC LIMIT 1").fetchone()
            head = json.loads(checkpoint["head"])
            if (head["sequence"] != seq - 1 or head["hash"] != (prior["hash"] if prior else GENESIS)
                    or not signature_valid(self.public, canonical(head), checkpoint["signature"])):
                raise RuntimeError("Evidence chain does not match its latest retained checkpoint.")
            existing = db.execute("SELECT * FROM evidence WHERE id=?", (event_id,)).fetchone()
            if existing:
                event = self._receipt(existing)
                if event["body"]["kind"] != kind or event["body"]["details"] != details:
                    raise RuntimeError("Evidence identifier already used with different content.")
                return event
            body = {
                "sequence": seq, "id": event_id, "kind": kind,
                "previous": prior["hash"] if prior else GENESIS,
                "at": int(time()), "details": details,
            }
            fingerprint = digest(body)
            signature = self.signer.sign(canonical(body)).hex()
            db.execute(
                "INSERT INTO evidence VALUES (?,?,?,?,?)",
                (seq, event_id, canonical(body).decode(), fingerprint,
                 signature),
            )
            self._checkpoint(db, seq, fingerprint)
            return {"body": body, "hash": fingerprint, "signature": signature}

    def export(self) -> dict:
        return self.read_export(self.store.path)

    @staticmethod
    def read_export(path: Path) -> dict:
        with closing(connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            events = [
                {"body": json.loads(body), "hash": fingerprint, "signature": signature}
                for body, fingerprint, signature in db.execute(
                    "SELECT body,hash,signature FROM evidence ORDER BY seq"
                )
            ]
            head, signature = db.execute(
                "SELECT head,signature FROM checkpoints ORDER BY seq DESC LIMIT 1"
            ).fetchone()
        return {"events": events, "checkpoint": {"head": json.loads(head), "signature": signature}}

    @staticmethod
    def verify(export: dict, public: Ed25519PublicKey, anchored_head: dict | None = None) -> dict:
        previous = GENESIS
        errors = []
        ids = set()
        for index, event in enumerate(export["events"], 1):
            body = event["body"]
            if body["sequence"] != index or body["previous"] != previous:
                errors.append(f"Sequence or parent mismatch at {index}")
            if body["id"] in ids:
                errors.append(f"Duplicate event identifier at {index}")
            ids.add(body["id"])
            if (digest(body) != event["hash"]
                    or not signature_valid(public, canonical(body), event["signature"])):
                errors.append(f"Invalid digest or signature at {index}")
            previous = event["hash"]
        checkpoint = export["checkpoint"]
        expected = {"sequence": len(export["events"]), "hash": previous,
                    "public_key": public.public_bytes_raw().hex()}
        if checkpoint["head"] != expected or not signature_valid(
            public, canonical(checkpoint["head"]), checkpoint["signature"]
        ):
            errors.append("Invalid signed checkpoint")
        if anchored_head is not None:
            count = anchored_head["sequence"]
            if not 0 <= count <= len(export["events"]) or anchored_head != {
                "sequence": count, "hash": export["events"][count - 1]["hash"] if count else GENESIS,
                "public_key": expected["public_key"],
            }:
                errors.append("History differs from the independently held checkpoint")
        return {"valid": not errors, "events": len(export["events"]), "errors": errors}

