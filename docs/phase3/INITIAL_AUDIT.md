# Phase 3 initial audit

Scope covers the versioned kernel, protected routes, PostgreSQL adapters and migrations, isolated proof roles, evidence chain, deterministic driver, formal model, comparison corpus, browser code and manuscript. Phase 2 artifacts remain in place. [Phase 2 handover](../phase2/FINAL_HANDOVER.md)

| Finding | Severity | Evidence and disposition |
|---|---|---|
| ACX3-01 Shared host and state ownership | Critical pilot boundary | The verified Windows profile runs all processes under one host owner. Broad gateway/containment database writes remain trusted. Require separately administered nodes and measured TLS service identity before Category A. |
| ACX3-02 Irreversible operation review | High | Kernel evaluation originally consulted only contract-local approval flags. Require an explicit scoped reviewer decision for irreversible simulated withdrawal, even when contract creation omitted the flag. |
| ACX3-03 Witness failure and unknown outcomes | High | The runtime supports strict precommit witnessing and separate outcome outbox. Witness interruption blocks all tiers. Add an explicit local experimental rule for approved low impact with durable signed stages, a cap and deadline. Keep conflicts and high-impact witness failure closed. |
| ACX3-04 Unbounded model interaction boundary | High | The prior adapter requests a one-shot plan with no real model result. Introduce a loopback-only, grammar-constrained closed-loop driver with strict call and token budgets. The model receives typed choices and result summaries. |
| ACX3-05 Availability observability | Medium | The console treats witness verification failure as unavailable and has no deferred obligation status. Add status and reconciliation controls with state-derived counts. |
| ACX3-06 Evidence utility interpretation | Medium | The modeled C/D pending tail is an unobserved horizon event. Reproduce the exact seed and pending cause. Keep real and modeled denominators separate. |
| ACX3-07 Frontend migration | Medium | Prior console is buildless and current. Preserve its route and data behavior while verifying the React build. |

No reproducible critical implementation defect was identified within the declared trusted-host boundary in initial inspection. Shared state and host administration remain explicit pilot blockers. Baseline reproduction uses a fresh database, the retained corpus, local workers and existing tests. [NIST zero trust](https://csrc.nist.gov/pubs/sp/800/207/final) · [OWASP agentic risk guidance](https://genai.owasp.org/top-10-for-agentic-applications-2026/)
