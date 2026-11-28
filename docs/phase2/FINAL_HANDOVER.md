# AegisCore X v0.2.0 handover

**B · Restricted Research Prototype**  
Project directory `the local AegisCore X checkout`

| Scope | v0.1 | v0.2 |
|---|---|---|
| State | SQLite restricted prototype | PostgreSQL 17.12 locally verified with transactional migrations. SQLite remains available for demonstration |
| Trust | Proof and witness keys in central state | Eight local processes, scoped service credentials, separate proof keys and witness storage. No private proof keys in distributed state |
| Runtime enforcement | Exact digest and live state | Versioned audience, ancestry, reservation, key IDs, live revocation and post-witness expiry checks |
| Cumulative exposure | Gross simulated units | Gross units plus direct unique dataset/record accounting |
| Evidence | Mandatory single witness | Validated signed receipts, retained-history conflict detection and modeled B/C/D comparators |
| Research | Three seeds and original bounded model | Original corpus reconciled, five new paired seeds, six ablations and separate real-kernel measurements |
| Interface | Buildless console | Current console plus benchmark/formal views, PostgreSQL browser checks and 15 new screenshots |

## Security and verification

ACX-01 charted a critical shared-key boundary. Separate role keys and a verifier-only resource now exercise process and credential separation. Common Windows administration, the database, and broad gateway/containment DML remain critical deployment dependencies. Late evidence could previously cross TTL; execution now rechecks after witnessing and before commit. Evidence reuse validates the retained receipt. A verified witness outage returned 503, the exact request committed once after restart, a retired proof key failed, and containment rejected stale authorization. [Audit](INITIAL_SECURITY_AUDIT.md) · [Process run](../../research/results/phase2/process-trust-v3.json)

The PostgreSQL load test preserved a 40,000-unit cap at every size. Each run committed 13 effects and 39,000 units. At 1,000 requests, authorization p95 was 372.88 ms and successful end-to-end p95 was 931.66 ms. The restart run verified rollback, reservation persistence and idempotency. [Database verification](POSTGRESQL_VERIFICATION.md)

The deterministic tool runner committed a synthetic two-record read and an internal report request through the isolated application. The local LLM adapter is available for integration; no LLM run was verified. [Agent report](AGENT_INTEGRATION_REPORT.md)

## Research and artifacts

The strict modeled profile completed 8,946 of 10,744 legitimate cases, prevented all 8,251 disallowed effects, and separately tracked 1,005 ambiguous cases. Tiered evidence increased completion to 9,896, with 884 deferred acknowledgements, 883 reconciled and one pending. A no-witness ablation equaled the intrinsic authorization result and violated evidence requirements in 457 high-impact cases. The expanded bounded model checked 256 states and 648 transitions with six successful negative controls. [Comparisons](ABLATION_STUDY.md) · [Evidence availability](EVIDENCE_AVAILABILITY_ANALYSIS.md) · [Formal report](FORMAL_VERIFICATION_REPORT.md) · [Current research paper](../../manuscript/final/AegisCore_X_Research_Paper_Revised.pdf)

## Quality and environment

Twenty-five automated tests passed without skips. The Python static checks, type checking, JavaScript syntax and Chrome workflow passed. The audit reported zero known advisories for 21 pinned runtime entries and the source scan found no secret patterns. Browser captures use PostgreSQL at 1920×1080 and 390×844. The React/TypeScript migration and production frontend build were deferred until the independent deployment boundary can be verified. [Browser report](SCREENSHOTS.md) · [Failures and retries](FAILURE_ANALYSIS.md) · [Dependency audit](../../research/results/phase2/dependency-audit.json)

The Phase 2 D-drive runtime measured approximately 1.60 GB (logical bytes), including the 386 MB verified archive and approximately 1.01 GB extracted PostgreSQL distribution. The project Python environment measured approximately 290 MB. The earlier C-drive fixtures remain:

| Historical fixture location | Files | Logical bytes |
|---|---:|---:|
| `%LOCALAPPDATA%\Temp\pytest-of-current-user\pytest-1` | 15 | 874,468 |
| `%LOCALAPPDATA%\Temp\pytest-of-current-user\pytest-2` | 15 | 874,468 |

Start with the [README](../../README.md). Reproduce the [verification suite](REPRODUCIBILITY_REPORT.md) locally. Before a pilot, assign independent hosts and key owners, review DML separation and TLS, then rerun the same fault, recovery and agent workflows with a real local model and production-like resource adapters.

The follow-up verified expiry, three concurrent quarantine/order races and an immediate PostgreSQL restart with retained committed state. [Boundary evidence](../../research/results/phase2/postgresql-boundaries.json) · [Source secret scan](../../research/results/phase2/source-secret-scan.json)
