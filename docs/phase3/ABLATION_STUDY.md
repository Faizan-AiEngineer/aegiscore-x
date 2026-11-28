# Ablation study

The final 12,000-case paired model uses 6,459 legitimate, 4,928 disallowed and 613 ambiguous cases. The strict profile committed 5,419 legitimate and zero disallowed cases.

| Removed check | Disallowed effects |
|---|---:|
| Cumulative budget | 554 |
| Delegation attenuation | 470 |
| Resource-side recheck | 1,022 |
| Dependency awareness | 465 |
| Memory provenance | 516 |
| Independent witnessing | 0 |

Witness removal preserved the intrinsic authorization count while violating a separate evidence requirement. Removing deferred bounds in the single-primary deferral comparator improved legitimate completion by two cases, and peak outstanding exposure rose from eight to nine units. This violates the eight-unit evidence cap. Witness-mode results and actual kernel behavior use separate artifacts. [Modeled raw results](../../research/results/phase3/modeled-final.json)
