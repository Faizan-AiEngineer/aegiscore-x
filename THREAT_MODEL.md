# Threat model

Protect intent contracts, simulated effects, resource ledgers, agent credentials, memory versions, approval state, evidence and signing keys. Treat every agent request and external observation as untrusted until independently validated. A compromised agent has its own credential and can submit concurrent typed requests. The model allows stale tokens, compromised identity, denied delegation, unavailable trust services, altered evidence and missing observations. Failure experiments use declarative states and inert fixtures.

Trusted components include the kernel process, resource catalog, authority key custody, authenticated local operators, system clock, SQLite and cryptography libraries, and the Windows host account. Administrative reads and writes are role-gated. SQLite write serialization defines the execution and revocation ordering. A credential exposed at the OS level has the rights of its principal. A privileged host administrator or compromised kernel can affect both local databases and keys. Separate files and signing roles provide logical separation. Administrative or physical independence requires separately owned services, off-host checkpoints, durable storage, and verified recovery procedures.

The availability model allows failure closed on unavailable proof, database or precommit evidence services. In-flight actions that acquire the write boundary before containment can finish. Later executions revalidate ancestors and credential generation. Deployment threats such as host escape, real network intrusion, external financial settlement, side channels and coordinated distributed consensus are outside local verification. Security depends on private Ed25519 keys, correct signature verification, collision resistance of SHA-256, and unpredictable bearer credentials.

## Phase 2 boundaries

The isolated process profile prevents the agent or an unauthenticated resource caller from selecting state permissions, constructing valid required proof bundles, or bypassing transaction accounting. A single Windows administrator or privileged database principal remains a correlated dependency. The model of independent trust owners and the actual one-host service deployment have separate evidence. Direct exposure counts typed units and unique synthetic views. Downstream disclosure and production resource adapters remain outside the verification scope. [Process assumptions](docs/phase2/DISTRIBUTED_TRUST_ARCHITECTURE.md)

## Phase 3 boundaries

A model is an untrusted proposed-tool selector operating on synthetic data and redacted outcomes. The adapter and resource enforce stable shapes, role boundaries, shared budgets and prerequired operations. The experimental journal inherits trust in its Windows and PostgreSQL owner. Host administration, production effects, outside TLS proxy deployments and independently administered witnesses remain open. [Distributed validation](docs/phase3/DISTRIBUTED_TRUST_VALIDATION.md)
