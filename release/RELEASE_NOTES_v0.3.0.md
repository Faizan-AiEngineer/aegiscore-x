# AegisCore X v0.3.0

**Restricted Research Prototype. Not intended for production security enforcement without further independent validation.**

This release provides a local research environment for exact-action authorization, shared resource budgets, delegated scope and revocation, and evidence checks at protected resource commits. The React console supports deterministic workflows and optional CPU inference with the pinned Qwen model. Strict witnessing remains the default. Experimental deferral applies only to eligible, reviewed low-impact actions.

## Verified results

- The archived Qwen run met 50 predefined objectives, including refusal and review. Policy blocked 19 of 24 prohibited proposals, and missing witness evidence interrupted five. No prohibited resource effects were observed. A model-adapter error followed one review request. Its cause is unknown.
- Four PostgreSQL workloads each committed 39,000 of 40,000 budget units. In a separate controlled outage, four reviewed reads used experimental deferral and all four evidence obligations reconciled.
- The research materials include genuine model results, separate synthetic comparisons, preserved unsuccessful runs, and nine counterexamples from a bounded formal model.
- Release verification passed 30 backend tests, four frontend tests, frontend type checks and lint, and the production build. The build reports warnings about chunk size and a bundled module directive.

Read the [paper](../manuscript/final/Faizan_Akhtar_AegisCore_X_2026.pdf), the [reproduction guide](../manuscript/artifacts/README.md), and the [known limits](../docs/phase3/RELEASE_READINESS.md). The deployment uses simulated resources and one administrative host. The release assets provide the author-approved research paper, a scoped reproducibility archive, and SHA-256 checksums.

Software is MIT. The revised paper and original research data and results are CC BY 4.0. Cite Faizan Akhtar and AegisCore X v0.3.0 when using the original research material. Third-party fonts and dependencies retain their terms. [Licensing scope](../LICENSES.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [AI assistance disclosure](../manuscript/publication/AI_ASSISTANCE_DISCLOSURE.md)

## Manuscript update after the software release

The current manuscript is [Faizan_Akhtar_AegisCore_X_2026.pdf](../manuscript/final/Faizan_Akhtar_AegisCore_X_2026.pdf). The authorship disclosure and reported experimental results remain intact. The reproducibility ZIP and SHA-256 list were synchronized with the approved PDF. The original v0.3.0 software tag stays on its release commit. Earlier manuscripts remain in repository history. The reserved Zenodo DOI 10.5281/zenodo.24626898 is not yet registered. [Citation metadata](../CITATION.cff)
