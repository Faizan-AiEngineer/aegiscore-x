# Expanded formal verification

Preserved the v0.1 model and its three counterexamples. The new bounded model verified 256 reachable states and 648 transitions for two modeled principals and a one-unit shared budget. It models overlapping reservations, commit, expiry, ancestor revocation, consumed grants, witness availability, partial identity compromise and reviewed recovery. Committed and pending-observed counts are conserved.

Six weakened variants produced counterexamples for budget overrun, revocation, replay, missing witness, scope expansion and unapproved recovery. Every pending observation has a path to reconciliation subject to witness recovery and scheduling. Guaranteed progress under indefinite outage and fairness are outside the model.

Service protocols, PostgreSQL recovery, privilege grants, TLS, cryptography and physical isolation are implementation and deployment concerns. [Model and counterexamples](../../research/results/phase2/formal.json)
