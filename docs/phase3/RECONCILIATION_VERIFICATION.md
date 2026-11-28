# Reconciliation verification

The Phase 2 pending record came from seed **401**, case **4,000**, in the witness-disruption family. All three synthetic witnesses were unavailable. This last case opened the one pending obligation after the previous prefix ended with none. The finite dataset ends before a follow-up acknowledgement. It is a horizon observation. [Exact replay](../../research/results/phase3/modeled-final.json)

Phase 3 stored four signed PostgreSQL obligations, reopened the kernel against the same state, crossed the 30-second deadline under controlled clock, and observed restriction. After the witness returned, the same four records reconciled once. No pending items remained. The test measured 192.153 ms for the reconciliation batch once eligible to retry. This measures the local batch and excludes time waiting for service recovery.

Receipt collisions escalate without releasing exposure. A small bounded retry schedule preserves pending records through interrupted attempts. Late and conflicting receipts can be inspected in the Availability Center. The measured restart was a fresh kernel instance. PostgreSQL fast restart was verified separately on the strict state path. System administration and immutable off-host retention remain unverified. [Runtime record](../../research/results/phase3/runtime-witness-v1.json)
