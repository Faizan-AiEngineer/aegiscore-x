
CREATE TABLE IF NOT EXISTS principals (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
    status TEXT NOT NULL, generation BIGINT NOT NULL, credential TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS policies (
    version BIGINT PRIMARY KEY, reason TEXT NOT NULL, created BIGINT NOT NULL
);
INSERT INTO policies VALUES (1, 'Initial policy', 0) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS contracts (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    parent TEXT REFERENCES contracts(id), spec TEXT NOT NULL, status TEXT NOT NULL,
    expires BIGINT NOT NULL, policy BIGINT NOT NULL, created BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
    digest TEXT PRIMARY KEY, approver TEXT NOT NULL REFERENCES principals(id),
    expires BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS reservations (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    request_id TEXT NOT NULL, contract TEXT NOT NULL REFERENCES contracts(id),
    digest TEXT NOT NULL, envelope TEXT NOT NULL, proofs TEXT NOT NULL,
    dimension TEXT NOT NULL, units BIGINT NOT NULL, expires BIGINT NOT NULL,
    status TEXT NOT NULL, UNIQUE(agent, request_id)
);
CREATE TABLE IF NOT EXISTS reservation_scopes (
    reservation TEXT NOT NULL REFERENCES reservations(id),
    contract TEXT NOT NULL REFERENCES contracts(id), PRIMARY KEY (reservation, contract)
);
CREATE TABLE IF NOT EXISTS effects (
    agent TEXT NOT NULL, request_id TEXT NOT NULL, reservation TEXT NOT NULL UNIQUE
      REFERENCES reservations(id), scope TEXT NOT NULL, target TEXT NOT NULL,
    units BIGINT NOT NULL, before_value BIGINT NOT NULL, after_value BIGINT NOT NULL,
    version BIGINT NOT NULL, reversibility TEXT NOT NULL, created BIGINT NOT NULL,
    PRIMARY KEY (agent, request_id)
);
CREATE TABLE IF NOT EXISTS resources (
    scope TEXT NOT NULL, target TEXT NOT NULL, quantity BIGINT NOT NULL,
    version BIGINT NOT NULL, PRIMARY KEY (scope, target)
);
CREATE TABLE IF NOT EXISTS outbox (ordinal BIGSERIAL UNIQUE,
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, details TEXT NOT NULL,
    delivered BIGINT NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS memory (
    id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES principals(id), namespace TEXT NOT NULL,
    source TEXT NOT NULL, content TEXT NOT NULL, digest TEXT NOT NULL, parent TEXT REFERENCES memory(id),
    status TEXT NOT NULL, created BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_shares (
    entry TEXT NOT NULL REFERENCES memory(id), agent TEXT NOT NULL REFERENCES principals(id),
    PRIMARY KEY(entry, agent)
);
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
    reason TEXT NOT NULL, status TEXT NOT NULL, created BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS recoveries (
    id TEXT PRIMARY KEY, incident TEXT NOT NULL REFERENCES incidents(id),
    planner TEXT NOT NULL REFERENCES principals(id), approver TEXT REFERENCES principals(id),
    status TEXT NOT NULL, plan TEXT NOT NULL, created BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS exposure ON reservations(dimension, status, expires);
CREATE INDEX IF NOT EXISTS scope_exposure ON reservation_scopes(contract, reservation);
