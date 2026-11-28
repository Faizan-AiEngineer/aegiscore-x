# Result history

| Artifact | Outcome |
|---|---|
| development-v1.json | Development seeds with stored per-event checkpoints |
| final-v1.json | First measured final seeds before stored per-event checkpoints. Smaller modeled scales only |
| final-v2 attempt | Completed the kernel workload but failed to release the Windows SQLite evidence handle during temporary workspace cleanup. Exit 1, WinError 32. No final JSON was written by that attempt |
| final-v2.json | Corrected SQLite read lifetime and reran the same workload successfully |
| final-v3.json | Added the required 100,000-event scale. Corpus labels and profile rules were held fixed |
| final-v4.json | Reran after adding explicit proposal receipts. The policy predicates and dataset remain identical |

Initial browser checks exposed a select label mismatch and then an HTML form named-field collision. Both were corrected before the passing Chrome run. See [failure analysis](../../docs/FAILURE_ANALYSIS.md).
