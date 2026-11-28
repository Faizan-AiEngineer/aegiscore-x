# Data dictionary

| Record | Key and meaning |
|---|---|
| Principal | Random identifier, role, lifecycle state, credential generation and SHA-256 credential fingerprint |
| Policy | Monotonic version, effective creation time and administrative reason |
| Contract | Agent, parent contract, normalized allow/deny scopes, per-target limits, approvals and expiry |
| Approval | Exact request digest, reviewer and expiry |
| Reservation | Unique (agent, request ID), envelope, proof set, dimension, units, expiry and status |
| Reservation scope | Reservation membership in each charged contract ancestor |
| Effect | Unique (agent, request ID), resource scope, target, units, before/after quantity, version and recovery class |
| Memory | Owner, namespace, source class, content fingerprint, parent and review state |
| Incident and recovery | Affected identity, planner, reviewer, state and optional exact effect snapshot |
| Evidence | Sequence, prior hash, event identifier, redacted typed details, digest and Ed25519 signature |
| Checkpoint | Signed evidence high-water sequence, head hash and public key |
| Outbox | Durable, idempotent observed-event delivery markers |

Units are typed and integral. Financial units represent simulated exposure. Data units represent synthetic record quantities. Compute units represent simulated allocation. Operations units charge approved workflow state. The gross exposure ledger keeps committed costs after simulated compensation.
