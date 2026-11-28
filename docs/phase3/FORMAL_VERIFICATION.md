# Formal verification

The Phase 3 explicit-state model explores two principals, a two-unit shared budget, one concurrent deferred obligation and three abstract age states. Actions cover reservation, expiry, effects, witness state, revocation, recovery, delegation, replay, reconciliation and deferral restriction. It checked **320 states and 926 transitions** with no reference-model violation.

Nine deliberately weakened variants produced counterexamples for unauthorized execution, shared budget, revocation, unauthorized recovery, delegation, missing high-impact witness, deferred cap, deadline restriction and replay. The model checks that 192 reachable pending states reach restriction within two scheduled deadline ticks if unreconciled. Reconciliation requires witness recovery and a scheduled attempt. Cryptographic correctness, scheduler fairness and indefinite outages are outside the bounded proof. [Counterexamples](../../research/results/phase3/formal-v2.json)

The original Phase 1 and Phase 2 models and results remain available. The verification levels apply to the explicit assumptions and are separate from kernel, PostgreSQL or browser tests.
