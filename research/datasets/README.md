# Synthetic evaluation workload

`evaluation.jsonl.gz` contains 300,000 deterministic scenario records over three final seeds. Each record provides the scenario domain, ordinal, ground-truth label, decision predicates and typed quantity. The first 1,000 and 10,000 records per seed reproduce the shorter workloads. Labels and conditions follow the [experiment protocol](../../docs/research/EXPERIMENT_PROTOCOL.md). The dataset contains no user or production data.

Run `python -m scripts.export_workload --output research/datasets/reproduced.jsonl.gz` from the repository root to regenerate the corpus.
