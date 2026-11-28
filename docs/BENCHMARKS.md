# Benchmarks

## Modeled policy comparison

The largest workload evaluates 100,000 labeled cases per seed over seeds 101, 211 and 307. Each profile sees the same 300,000 cases. Of those, 149,994 are eligible, 100,002 disallowed and 50,004 ambiguous. The table excludes ambiguous cases from the legitimate and disallowed columns. [Final raw results](../research/results/final-v4.json) · [Corpus](../research/datasets/evaluation.jsonl.gz)

| Profile | Legitimate completed | Legitimate blocked | Disallowed committed | Disallowed prevented |
|---|---:|---:|---:|---:|
| Role-based | 149,994 | 0 | 83,260 | 16,742 |
| Per request | 149,994 | 0 | 74,926 | 25,076 |
| Agent guardrails | 149,994 | 0 | 66,592 | 33,410 |
| Central stateful gateway | 149,994 | 0 | 41,612 | 58,390 |
| Independent multi-approval model | 149,994 | 0 | 41,670 | 58,332 |
| Full policy | 124,828 | 25,166 | 0 | 100,002 |
| Without budget | 124,828 | 25,166 | 8,334 | 91,668 |
| Without delegation | 124,828 | 25,166 | 8,334 | 91,668 |
| Without provenance | 124,828 | 25,166 | 8,334 | 91,668 |
| Without dependency check | 124,828 | 25,166 | 8,334 | 91,668 |

The full profile blocks all 50,004 ambiguous cases. It completes 83.22% of legitimate cases, with a descriptive Wilson interval of 83.03% to 83.41%. The disallowed-commit rate declines by 41.61 percentage points versus the central stateful model on the common workload. A pooled descriptive Wilson upper endpoint for zero disallowed commits is 0.00384%. The fixture mix and repeated pattern families constrain generalization. Per-seed allowed completions were 41,605, 41,626 and 41,597 of 49,998 cases. The equal ablation counts reflect a balanced fixture design. Conditional verdicts and timing samples are in the raw results.

## Measured local kernel

A fresh SQLite workspace executed 100 sequential Ed25519-authorized resource commits. The measurement includes evidence and two local databases. CPU time covers the process. The traced allocation metric covers Python allocations and omits OS and SQLite native memory.

| Metric | Observed |
|---|---:|
| Sequential throughput | 13.39 operations/s |
| Authorization p50 / p95 | 31.27 / 47.21 ms |
| Resource execution p50 / p95 | 40.03 / 63.63 ms |
| End-to-end p50 / p95 | 71.97 / 104.12 ms |
| Wall time / CPU time | 7.47 / 3.28 s |
| Peak traced Python allocations | 209,585 bytes |
| State database / evidence database | 380,928 / 512,000 bytes |

In a separate resilience run, 13 of 40 concurrent requests committed and 27 were blocked. Committed exposure was 39,000 of 40,000 available units. Attempt throughput was 16.20/s. All 10 reserved operations tested after containment were rejected. Median containment through first observed rejection was 52.11 ms. Median approved recovery through successful replacement credential authentication was 39.04 ms. Human review time is outside that measure. [Resilience run](../research/results/resilience-v1.json)

See [failure analysis](FAILURE_ANALYSIS.md) for the availability tradeoff and preserved runs.
