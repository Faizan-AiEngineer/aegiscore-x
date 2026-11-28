# Release readiness

**B · Restricted Research Prototype**

| Gate | Verification |
|---|---|
| 0. Research and planning | Source register, targeted review, explicit gap, threat model and experiment protocol |
| 1. Security kernel | Exact operation binding, live identity, stale policy checks, proof presence, retry and effect tests |
| 2. Cumulative security | Two concurrency tests, organization-wide cap measurement, ancestor accounting and attenuation tests |
| 3. Memory | Restricted source quarantine, independent review, selective sharing, version restoration and integrity checks |
| 4. Trust | Required proof roles, correlated dependency analysis and synthetic ablation |
| 5. Evidence and response | Precommit failure tests, outbox restoration, local evidence-loss test, containment and approved recovery |
| 6. Interface | Browser-verified console screens, accessible form labels, mobile layout and operational exports |
| 7. Evaluation | Three final seeds and required scales, six domains, five baselines, four ablations, real kernel timing and the bounded model |
| 8. Quality | 18 automated tests, Python lint, JavaScript syntax and Chrome workflows passed. Runtime dependency audit found no known advisories across 17 pinned packages. Local source scan checks token and key patterns |
| 9. Handover | Manuscript, corpus, raw runs, browser evidence and deployment scope documented |

The local benchmark and verification evidence supports a research prototype that runs behind a loopback boundary. Independent administrators and signers, durable off-host storage, deployment threat testing, production adapters, availability guarantees and operational compliance remain open. The browser verifies the documented workflows and the tests target selected invariants. No independent penetration test has been performed.

Known limitations include single-host custody, bearer credential exposure to the host user, local UI-only incident notification and lack of distributed state coordination. No external publication, Git push or public service binding occurred. [Limits](LIMITATIONS.md) · [Dependency scan](../research/results/dependency-scan.json) · [Source scan](../research/results/source-secret-scan.json)
