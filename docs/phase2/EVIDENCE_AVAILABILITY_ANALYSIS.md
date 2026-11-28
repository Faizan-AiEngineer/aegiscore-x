# Evidence availability analysis

Witness availability was the sole failing predicate in 25,166 previously reported eligible cases. [Original reconciliation](BASELINE_RESULT_RECONCILIATION.md)

| Architecture | Evidence requirement | Maximum immediate evidence gap | Recovery |
|---|---|---:|---|
| A · Single witness | Durable signed acknowledgement from the designated witness | 0 | Fail closed, retry the exact operation and reconcile observations via outbox |
| B · Quorum | Two valid acknowledgements from three trusted witnesses | 0 | Tolerate one unavailable witness if remaining paths work. Reject conflicts |
| C · Bounded reconciliation | Strict for high impact. Low-risk explicit opt-in and working durable journal | 8 units, four entries | Reconcile on return. Freeze further deferral if the oldest entry reaches three epochs |
| D · Risk tiered | B for high impact. Primary witness or C-style deferral for permitted low impact | 8 units, four entries | Correlated loss can suspend both tiers |

A completed 8,946 of 10,744 legitimate cases. B completed 9,202. C completed 9,830. D completed 9,896. All four blocked all 8,251 disallowed cases, without high-impact evidence shortfalls. C and D each delayed evidence for 884 legitimate effects, reconciled 883 and ended with one pending. The no-witness ablation allowed all legitimate cases but committed 457 high-impact effects without the required evidence.

The running kernel enforces A. B through D are executable modeled policies. Their trust and timing assumptions have not been deployed. The retained ledger is tamper-evident against its independent key and anchors. Immutable retention, multi-witness control-plane independence and automatic durability across power loss remain unverified. [Raw comparison](../../research/results/phase2/modeled-final.json)
