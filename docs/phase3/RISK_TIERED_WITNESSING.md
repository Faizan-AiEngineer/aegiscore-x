# Experimental risk-tiered witnessing

Strict synchronous witnessing is the default. Use `--experimental-evidence` only with the local in-process PostgreSQL profile. Isolated role services retain strict witnessing. A reviewer approves the explicit `defer_low_evidence` opt-in in the intent contract. All ancestors must opt in. Agents cannot submit a tier or modify approval state.

| Tier | Trusted policy rule | Evidence policy |
|---|---|---|
| 1 | Named synthetic directory reads of at most four units | Strict when the witness is available. Signed local deferral on a transient issuance outage if the reviewed contract allows it |
| 2 | Limited compute, internal communications, files and memory | Mandatory witness |
| 3 | Payments, withdrawals, sensitive reports and other protected scopes | Mandatory witness. Irreversible simulated withdrawals also require exact reviewer approval |

The journal bounds outstanding obligations to four records, eight units and 30 seconds. A signed stage carries the reservation, exact digest, opened time, deadline and stage list. The state transaction persists the resource effect and its obligation together. Signed proposed, authorized, start and outcome events are replayed to the actual witness using the original event IDs. An already-strict grant cannot downgrade at execution after witness loss. A conflict or overdue committed obligation restricts further deferral. It does not release booked exposure.

The controlled PostgreSQL comparison ran ten common submissions plus one experimental overdue probe. Strict committed one effect. Experimental completed five effects, reaching four deferred receipts and eight units. It blocked the fifth deferrable read, the pre-outage strict grant at execution, moderate compute and high-impact payment during outage, and an irreversible request without review. All four committed obligations were retained on reopening, reconciled, and cleared with zero unresolved receipts. Repeated delivery produced no second effect. [Runtime measurements](../../research/results/phase3/runtime-witness-v1.json)
