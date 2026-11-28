# Release readiness

**B · Restricted Research Prototype**

| Gate | Evidence status |
|---|---|
| PostgreSQL exact authorization and cumulative caps | Verified. Four load sizes, rollback and restart with idempotent replay |
| Delegation and revocation | Verified under the bounded local interface and tested concurrent ordering |
| Memory and reviewed recovery | Verified on synthetic operations and protected API rules |
| High-impact witnessing | Verified fail-closed. Irreversible simulated withdrawal also needs exact reviewer approval |
| Experimental evidence | Verified four receipts / eight units, timely restriction and reconciliation. Separate strict default and opt-in profile |
| Real model | Fifty genuine PostgreSQL-backed Qwen workflows, with one recorded model parsing error after a required reviewer request |
| Deterministic reproduction | Preserved baselines, fixed seeds, independent modeled and executed denominators |
| Formal verification | 320 reference states and 926 transitions, nine weakened traces, bounded assumptions disclosed |
| Frontend | Production React build, type checking, lint, component tests and Chrome workflows passed |
| Cross-host trust and assurance | Separate local processes verified. Independent administrators, mTLS across nodes, production adapters and external assurance still pending |
| Research and release | Measured results, manuscript and local PDF prepared. Human review of public content, licensing and attribution required |

The initial audit's critical pilot boundary remains shared host and state administration. The scoped local profile has no known unresolved critical defect from the completed tests. Candidate verification does not establish security on independently administered or production systems. No public tag, push, publication or upload was created. [Audit](INITIAL_AUDIT.md) · [Final handover](FINAL_HANDOVER.md)
