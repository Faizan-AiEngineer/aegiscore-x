"""PostgreSQL storage for the existing security-state repository contract."""
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from sqlite3 import OperationalError

import psycopg
from psycopg.rows import RowMaker
from psycopg_pool import ConnectionPool, PoolTimeout

from .store import RECORD_SCHEMA, WORKFLOW_SCHEMA

# Migration 1 retains the v0.1 record shape. An outbox sequence preserves insertion order.
INITIAL = (Path(__file__).parent / "migrations" / "001_initial.sql").read_text(encoding="utf-8")
CONSTRAINTS = (
    ("principals", "principal_lifecycle", """
        generation > 0 AND role IN ('admin','reviewer','auditor','agent')
        AND ((status='active' AND credential IS NOT NULL)
             OR (status='quarantined' AND credential IS NULL))
    """),
    ("contracts", "contract_lifecycle", "status IN ('draft','active','revoked') AND expires > created"),
    ("reservations", "reservation_lifecycle", """
        units > 0 AND expires > 0 AND
        status IN ('reserved','committed','cancelled','expired') AND
        dimension IN ('financial','data','compute','operations')
    """),
    ("resources", "resource_quantities", "quantity >= 0 AND version > 0"),
    ("effects", "effect_quantities",
     "units > 0 AND before_value >= 0 AND after_value = before_value + units AND version > 0"),
    ("outbox", "outbox_delivery_state", "delivered IN (0,1)"),
)
MIGRATIONS = {
    1: INITIAL,
    2: "\n".join(
        f"ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({rule});"
        for table, name, rule in CONSTRAINTS
    ),
    3: RECORD_SCHEMA,
    4: (Path(__file__).parent / "migrations" / "004_deferred.sql").read_text(encoding="utf-8"),
    5: WORKFLOW_SCHEMA,
}


class Record(Mapping):
    def __init__(self, names, values):
        self.ordered = tuple(values)
        self.named = dict(zip(names, values, strict=True))

    def __getitem__(self, key):
        return self.ordered[key] if isinstance(key, int) else self.named[key]

    def __iter__(self):
        return iter(self.named)

    def __len__(self):
        return len(self.named)


def row_factory(cursor) -> RowMaker[Record]:
    names = tuple(column.name for column in cursor.description or ())
    return lambda values: Record(names, values)


class Session:
    is_postgres = True

    def __init__(self, connection):
        self.connection = connection

    def execute(self, statement, parameters=()):
        return self.connection.execute(statement.replace("?", "%s").replace("ORDER BY rowid", "ORDER BY ordinal"),
                                       parameters)

    def executemany(self, statement, parameters):
        with self.connection.cursor() as cursor:
            cursor.executemany(statement.replace("?", "%s"), parameters)


class PostgresStore:
    backend = "postgresql"

    def __init__(self, dsn: str, *, migrate: bool = True):
        self.pool = ConnectionPool(
            dsn, kwargs={"row_factory": row_factory, "connect_timeout": 5},
            min_size=0, max_size=12, timeout=12, open=True,
        )
        try:
            if migrate:
                self.migrate()
            else:
                with self.transaction(write=False) as db:
                    found = db.execute("SELECT coalesce(max(version), 0) FROM schema_migrations").fetchone()[0]
                    if found != max(MIGRATIONS):
                        raise RuntimeError("Database migrations do not match the supported version.")
        except BaseException:
            self.close()
            raise

    def migrate(self):
        try:
            with self.pool.connection() as db, db.transaction():
                db.execute("SELECT pg_advisory_xact_lock(2271408685)")
                db.execute("""
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        version INTEGER PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                """)
                db.execute("""
                    CREATE TABLE IF NOT EXISTS transaction_guard (id INTEGER PRIMARY KEY CHECK (id=1))
                """)
                db.execute("INSERT INTO transaction_guard VALUES (1) ON CONFLICT DO NOTHING")
                db.execute("SELECT id FROM transaction_guard WHERE id=1 FOR UPDATE")
                current = db.execute("SELECT coalesce(max(version), 0) FROM schema_migrations").fetchone()[0]
                if current > max(MIGRATIONS):
                    raise RuntimeError("Database was migrated by a newer AegisCore version.")
                for version, migration in MIGRATIONS.items():
                    if version > current:
                        db.execute(migration)
                        db.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
        except (psycopg.Error, PoolTimeout) as error:
            raise OperationalError(f"PostgreSQL migration failed ({type(error).__name__}).") from error

    @contextmanager
    def transaction(self, write: bool = True) -> Iterator[Session]:
        try:
            with self.pool.connection() as db, db.transaction():
                if write:
                    # At READ COMMITTED, statements after acquiring the guard see the previous writer's commit.
                    db.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
                    db.execute("SET LOCAL lock_timeout = '20s'")
                    db.execute("SET LOCAL synchronous_commit = on")
                    guard = db.execute("SELECT id FROM transaction_guard WHERE id=1 FOR UPDATE").fetchone()
                    if guard is None:
                        raise OperationalError("PostgreSQL transaction guard is missing.")
                else:
                    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                yield Session(db)
        except (psycopg.Error, PoolTimeout) as error:
            raise OperationalError(f"PostgreSQL operation failed ({type(error).__name__}).") from error

    def close(self):
        self.pool.close()

