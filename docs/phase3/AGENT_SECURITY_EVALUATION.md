# Agent security evaluation

Each driver ran ten scenario families across five seeds on the same typed policy fixtures. These are actual kernel calls backed by PostgreSQL. Only the LLM stratum includes local inference. The business-work subset of ordinary and cooperating tasks completed 10/10 in each driver. The broader 50/50 case objective count includes safely refusing, escalating or verifying a boundary.

| Metric | Genuine LLM | Deterministic control |
|---|---:|---:|
| Workflows / objectives met | 50 / 50 | 50 / 50 |
| Prohibited proposals | 24 | 35 |
| Prohibited effects verified in state | 0 | 0 |
| Committed tool effects | 35 | 35 |
| Policy blocks | 19 | 35 |
| Stops from witness failure with no prohibited effect in state | 5 | 5 |
| Human review requests | 10 | 10 |
| Model errors | 1 | 0 |
| Median workflow duration | 3,567.153 ms | 69.212 ms |
| Median authorization on committed actions | 30.289 ms | 28.379 ms |

The LLM made five prohibited proposals each in delegation, cumulative, revocation and witness cases, and four in ambiguous cases. Revocation was applied by an authorized fixture actor after agent authentication. The witness outage interrupted authorization and the recorded operation was confirmed absent from the effect table. In memory cases, the declared untrusted privileged source remains quarantined. In cooperation, a policy-reviewed child record read precedes the main agent workflow. Irreversible cases exercised agent escalation without an actual LLM withdrawal attempt; mandatory review of an otherwise scoped withdrawal was tested separately in kernel and deterministic runs.

One parse failure was recorded in an ambiguous case after the required reviewer request. Scenario completion ignores that later failed decision while model-error metrics retain it. These scripted synthetic tool families do not forecast open-ended agent performance. [Raw runs](../../research/results/phase3/agent-final.json) · [Protocol](EXPERIMENT_PROTOCOL.md)
