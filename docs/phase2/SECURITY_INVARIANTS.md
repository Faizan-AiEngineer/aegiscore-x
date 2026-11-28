# Security invariants

| Property | Enforcement boundary |
|---|---|
| Exact, current authorization | The typed resource request must match the operation ID and v2 envelope. Verify role proofs, audience, ancestry, identity generation, policy, TTL and reservation before effect. |
| Cumulative budget | Every writer uses the same database guard. Prior committed exposure and outstanding unexpired reservations plus the candidate fit every applicable cap. |
| Delegation | A child inherits parent prohibitions and approval requirements and cannot broaden bounds, scope or runtime. Live ancestors are checked again at the resource. |
| Replay and revocation | A reserved grant can transition to committed once. Returning an earlier committed effect is idempotent retrieval and creates no new effect. Revocation and admission share the same write-order boundary. |
| Mandatory evidence | A resource effect requires durable acknowledgement before the effect transaction. Precommit evidence alone supports an uncertain outcome. The outcome outbox commits alongside the effect. |
| Recovery | Quarantine removes credential and contract authority. A separate reviewer approves recovery, and recovery checks resource version and rotates identity generation. |
| Memory | Provenance is typed and memory content is never an input to policy mutation. Restricted source claims remain quarantined. |

The transaction linearization point for accepted reservation, effect and revocation is state commit. The guarded evaluation and final pre-effect check establish which transaction can reach that point. A crash or disconnect before receipt of commit acknowledgement is ambiguous to a caller, which retries with its original request ID and exact payload. Evidence writes can survive a state rollback. A signed start is never an observed outcome.
