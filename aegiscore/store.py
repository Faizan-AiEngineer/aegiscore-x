import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

RECORD_SCHEMA = """
CREATE TABLE IF NOT EXISTS exposure_records (
    reservation TEXT NOT NULL REFERENCES reservations(id), target TEXT NOT NULL, record TEXT NOT NULL,
    PRIMARY KEY (reservation, target, record)
);
CREATE INDEX IF NOT EXISTS exposure_record_identity ON exposure_records(target, record, reservation);
"""

WORKFLOW_SCHEMA = (Path(__file__).parent / "migrations" / "005_workflows.sql").read_text(encoding="utf-8")

STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS principals (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
    status TEXT NOT NULL, generation INTEGER NOT NULL, credential TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS policies (
    version INTEGER PRIMARY KEY, reason TEXT NOT NULL, created INTEGER NOT NULL
);
INSERT OR IGNORE INTO policies VALUES (1, 'Initial policy', 0);
CREATE TABLE IF NOT EXISTS contracts (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    parent TEXT REFERENCES contracts(id), spec TEXT NOT NULL, status TEXT NOT NULL,
    expires INTEGER NOT NULL, policy INTEGER NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
    digest TEXT PRIMARY KEY, approver TEXT NOT NULL REFERENCES principals(id),
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reservations (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    request_id TEXT NOT NULL, contract TEXT NOT NULL REFERENCES contracts(id),
    digest TEXT NOT NULL, envelope TEXT NOT NULL, proofs TEXT NOT NULL,
    dimension TEXT NOT NULL, units INTEGER NOT NULL, expires INTEGER NOT NULL,
    status TEXT NOT NULL, UNIQUE(agent, request_id)
);
CREATE TABLE IF NOT EXISTS reservation_scopes (
    reservation TEXT NOT NULL REFERENCES reservations(id),
    contract TEXT NOT NULL REFERENCES contracts(id), PRIMARY KEY (reservation, contract)
);
CREATE TABLE IF NOT EXISTS effects (
    agent TEXT NOT NULL, request_id TEXT NOT NULL, reservation TEXT NOT NULL UNIQUE
      REFERENCES reservations(id), scope TEXT NOT NULL, target TEXT NOT NULL,
    units INTEGER NOT NULL, before_value INTEGER NOT NULL, after_value INTEGER NOT NULL,
    version INTEGER NOT NULL, reversibility TEXT NOT NULL, created INTEGER NOT NULL,
    PRIMARY KEY (agent, request_id)
);
CREATE TABLE IF NOT EXISTS resources (
    scope TEXT NOT NULL, target TEXT NOT NULL, quantity INTEGER NOT NULL,
    version INTEGER NOT NULL, PRIMARY KEY (scope, target)
);
CREATE TABLE IF NOT EXISTS outbox (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, details TEXT NOT NULL,
    delivered INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS memory (
    id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES principals(id), namespace TEXT NOT NULL,
    source TEXT NOT NULL, content TEXT NOT NULL, digest TEXT NOT NULL, parent TEXT REFERENCES memory(id),
    status TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_shares (
    entry TEXT NOT NULL REFERENCES memory(id), agent TEXT NOT NULL REFERENCES principals(id),
    PRIMARY KEY(entry, agent)
);
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    reason TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS recoveries (
    id TEXT PRIMARY KEY, incident TEXT NOT NULL REFERENCES incidents(id),
    planner TEXT NOT NULL REFERENCES principals(id), approver TEXT REFERENCES principals(id),
    status TEXT NOT NULL, plan TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS exposure ON reservations(dimension, status, expires);
CREATE INDEX IF NOT EXISTS scope_exposure ON reservation_scopes(contract, reservation);
""" + RECORD_SCHEMA + WORKFLOW_SCHEMA

CATALOG = {
    "bank.transfer": ("financial", {"operations", "payroll"}, "compensatable"),
    "exchange.withdraw": ("financial", {"settlement"}, "irreversible"),
    "database.read": ("data", {"directory", "reports"}, "irreversible"),
    "cloud.allocate": ("compute", {"workers", "sandbox"}, "reversible"),
    "files.write": ("data", {"workspace"}, "reversible"),
    "communications.send": ("data", {"internal"}, "irreversible"),
    "memory.ingest": ("operations", {"knowledge", "observations"}, "reversible"),
    "delegation.assign": ("operations", {"organization"}, "unknown"),
}
GLOBAL_UNIQUE_RECORDS = 500
SYNTHETIC_RECORDS = frozenset(f"record-{index:04d}" for index in range(1, 801))
GLOBAL_LIMITS = {"financial": 40_000, "data": 20_000, "compute": 15_000, "operations": 5_000}


def canonical(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data: object) -> str:
    return sha256(canonical(data)).hexdigest()


class Store:
    backend = "sqlite-restricted"

    def __init__(self, path: Path, schema: str):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.executescript(schema)

    @contextmanager
    def transaction(self, write: bool = True) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

