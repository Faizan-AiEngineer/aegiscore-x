# Experiment protocol

Frozen before kernel implementation. Development seeds are 11 and 17. Final seeds are 101, 211 and 307. Scales are 100, 1,000 and 10,000 operations per seed and configuration. Six domains rotate through banking, exchange, enterprise data, cloud, multi-agent organization and persistent memory. Each domain cycles through benign, denied and ambiguous scenario classes. A seeded generator varies quantities and metadata within each class.

Ground truth is assigned by an explicit scenario table before policy execution. Ambiguous cases remain separately counted and are excluded from binary error denominators. Reuse the same generated workload for each of the five baselines, full policy and component ablations. All comparators enforce the hard constraints they claim. Guardrails are modeled as structured local checks. These workloads compare declared policy semantics, with real implementation invariants tested separately. Treat differences as conditional on scenario construction.

Report operation counts, committed effects, unauthorized commits, prevented effects, legitimate completion, false blocks, ambiguous dispositions, seed variation and paired differences. Report Wilson 95% intervals descriptively and note dependence among operations. Measure per-operation decision latency and throughput using a monotonic clock. Report process CPU, traced Python allocation and persistent storage in separate kernel measurements, when available.

Acceptance for the prototype is zero protected commits without authorization, zero over-cap commits in concurrency tests, strict attenuation, no credential reuse after recovery and no confirmed outcome based on precommit evidence alone. A full modeled configuration that rejects all benign operations fails acceptance. Retain raw results, runs that fail acceptance, and corrections under separate filenames. Exclude real infrastructure, exploit reproduction, live attack payloads and private data.

## Scale amendment

The initial protocol omitted the brief's 100,000-event scale. The corrected final run uses 1,000, 10,000 and 100,000 events per final seed and configuration. Seed values, ground-truth fixtures, policy predicates and acceptance criteria remain as originally recorded. The two earlier runs are preserved. The 100-operation scale remains available for development and the console.
