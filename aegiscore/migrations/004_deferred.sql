CREATE TABLE IF NOT EXISTS deferred_evidence (
    token TEXT PRIMARY KEY REFERENCES reservations(id),
    units INTEGER NOT NULL CHECK (units > 0 AND units <= 4),
    deadline BIGINT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('reserved','pending','escalated','reconciled','abandoned')),
    body TEXT NOT NULL,
    signature TEXT NOT NULL,
    attempts INTEGER NOT NULL CHECK (attempts >= 0),
    next_retry BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS deferred_evidence_state ON deferred_evidence(state, deadline);
