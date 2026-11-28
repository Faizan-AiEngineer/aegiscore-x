# AegisCore X v0.3.0 research artifact

The ZIP has a selective copy of the experiment inputs, raw results and the author-approved manuscript with its editable sources. Its archive root is the working directory for the commands below. All research results, including development failures and formal counterexamples, are preserved byte-for-byte. The manifest lists the included files, their checksums, and their license terms. The checksum list distributed with the GitHub release includes the ZIP hash. Inside the ZIP, MANIFEST.csv and SHA256SUMS authenticate each payload member. Check these against the local package received for review. The repository preserves the historical phase handovers. The software tag identifies the original release, and the manuscript was synchronized after that release. The archive includes the experiment records and reproduction guides.

## Reference environment and hardware

- Use a Windows host for the closest database, process and model reproduction. The component versions are Python 3.13, PostgreSQL 17.12, Node 24 for the optional console, and a CPU build of llama.cpp with four inference threads. The measurement host CPU model and physical memory configuration were absent from the checked archive.
- Reserve local space for Python, PostgreSQL and the 0.5B GGUF runtime. No observed minimum real-memory or disk specification was established. The measurements do not require a paid inference API or GPU.
- Repository requirements pin runtime and developer packages. The optional React console uses frontend/react/package-lock.json. The bundle has the source, with dependency trees, portable executables, weights and local state excluded.
- PostgreSQL portable 17.12 reference archive SHA-256 is 520c8c6f19abb3b31fa83ec5e486e2f769eedd7593d94e60a7cda8a5bfb4df91. Follow the existing bootstrap report and run a private localhost test cluster. [Bootstrap and reference download](../../docs/phase2/REPRODUCIBILITY_REPORT.md)
- Qwen revision 9217f5db79a29953eb74d5343926648285ec7e67, Q4_K_M GGUF SHA-256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db. llama.cpp b6862 CPU build 3479efd11 archive SHA-256 af2edad103db3048a7a2cf01dc0faa631a626aaa8a138e7daf5b5ecfbfd47e6a. Store upstream downloads under the test workspace and verify them before use. [Model integration report](../../docs/phase3/LLM_INTEGRATION_REPORT.md)

## Setup and deterministic checks

Create a fresh local workspace on the project drive. When reproducing from the ZIP, extract it into that workspace and run the following from the archive root. Use unique output names for replays. The base reanalysis uses the original result filenames as inputs. The optional publication tools use ReportLab 4.4.9 for figures, pypdf 6.21.4 for PDF structure checks, Tectonic 0.17.0 for typesetting and pdftoppm for page renders.

~~~powershell
py -3.13 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force .runtime/review | Out-Null
$env:TMP = (Resolve-Path .runtime/review).Path
$env:TEMP = $env:TMP
$env:PIP_CACHE_DIR = Join-Path $env:TMP "pip"
$env:HYPOTHESIS_STORAGE_DIRECTORY = Join-Path $env:TMP "hypothesis"
& $py -m pip install -r requirements-dev.txt
& $py manuscript/validation/recalculate.py
& $py -m scripts.run_phase3_models --output .runtime/review/modeled-replay.json
& $py -m formal_models.phase3 | Set-Content .runtime/review/formal-replay.json
& $py -m pytest -q --basetemp=.runtime/review/pytest
~~~

Expected fixed signatures are 12,000 cases per modeled profile, 5,953 tiered vs 5,419 strict legitimate completions and formal reference counts of 320 states and 926 transitions. The original Phase 1 dataset SHA-256 is 7ebc5989801dab2694254dd19284addec1cda779803e1bc8887b707f735eea7d. The archive's formal JSON includes exact counterexample traces. Compare parsed replay output with the archived structured file and compare reanalysis sidecars with the packaged copies.

## Local runtime strata

Initialize the PostgreSQL test cluster according to the linked bootstrap report. Database restart tests apply to that isolated cluster. Run these sequentially. Add the pinned model and runtime to the paths in the integration report for the last command.

~~~powershell
& $py -m scripts.postgres_local start
& $py -m scripts.verify_postgres --output .runtime/review/postgres.json --restart
& $py -m scripts.verify_process_trust --output .runtime/review/processes.json
& $py -m scripts.verify_witness_tiers --output .runtime/review/witness.json
& $py -m scripts.verify_llm --output .runtime/review/deterministic.json
& $py -m scripts.verify_llm --model --output .runtime/review/llm.json
& $py -m scripts.postgres_local stop
~~~

Compare policy outcomes, resource relations and bounds. Local timing and process-start outcomes can vary. The verified effect rows archived in the agent JSON, rather than inference text, are the reference for the paper's effect counts. The Phase 2, Phase 3 and historical archive protocols describe their own datasets and expected outcomes. Archived selected engineering records sit alongside the experiment records. UI screenshots and screenshots' raster assets are outside this research ZIP.

## Rebuild paper and verify ZIP

Run build_tables.py and build_figures.py under manuscript/validation to regenerate the table data and vector figures. Figure PNGs for Markdown are obtained with pdftoppm at 120 dpi. Run Tectonic on manuscript/final/Faizan_Akhtar_AegisCore_X_2026.tex using manuscript/final as the source directory. This typesets a review copy from the bundled vector figures. The author-approved PDF included in the ZIP preserves the supplied file verbatim. The bibliography is embedded in the generated LaTeX source and also available as BibTeX.

From the checkout, use the artifact builder with an output directory on your project drive, then run it with the same output directory and --verify. The checker validates member checksums and verifies that there are no unlisted members. For a full re-audit of the original local experiment history, consult the claim matrix and research evidence audit in the package.

The archive contains MIT software and documentation, CC BY 4.0 original research, and material with upstream notices. The manifest lists the applicable terms for each payload member. [Licensing scope and attribution](../../LICENSES.md)
