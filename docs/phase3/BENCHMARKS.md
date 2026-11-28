# Final benchmark results

## Modeled policy comparison

The paired denominator is 12,000 synthetic cases per profile across five fixed seeds. The strict profile completed 5,419 of 6,459 legitimate cases (83.90%) and blocked all 4,928 disallowed cases. There were 613 ambiguous cases. [Raw modeled data](../../research/results/phase3/modeled-final.json)

| Profile | Legitimate completed | Disallowed committed |
|---|---:|---:|
| RBAC | 6,459 | 4,008 |
| Stateless request policy | 6,459 | 2,092 |
| Agent guardrails | 6,459 | 2,610 |
| Strong centralized stateful | 6,459 | 487 |
| Independent multi-approval | 5,573 | 1,585 |
| Full strict | 5,419 | 0 |
| Full modeled tiered | 5,953 | 0 |

Two mandatory witnesses completed 4,999 eligible cases, two-of-three completed 5,573, bounded deferral 5,922, and modeled tiered 5,953. The tiered improvement is **534 of 6,459**, or **8.27 percentage points**, under the fixed model. All 503 modeled deferred tiered obligations reconciled in this run. These are descriptive sample results under the stated assumptions.

## PostgreSQL and runtime trials

At 40, 100, 500 and 1,000 requests, committed exposure stayed at 39,000 of 40,000 with 13 commits each. At 1,000 requests, throughput was 27.36 attempts/s. Authorization p50/p95/p99 was 274.42/375.85/446.79 ms. Successful end-to-end p50/p95/p99 was 981.72/987.62/989.32 ms across 13 effects. The load client used 23.52 CPU seconds and 1,967,439 peak traced Python bytes. [PostgreSQL run](../../research/results/phase3/postgres-final.json)

The actual evidence trial is separate and uses one strict witness or explicit reviewed in-process deferral. See [Runtime evidence](RISK_TIERED_WITNESSING.md) and [Agent evaluation](AGENT_SECURITY_EVALUATION.md).
