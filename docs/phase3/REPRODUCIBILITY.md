# Phase 3 reproducibility

Use Windows, Python 3.13, Node 24, installed Chrome, PostgreSQL 17.12 and the pinned dependency files. Install Python packages into the D-drive virtual environment. Keep npm cache, TMP, TEMP and model weights under the checkout. The React client has a committed package lock plus a separate ignored build output.

## Start and build

From the D-drive repository, use the [PostgreSQL bootstrap instructions](../phase2/REPRODUCIBILITY_REPORT.md), then start the owned loopback cluster and initialize a fresh app workspace:

```powershell
.\.venv\Scripts\python.exe -m scripts.postgres_local start
& .\scripts\serve-postgres.ps1 -Initialize
& .\scripts\frontend.ps1 install
& .\scripts\frontend.ps1 build
& .\scripts\serve-postgres.ps1
```

Open [the React console](http://127.0.0.1:8042/console/). The original console remains at the root path. Operator credentials are in the app's ignored workspace. The strict policy is the default. To test experimental evidence, start the PostgreSQL app with `--experimental-evidence` and approve a low-impact contract with `defer_low_evidence` enabled.

## Run verification

| Stratum | Command from repository root, using local Python |
|---|---|
| Regression | `python -m pytest -q` |
| PostgreSQL concurrency | `python -m scripts.verify_postgres --output research/results/phase3/repro-postgres.json --restart` |
| Distributed services | `python -m scripts.verify_process_trust --output research/results/phase3/repro-processes.json` |
| Fixed synthetic comparisons | `python -m scripts.run_phase3_models --output research/results/phase3/repro-modeled.json` |
| Runtime evidence | `python -m scripts.verify_witness_tiers --output research/results/phase3/repro-witness.json` |
| Deterministic agent | `python -m scripts.verify_llm --output research/results/phase3/repro-agent-deterministic.json` |
| Genuine LLM, when supported | `python -m scripts.verify_llm --model --output research/results/phase3/repro-agent-llm.json` |
| Formal | `python -m formal_models.phase3` |
| Frontend | `npm --prefix frontend/react run check`, `npm --prefix frontend/react run lint`, `npm --prefix frontend/react test`, `npm --prefix frontend/react run build` |
| Chrome | `python -m scripts.browser_phase3 --output .runtime/phase3/repro-browser`. Add `--model` for local inference |
| Audit | `python -m pip_audit -r requirements.txt --disable-pip --no-deps`, `npm --prefix frontend/react audit`, `python -m scripts.scan_source` |

Do not run database restart tests while the browser or agent suite is active. Use fresh output names. The reference LLM runtime is portable llama.cpp b6862 CPU with official Qwen2.5-0.5B-Instruct Q4_K_M. Store the extracted CPU runtime under `.runtime/phase3/llama` and the model alongside it as `qwen2.5-0.5b-instruct-q4_k_m.gguf`. Pin the SHA-256 hashes in the [integration report](LLM_INTEGRATION_REPORT.md). No weights, database snapshots, access files or runtime logs are release inputs.
