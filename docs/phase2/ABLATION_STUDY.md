# Comparative and ablation study

Five fixed seeds supplied 20,000 paired cases per profile. The labels are 10,744 legitimate, 8,251 disallowed and 1,005 ambiguous. The ambiguous cases are a separate denominator.

| Profile | Legitimate completed | Disallowed effects |
|---|---:|---:|
| Role-based | 10,744 | 6,684 |
| Stateless per-request | 10,744 | 3,431 |
| Agent guardrails | 10,744 | 4,470 |
| Centralized stateful | 10,744 | 776 |
| Conventional multi-approval | 9,202 | 2,601 |
| Full strict profile | 8,946 | 0 |
| Without cumulative accounting | 8,946 | 1,046 |
| Without delegation attenuation | 8,946 | 770 |
| Without resource recheck | 8,946 | 1,746 |
| Without dependency awareness | 8,946 | 740 |
| Without memory provenance | 8,946 | 751 |
| Without independent evidence | 10,744 | 0 |

The centralized stateful baseline includes exact resource checks, revocation, shared budgets, delegation and provenance. It matches intrinsic checks within those modeled families. Its residual effects occur under dependency failure assumptions. Removing evidence ties the full profile on intrinsic policy decisions but loses mandatory acknowledgement in 457 high-impact cases.

Full legitimate completion was 83.26%, with a descriptive seed range of 82.28% to 84.05%. Architecture D reached 92.11%, with a seed range of 90.87% to 92.62%. These are model responses to a prespecified case mixture. They do not estimate production or vendor performance. [Raw data](../../research/results/phase2/modeled-final.json)
