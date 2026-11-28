# Security boundaries

| Invariant | Enforcement and evidence |
|---|---|
| Authorization | Resource-side exact claim binding, pinned five-role Ed25519 proofs, live role and contract check |
| Delegation | Parent scope attenuation, same objective, expiry, target limits and every ancestor rechecked |
| Budget | Organization/cumulative ancestor accounting at grant and effect under SQLite write serialization |
| Revocation | Identity generation and current policy at resource check. A commit that acquired the write boundary first can finish |
| Memory | Typed provenance, approval, content fingerprint and read restrictions. Policy tables have separate write routes |
| Evidence | Authorization and start persist ahead of effect. A state outbox ties observed outcome to a committed transaction |
| Recovery | Separate reviewer approval and administrator execution, new credential generation, old contracts revoked |
| Independence | Authenticated operator roles, no agent role on policy writes and no generic agent-to-host execution adapter |

Local high-water checkpoints help detect accidental truncation. Independently retain the public key and checkpoint exports to detect loss of the local checkpoint table or replacement of a state/evidence pair. See the [threat model](../THREAT_MODEL.md).
