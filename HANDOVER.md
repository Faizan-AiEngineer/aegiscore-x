# Handover

The current [v0.3.0 handover](docs/phase3/FINAL_HANDOVER.md) links to local startup, test output, the real model stratum, witness verification, browser captures, and the manuscript. The Phase 2 and v0.1 results below are historical.

The current project's [v0.2.0 handover](docs/phase2/FINAL_HANDOVER.md) links to PostgreSQL, process isolation, experiments, browser artifacts and startup. The v0.1 observations below are retained for historical comparison.

**Project** · `the local AegisCore X checkout`  
**Readiness** · B, Restricted Research Prototype

The loopback FastAPI profile uses SQLite transactions, Ed25519 exact-action proof sets and a separate local evidence database. The native browser console exposes live application state and deterministic, labeled policy experiments.

| Module | Implemented local scope |
|---|---|
| AegisBound | Draft/review lifecycle, default deny, short-lived proof sets, approvals and resource-side verification |
| CausalFirewall | Global and per-ancestor budgets, prerequisites, reservations, concurrent accounting and stable effect IDs |
| CognitiveShield | Agent provenance, review, quarantine, sharing, version integrity and approved restoration |
| SentinelQuorum | Five mandatory proof roles, pinned public keys, trust-domain enumeration and modeled ablation |
| GhostVault | Precommit starts, outbox delivery, Ed25519 signatures, SHA-256 chain and per-event checkpoints |
| AgentQuarantine | Credential rotation boundary, cancellation, descendant contract revocation, incident notification in console |
| ReversiCore | Separate review, snapshot version check, local compensation and new credential issuance |
| TruthTrace | Signed timelines and confirmed, inferred, contradicted or unknown findings |

The research contribution is the integration and comparative evaluation of established techniques under the documented simulation. See [benchmark results](docs/BENCHMARKS.md), [formal results](docs/FORMAL_VERIFICATION.md), [failed experiments](docs/FAILURE_ANALYSIS.md), [browser verification](docs/SCREENSHOTS.md), [scans and readiness](docs/RELEASE_READINESS.md), and [commercial assumptions](docs/COMMERCIAL_FEASIBILITY.md).

Startup and verification commands are in the [README](README.md) and [reproduction guide](docs/REPRODUCIBILITY.md). Next engineering priorities are independently administered signers and evidence storage, real resource adapters with transactional settlement and PostgreSQL-backed multi-process concurrency testing. External publication and deployments require a separate decision.

## Verification summary

- Automated checks passed 18 tests. Python lint and JavaScript syntax checks passed. The test client used a deprecated HTTPX compatibility path.
- Chrome 158.0.8127.88 passed the documented browser workflow with no unhandled page errors and captured 15 screenshots, including the mobile view.
- The runtime dependency audit returned zero known advisories for 17 pinned packages. The local secret-pattern scan returned zero findings. These checks cover the package list and repository text.
- The largest modeled comparison evaluated 300,000 cases per profile. The full profile committed zero of 100,002 disallowed cases and completed 124,828 of 149,994 legitimate cases.
- The bounded model checked 38 states and 95 transitions. Three deliberately weakened variants produced counterexamples.
- In 40 real concurrent attempts, 13 committed 39,000 of 40,000 available units. Sequential end-to-end p95 was 104.12 ms.
- Earlier pytest runs wrote disposable fixtures to the Windows C-drive temporary directory. Current tests default to the project drive. The execution guard blocked cleanup of the earlier folders.

[Current research paper](manuscript/final/AegisCore_X_Research_Paper_Revised.pdf) · [Research results](docs/BENCHMARKS.md) · [Browser proof](docs/SCREENSHOTS.md) · [Release scope](docs/RELEASE_READINESS.md)

