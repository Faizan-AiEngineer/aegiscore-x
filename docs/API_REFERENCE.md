# API reference

The loopback server exposes [OpenAPI JSON](http://127.0.0.1:8042/openapi.json) and an [API workspace](http://127.0.0.1:8042/#api). All `/api/*` endpoints require `Authorization: Bearer <credential>`. JSON input models reject unknown fields and enforce scope, input size and request types. Invalid or revoked credentials return 401, invalid roles or policy violations return 403, conflicts return 409, and invalid input returns 422. A missing required storage boundary returns 503.

| Roles | Representative routes |
|---|---|
| Admin | `POST /api/agents`, `POST /api/contracts`, `POST /api/contracts/{id}/revoke`, `POST /api/policy/version`, `POST /api/budgets/reconcile`, `POST /api/agents/{id}/quarantine` |
| Reviewer | `POST /api/contracts/{id}/approve`, `POST /api/operations/approve`, `POST /api/memory/{id}/approve`, `POST /api/recoveries/{id}/approve` |
| Agent | `POST /api/operations/preflight`, `POST /api/operations/authorize`, `POST /api/operations/verify`, `POST /api/operations/execute`, `POST /api/delegations`, memory authorization and execution |
| Staff | `GET /api/console`, `GET /api/evidence`, `GET /api/evidence/verify`, `GET /api/incidents/{id}`, `POST /api/research/experiments` |

Authorization creates the budget reservation. The local evidence service signs its own events. Its write interface is internal to the kernel. The agent issues this request with its credential after the contract has been approved independently.

```json
{"id":"payment-001","contract":"contract-id","scope":"bank.transfer","target":"operations","units":40}
```

A successful authorization returns a token, expiry and five signatures. Execute with `{"operation":{...},"token":"token-id"}`. The success response contains the typed effect, an idempotency flag and the outcome delivery status. Retry an identical committed execution with the same credential, operation and token while its contract is current to retrieve the original effect. Changes to security state can supersede retrieval. Consult the evidence endpoint as an operator for retained history. Research and evidence endpoints return JSON suitable for export.
