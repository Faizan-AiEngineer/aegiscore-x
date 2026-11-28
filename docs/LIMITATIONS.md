# Limitations

- SQLite, the resource verifier and all signing roles share one Windows host and application. The graph estimates dependency cut sets under stated assumptions. Distributed key custody, attestation, Byzantine fault tolerance, production role administration and PostgreSQL are unimplemented.
- Resource adapters record typed local quantities and versions. They model financial effects, data, compute, file storage and communications. Real settlement, remote storage, cloud APIs and network delivery are outside the prototype.
- The authority signatures implement mandatory proof presence and exact binding. The local kernel makes the policy decision and produces every signature. A host compromise can bypass those controls.
- Delivery of observed outcomes depends on the local outbox and reconciliation. Evidence saved before a lost outcome is insufficient to establish completion. External retention, immutable storage and independent notification delivery require separate integrations.
- The protocol studies declared policy semantics on seeded cases. It leaves genuine LLM behavior, comparative vendor performance and real attacker success rates unmeasured. Lexical content screening, live MCP/A2A integration and external model connectors are unimplemented.
- The console is optimized for workspace-sized datasets. List views are bounded, recent evidence reads verify the full chain, and operators currently use fixed bootstrap roles. End-to-end research runs use abstract policy states for the baseline and ablation comparisons.
