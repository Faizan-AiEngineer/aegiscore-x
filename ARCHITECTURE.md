# Architecture

```mermaid
flowchart LR
  A[Deterministic agent or operator] --> G[Authenticated API and gateway]
  H[Administrator and approver] --> P[Intent and incident lifecycle]
  P --> T[(SQLite state)]
  G --> S[Typed request and signed authorization]
  S --> R[Resource-side verifier]
  R --> T
  G --> E[(Signed evidence ledger)]
  R --> E
  T --> O[Durable outcome outbox]
  O --> E
```

Authorization binds the agent generation, current policy version, exact operation, expiry and reservation identifier. The execution boundary validates required proofs, re-evaluates authorization, consumes a reservation, commits a typed effect and queues the outcome transactionally. Separate local evidence must acknowledge precommit evidence. Outcome delivery uses a stable event identifier and durable reconciliation.

Use SQLite for this local profile because Docker and PostgreSQL were unavailable. Use FastAPI, Pydantic and Ed25519 via cryptography. The frontend will use native browser APIs to avoid a separate build pipeline for a local console. Cross-process storage and administrative trust are separate concerns. See [threat model](THREAT_MODEL.md).

## Operation sequence

```mermaid
sequenceDiagram
  participant A as Agent
  participant G as Gateway
  participant R as Resource verifier
  participant S as State database
  participant E as Evidence ledger
  A->>G: Authenticated typed request
  G->>E: Signed proposal
  G->>S: Evaluate current intent and account for exposure
  G->>E: Signed authorization
  G-->>A: Exact-action proof handle
  A->>R: Same request and proof handle
  R->>S: Lock state and verify current conditions
  R->>E: Signed execution start
  R->>S: Commit effect, reservation and outbox together
  S->>E: Reconcile signed observed outcome
  R-->>A: Effect identifier and evidence delivery status
```

## State relationships

```mermaid
erDiagram
  PRINCIPAL ||--o{ CONTRACT : owns
  CONTRACT o|--o{ CONTRACT : delegates
  PRINCIPAL ||--o{ RESERVATION : requests
  CONTRACT ||--o{ RESERVATION_SCOPE : charges
  RESERVATION ||--o{ RESERVATION_SCOPE : includes
  RESERVATION ||--o| EFFECT : commits
  PRINCIPAL ||--o{ MEMORY : owns
  PRINCIPAL ||--o{ INCIDENT : affects
  INCIDENT ||--o{ RECOVERY : plans
```

## Trust boundaries

```mermaid
flowchart TB
  Agent[Agent identity] -->|Bearer restricted to agent routes| API
  Admin[Administrator and reviewer identities] -->|Separate role checks| API
  subgraph Host[One trusted Windows host]
    API[Loopback API] --> Kernel[Intent and resource checks]
    Kernel --> S[(State and local signing keys)]
    Kernel --> E[(Separate signed evidence file)]
  end
  E -->|Operator exports pinned checkpoints| Archive[Independent custody if configured]
```

[Data dictionary](docs/DATA_DICTIONARY.md) · [Boundary details](docs/SECURITY_BOUNDARIES.md)

## Phase 2 architecture

PostgreSQL 17.12 is the preferred research state backend. Transactional migrations establish constraints and direct-record exposure accounting. Independently started loopback role processes verify terminal claims against pinned public keys and scoped state readers. Resources recheck signed authority, budget and evidence after synchronization. The diagram above describes the v0.1 logical profile. PostgreSQL and the independent role processes were verified locally. [Transaction design](docs/phase2/POSTGRESQL_VERIFICATION.md) · [Distributed topology](docs/phase2/DISTRIBUTED_TRUST_ARCHITECTURE.md)

## Phase 3 controlled model and witness paths

```mermaid
flowchart LR
  M[Loopback CPU model] --> S[Bounded structured tool selector]
  O[Reviewed intent] --> G[Authorization gateway]
  S --> G
  G --> R[Protected resource]
  R --> DB[(PostgreSQL guarded state)]
  R --> E[Mandatory witness]
  DB --> J[Experimental signed low-impact journal]
  J --> E
  UI[React research console] --> G
```

Only approved low-impact named synthetic reads are eligible for the journal. Strict role-isolated processes keep mandatory witnessing. Tool plans can receive a redacted result summary and have no direct storage or role credential. [Witness rules](docs/phase3/RISK_TIERED_WITNESSING.md) · [Model integration](docs/phase3/LLM_INTEGRATION_REPORT.md)
