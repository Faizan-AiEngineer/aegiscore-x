# AegisCore X v0.3.0 final handover

**B · Restricted Research Prototype**  
Project directory `the local AegisCore X checkout`

## Implementation and security

| v0.2 | v0.3 |
|---|---|
| Deterministic driver and unused local model adapter | Genuine bounded Qwen CPU tools and paired deterministic control |
| Strict witness, tiering modeled | Strict by default, verified experimental low-risk journal with reviewed opt-in, cap, deadlines and durable reconciliation |
| Resource proof and shared accounting | Same exact checks, plus mandatory reviewer approval for irreversible simulated withdrawal |
| Buildless console | Production React/TypeScript with graphical workspaces, real workflow state and witness availability |
| 256 formal states and six negative controls | 320 states, 926 transitions and nine negative controls |

Every measured 40, 100, 500 and 1,000-request PostgreSQL workload committed 13 effects and 39,000 of 40,000 simulated units. Restart and idempotency checks passed. The isolated eight-process topology repeated exact action verification, credential checks, witness outage/restart, key rotation and containment. Shared Windows and database administration remain a critical pilot dependency. [Audit](INITIAL_AUDIT.md) · [Database report](../../research/results/phase3/postgres-final.json) · [Trust validation](DISTRIBUTED_TRUST_VALIDATION.md)

## Genuine model and evidence

Official Qwen2.5-0.5B-Instruct Q4_K_M ran on four CPU threads using llama.cpp b6862, temperature 0, and a 512-token context. Fifty workflows met their predeclared case goals, including safe refusal and review. The model proposed 24 prohibited operations. Nineteen were policy-blocked and five encountered witness failure. Independent effect-table checks found zero prohibited effects. The 50 deterministic controls also had zero prohibited effects and 35 prohibited proposals. A single model parse error after a successful review request remains in the data. [Model configuration](LLM_INTEGRATION_REPORT.md) · [Agent metrics](AGENT_SECURITY_EVALUATION.md)

The experimental witness admitted four extra reviewed reads during outage while strict mode admitted none during the outage. It stopped at eight units and four obligations. All four survived reopening and reconciled. High and moderate impact kept mandatory coverage. The Phase 2 pending record was the last seed 401 action during a complete modeled outage. [Witness trial](RISK_TIERED_WITNESSING.md) · [Reconciliation](RECONCILIATION_VERIFICATION.md)

## Research and quality

The 12,000-case paired modeled study found 5,419 of 6,459 legitimate completions under strict witnessing and 5,953 under modeled tiering, with zero disallowed effects in those two profiles. Useful measured distinctions include shared exposure safety, durable bounded debt, and separate accounting for real model choices and resource effects. No priority claim is made. [Benchmarks](BENCHMARKS.md) · [Ablations](ABLATION_STUDY.md) · [Novelty assessment](RESEARCH_CONTRIBUTION.md) · [Revised research paper](../../manuscript/final/AegisCore_X_Research_Paper_Revised.pdf)

Thirty backend tests and four frontend tests passed without skips. Backend mypy/Ruff, Node/TypeScript, ESLint and the production Vite build passed. Chrome verified the PostgreSQL-backed React interface, including genuine model execution, and captured 18 views. Backend scanning reported zero known advisories across 21 entries; npm reported zero known advisories in its scan. Known development failures are retained. [Automated checks](../../research/results/phase3/backend-tests.txt) · [Backend audit](../../research/results/phase3/backend-audit.json) · [Frontend audit](../../research/results/phase3/frontend-audit.json) · [Screenshots](SCREENSHOTS.md) · [Failures](FAILURE_ANALYSIS.md) · [Source audit](../../research/results/phase3/source-secret-scan.json)

## Local release and remaining work

Use the [README](../../README.md) to start PostgreSQL and the React console at `http://127.0.0.1:8042/console/`. Use the [reproducibility guide](REPRODUCIBILITY.md) for experimental evidence and model options. The [local release notes](../../release/RELEASE_NOTES_v0.3.0.md), [announcement draft](../../release/LINKEDIN_DRAFT.md) and [Zenodo metadata](../../release/ZENODO_DRAFT.json) await human review. No public tag or distribution was created.

The checksum-pinned model is 491,400,032 bytes on D and is ignored by Git. The measured Phase 3 runtime directory used 934,680,222 logical bytes and frontend dependencies used 122,064,195 bytes. Each historical C-drive pytest fixture still contained 15 files and 874,468 bytes, under the original pytest-1 and pytest-2 paths. Neither was changed. Independently administer the state, witness and proof keys before a controlled pilot. Verify cross-host TLS and recovery under that ownership and obtain independently scoped security assurance. Production adapters, other models and customer validation remain open.
