# Scientific consistency review

The revision preserves the study's four questions, methods, tested security rules, threat assumptions, and limits on inference. The language edit treats the local model run, runtime witness trial, PostgreSQL workloads, synthetic comparison, and bounded formal check as separate sources of evidence. No live model, database, or witness experiments were rerun for this revision. Modeled and formal replays were run locally and their parsed outputs exactly matched the archived results.

## Numerical and methodological checks

| Evidence | Verification |
|---|---|
| Model and deterministic workflows | Recomputed the summaries and matched request identifiers from traces to archived effect rows for all 100 workflows. Each driver met 50 objectives, including refusal and review. The model's 24 prohibited proposals split into 19 policy blocks and five witness interruptions. Its trace shows no prohibited effect and one post-review RuntimeError in the ambiguous case at seed 1217. The cause remains unknown. |
| Local witness trial | Confirmed ten common submissions, one additional overdue check in experimental mode, one strict commit, and five experimental commits including four reviewed outage reads. Four retained obligations used eight gross units and reconciled in a later 192.153 ms batch under a controlled clock. The implementation uses a 30-second restriction on new deferral. |
| Synthetic policies and ablations | Checked 12,000 cases per profile, including 6,459 legitimate and 4,928 disallowed cases. Tiered witnessing completed 5,953 legitimate cases and strict witnessing completed 5,419, a gain of 534 or 8.27 percentage points. The seed range, conditional percentile sensitivity interval, disallowed counts, and ablation values match the earlier audit. |
| PostgreSQL workloads | Confirmed all four request counts, 13 commits and 39,000 of 40,000 units at every load. The 1,000-attempt run included 987 blocks and processed 27.36 attempts/s. The reported authorization percentiles, committed-sample percentiles, and client resource figures match the archived output. |
| Bounded formal search | Confirmed 320 reachable states, 926 transitions, 192 states examined for bounded deadline progress, and counterexamples for all nine weakened variants. The model bounds and all three equations match the original. |
| Workload and authorization latencies | Recomputed the model and deterministic medians and percentiles from archived observations. The existing statistical note describes these as nearest-index calculations. The workflow reanalysis code actually interpolates between neighboring observations, while the PostgreSQL benchmark uses nearest-index quantiles. The revision preserves the reported values and leaves the calculation code unchanged. |

Sources include the [Phase 3 protocol](../../docs/phase3/EXPERIMENT_PROTOCOL.md), [agent trace](../../research/results/phase3/agent-final.json), [witness trial](../../research/results/phase3/runtime-witness-v1.json), [modeled comparison](../../research/results/phase3/modeled-final.json), [PostgreSQL workload](../../research/results/phase3/postgres-final.json), [formal output](../../research/results/phase3/formal-v2.json), and the [reanalysis code](recalculate.py).

## Source and reference checks

- Markdown and LaTeX comparisons matched all three display equations, 13 table bodies, 10 figure references, and the 18 citations in their original order. Author identity, corresponding email, title, and version match the baseline.
- Hashes matched for 84 files, including the baseline manuscript, historical four-page manuscript, figure and table assets, bibliography, and archived evidence. The revised editions point to the existing data and artwork.
- The 18 bibliography entries match the baseline. Cornell's repository and the RFC Editor confirmed the records behind two citation URLs that redirected. Both original destinations resolved to their primary records. [Reference verification](REFERENCE_VERIFICATION.md) · [Schneider at Cornell](https://ecommons.cornell.edu/entities/publication/5a936aa1-8a4f-41df-bc17-f2db479cf33e) · [RFC 9162](https://www.rfc-editor.org/info/rfc9162/)
- The PDF retained three numbered equations, 10 figures, 13 tables, and 18 resolved internal citations with 18 external bibliography URLs. Visual review covered all 16 pages, including the two pages changed in the last wording pass.

Scope remains limited to the fixed model and tools, synthetic records, protected effects in the tested adapters, shared local trust, the controlled fault and clock, and the finite model. The results provide no basis for an operational failure-rate estimate. The prototype retains its Category B designation.

