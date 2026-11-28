# Security

The local trust boundary includes the host user, SQLite files and kernel process. Treat the operator-access file and runtime directory as credential material. Use a separate test workspace while debugging, avoid sharing browser session material, and keep the app bound to loopback. Bootstrap credentials are generated independently, stored as hashes in state and written once to the local access file. The bootstrap file is readable by the Windows user and must be placed under appropriate ACLs. The repository ignores local state.

A resource commit rechecks live identity, policy, ancestry, expiry, exact signed proofs, budget and required approval. The evidence protocol records a start before effects and writes an outcome to a durable outbox in the effect transaction. Local signatures are tamper-evident relative to trusted keys and retained checkpoints.

Report reproducible security findings privately to the repository owner with a sanitized event identifier, affected revision, expected invariant and observed behavior. Keep private credentials, data or executable payloads out of reports. See [security boundaries](docs/SECURITY_BOUNDARIES.md) and [limitations](docs/LIMITATIONS.md).

## Phase 2 enforcement

The preferred PostgreSQL profile serializes writes at a shared guard and uses exact action proofs and post-witness expiry checks. The independently started resource verifies the proof, bearer identity and current state before a write. Separate role files and credentials remain within one administrative host in the tested configuration. The database writer boundary and Windows administrator remain trusted. [Audit](docs/phase2/INITIAL_SECURITY_AUDIT.md) · [Invariants](docs/phase2/SECURITY_INVARIANTS.md)

## Phase 3 controls

Irreversible simulated withdrawals require exact reviewer approval for the current operation. Experimental deferral requires a separate runtime flag and reviewed intent opt-in. It reserves no more than four pending receipts and eight units, and suspends new deferral upon deadline or conflict. No model controls these rules. Client credential data is excluded from inference context and durable workflow telemetry. [Phase 3 audit](docs/phase3/INITIAL_AUDIT.md) · [Readiness](docs/phase3/RELEASE_READINESS.md)
