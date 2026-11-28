# Formal verification

The executable finite-state checker explores an abstract two-agent, two-unit system with bounded credential generations, reservation, expiry, commit, quarantine, review and recovery transitions. The unmodified model visited 38 reachable states and 95 transitions with zero invariant violations. The budget, revoked-principal and evidence mutants each produced a counterexample. See the machine-readable [run](../research/results/final-v4.json).

The model checks committed plus reserved exposure, authorization generation at commit and evidence count equality for abstract committed effects. It abstracts away API authentication, cryptographic implementations, the operator ACL, SQLite and two-store delivery. Those components are evaluated separately by implementation tests and browser workflows. Memory and recovery semantics also have implementation tests beyond the bounded model.
