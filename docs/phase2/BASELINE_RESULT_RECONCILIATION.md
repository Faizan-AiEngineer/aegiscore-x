# v0.1 result reconciliation

Read every row in the preserved gzip corpus and matched the original generator byte-independent records by seed and ordinal. Each of the 300,000 records had a unique key. Three seeds each contributed 49,998 legitimate, 33,334 disallowed and 16,668 ambiguous cases. All 90 profile/seed/scale decision distributions reproduced against the archived report.

| Label | Cases | Full profile committed | Full profile blocked |
|---|---:|---:|---:|
| Legitimate | 149,994 | 124,828 | 25,166 |
| Disallowed | 100,002 | 0 | 100,002 |
| Ambiguous | 50,004 | 0 | 50,004 |

The 50,004 remaining cases are explicitly labeled ambiguous. None were duplicates, refused input, or unclassified. In every one of the 25,166 blocked legitimate records, the evidence witness predicate was the only failing full-profile rule. Removing that predicate while holding the other rules fixed makes those records pass. This explains the 16.78% modeled block rate and says nothing about the prevalence of witness outages in deployed systems.

The stored archive SHA-256 matches the reported value. The reconciliation reproduces outcome counts. The original timings remain recorded observations. [Machine result](../../research/results/phase2/v01-reconciliation.json) · [Original count archive](../../research/results/final-v4.json)
