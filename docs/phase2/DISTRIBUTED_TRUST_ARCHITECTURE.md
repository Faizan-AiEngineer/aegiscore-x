# Distributed trust architecture

```mermaid
flowchart TD
  A[Agent] --> G[Gateway]
  G --> I[Identity proof]
  G --> P[Policy proof]
  G --> B[Budget proof]
  G --> V[Protocol profile proof]
  G --> W[Evidence witness]
  G --> R[Protected resource]
  G --> C[Containment and recovery]
  I --> S[(PostgreSQL state)]
  P --> S
  B --> S
  R --> S
  C --> S
  R --> W
  C --> W
```

The process profile uses service-specific credentials and signing keys. Resource and containment endpoints require the service identity and original caller identity. Their manifests omit proof-issuance credentials. Identity, policy and budget workers use different PostgreSQL logins with SELECT limited to their tables. The resource role has narrower DML than gateway and containment. Gateway and containment DML and database administration remain shared critical dependencies.

Delegation ancestry, policy version, budget, role key IDs, scoped audience, exact operation, app credential generation and expiry are bound in one versioned envelope. The environment role checks the protocol profile and expiry. Operating-system attestation is outside this role. A separate witness ledger key signs persisted acknowledgement and checkpoints. Outcome acknowledgement follows the durable state outbox.

For local authority rotation, drain the role and stop the authority, gateway, resource and containment processes. Reissue the role key with `python -m aegiscore.authority prepare --directory <authorities> --port 8100 --rotate policy`. Restart using the new pinned key and credential manifests. The previous key's grants fail verification. Evidence history continues under its separate ledger key.

Process, credential and key separation are distinct from container, administrative and physical separation. All local processes share a Windows owner. Actual independent administration and physical isolation remain pending. [Private multi-host configuration](../../infrastructure/phase2/multi-host.md)

## Verified local behavior

Eight processes ran on distinct loopback ports. All five proof roles reported their pinned keys reachable. Direct access without the scoped service credential returned 401. An altered action and a retired proof grant returned 403. Witness interruption returned 503; after the witness restarted, the original action committed once. Containment rejected a later use with 401. The PostgreSQL state contained zero private signing keys. [Process results](../../research/results/phase2/process-trust-v3.json)

In the declared ownership model, supplying all five role signatures requires five independent custody domains or one shared host domain. Supplying two quorum receipts requires two independent witness owners or one common owner. Claims apply to role proof supply under the model. Trusted database and resource mutation is outside that count. [Modeled cut sets](../../research/results/phase2/trust-cut-model.json)
