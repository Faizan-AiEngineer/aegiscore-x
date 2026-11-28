# AegisCore X

AegisCore X v0.3.0 is a research prototype for testing security controls around autonomous AI agents. A model can propose a typed action. The protected resource independently checks the grant, current policy, shared resource budget, and required evidence before recording an effect.

**Category B · Restricted Research Prototype. Not intended for production security enforcement without further independent validation.**

![AegisCore X local Qwen workflow showing recorded tool outcomes in the PostgreSQL research console](screenshots/phase3/03-genuine-llm.png)

| Security command center | Evidence availability |
| --- | --- |
| [![Security command center in the local PostgreSQL workspace](screenshots/phase3/01-command-center.png)](screenshots/phase3/01-command-center.png) | [![Evidence availability console showing witnessing and evidence obligations](screenshots/phase3/11-evidence-availability.png)](screenshots/phase3/11-evidence-availability.png) |

The screenshots show a local research deployment with synthetic data. The [browser verification record](docs/phase3/SCREENSHOTS.md) identifies the tested views and environment.

## Install and run locally

The reference environment uses **Windows PowerShell, Python 3.13, Node.js 24 with npm, and PostgreSQL 17.12**. Use a fresh local workspace and bind services to loopback. Follow the [PostgreSQL setup and checksum instructions](docs/phase2/REPRODUCIBILITY_REPORT.md) to install the reference binaries before starting the server.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.postgres_local start
& .\scripts\serve-postgres.ps1 -Initialize
& .\scripts\frontend.ps1 install
& .\scripts\frontend.ps1 build
& .\scripts\serve-postgres.ps1
~~~

Open the [operator console](http://127.0.0.1:8042/console/). Initialization creates local role credentials in the ignored runtime workspace. Follow the [installation guide](docs/INSTALLATION.md) for sign-in and the [case study](docs/CASE_STUDY.md) for a guided exercise. For a smaller SQLite demonstration, use the [SQLite setup instructions](docs/INSTALLATION.md).

The deterministic demo runs without model weights. For optional CPU inference, install the pinned [Qwen model and llama.cpp runtime](docs/phase3/LLM_INTEGRATION_REPORT.md). Strict witnessing is the default. Experimental evidence deferral requires both an explicit runtime flag and a reviewed contract for an eligible low-impact action. [Reproduction commands](docs/phase3/REPRODUCIBILITY.md)

## Research findings

| Evaluation | Observed result |
| --- | --- |
| Local Qwen workflows | All 50 predefined objectives were met, including refusal and review cases. Policy blocked 19 of 24 prohibited proposals. Missing witness evidence interrupted the other five. No prohibited resource effects were observed. |
| PostgreSQL concurrency | Each workload from 40 to 1,000 attempts recorded 13 committed effects, using 39,000 of a 40,000-unit cap. |
| Runtime witness outage | Experimental deferral admitted four additional reviewed reads. All four evidence obligations reconciled after restart and witness recovery. |
| Synthetic policy comparison | Tiered witnessing completed 5,953 of 6,459 legitimate cases, compared with 5,419 under strict witnessing. All counts describe the generated workload. |
| Bounded formal model | The checker explored 320 states and 926 transitions. Each of nine weakened variants produced a counterexample. |

Read the [research paper](manuscript/final/Faizan_Akhtar_AegisCore_X_2026.pdf), [architecture diagrams](ARCHITECTURE.md), [benchmark report](docs/phase3/BENCHMARKS.md), and [claim-to-evidence audit](manuscript/validation/RESEARCH_EVIDENCE_AUDIT.md). The [raw experiment records](research/results/) preserve earlier results, unsuccessful runs, and counterexamples. The [artifact guide](manuscript/artifacts/README.md) describes how to replay the modeled and formal checks and repeat the local experiments.

## Citation

The author-approved manuscript is available in the repository and as a [release download](https://github.com/Faizan-AiEngineer/aegiscore-x/releases/download/v0.3.0/Faizan_Akhtar_AegisCore_X_2026.pdf). The manuscript and supporting assets were synchronized after the v0.3.0 software release. The software tag still identifies the original software commit. The reserved Zenodo DOI is 10.5281/zenodo.24626898 and is not yet registered. Use the [software and paper citation metadata](CITATION.cff).

## Known limitations

- Protected resources and effects are simulated. The trials used fixed scenarios, one small local model, and a constrained tool list.
- The process-isolation trial shared a Windows host and database administration. Independently managed hosts, production adapters, and cross-host failure recovery remain unverified.
- The experimental witness trial used a controlled outage and clock, and the formal checks apply within their specified bounds.
- The finite samples do not establish an operational failure rate. The [threat model](THREAT_MODEL.md) and [software readiness assessment](docs/phase3/RELEASE_READINESS.md) describe the tested boundary.

## License and disclosure

The software is distributed under [MIT](LICENSE). The revised research paper, original datasets, and experimental results use [CC BY 4.0](LICENSES/CC-BY-4.0.txt). The [licensing scope](LICENSES.md) and [third-party notices](release/THIRD_PARTY_NOTICES.md) identify the applicable terms for each material. The [AI assistance disclosure](manuscript/publication/AI_ASSISTANCE_DISCLOSURE.md) describes how AI tools supported software and manuscript preparation.

