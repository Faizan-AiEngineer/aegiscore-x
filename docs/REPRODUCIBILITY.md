# Reproducibility

Use the environment prepared by [installation](INSTALLATION.md). Execute these commands from the project root. Use fresh output names for reruns.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check aegiscore tests formal_models scripts
node --check frontend/assets/console.js
.\.venv\Scripts\python.exe -m formal_models.check
.\.venv\Scripts\python.exe -m scripts.run_research --output research/results/reproduced.json
.\.venv\Scripts\python.exe -m scripts.measure_resilience --output research/results/resilience-reproduced.json
.\.venv\Scripts\python.exe -m scripts.export_workload --output research/datasets/reproduced.jsonl.gz
.\.venv\Scripts\python.exe -m scripts.browser_check --output .runtime/browser/reproduced
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt --disable-pip --no-deps
.\.venv\Scripts\python.exe -m scripts.scan_source
```

Development uses seeds 11 and 17. Final runs use 101, 211 and 307. The corpus SHA-256 is `7ebc5989801dab2694254dd19284addec1cda779803e1bc8887b707f735eea7d`. Performance varies with the machine and concurrent load. Tests and browser runs generate isolated data locally. The audit queries a known-vulnerability database with the runtime package list. Browser checks use installed Chrome and an ephemeral loopback server. See the [protocol](research/EXPERIMENT_PROTOCOL.md).
