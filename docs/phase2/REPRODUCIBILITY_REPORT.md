# Reproducibility

Use Python 3.13 and the pinned project-local environment. Keep temporary files, pip caches and state under the D-drive checkout.

1. Download PostgreSQL 17.12 portable Windows binaries to `.runtime/phase2`. Verify SHA-256 `520c8c6f19abb3b31fa83ec5e486e2f769eedd7593d94e60a7cda8a5bfb4df91`. Extract to `.runtime/phase2/postgresql` and run `python -m scripts.postgres_local start`. The archive and extracted runtime stay under D. [EDB binaries](https://www.enterprisedb.com/download-postgresql-binaries)
2. Run `python -m pytest -q`, `python -m ruff check aegiscore scripts tests formal_models`, `python -m mypy aegiscore formal_models --follow-imports=silent`, and `node --check frontend/assets/console.js`.
3. Run `python -m scripts.reconcile_baseline --output research/results/phase2/reproduced-baseline.json` and `python -m scripts.run_phase2 --output research/results/phase2/reproduced-modeled.json`. Run `python -m formal_models.phase2` for the state-space and mutant tests.
4. Run `python -m scripts.verify_postgres --output research/results/phase2/reproduced-postgresql.json --restart` and then `python -m scripts.verify_process_trust --output research/results/phase2/reproduced-processes.json`. The restart affects other users of this isolated cluster.
5. Run `python -m scripts.browser_check --phase2 --postgres --output .runtime/phase2/reproduced-browser`. The browser harness requires installed Chrome and launches a fresh loopback session.
6. Run `python -m pip_audit -r requirements.txt --disable-pip --no-deps` and `python -m scripts.scan_source`. Stop the cluster with `python -m scripts.postgres_local stop` when done.

Use new output filenames for reruns. The seed/fault generator is `aegiscore/phase2_research.py`. The current checkout preserves its v0.1 benchmark corpus, outputs, and formal model. The infrastructure uses one Windows host. [Fixed protocol](EXPERIMENTAL_PROTOCOL.md)
