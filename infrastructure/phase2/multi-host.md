# Multi-host research configuration

This is an unverified configuration for an authorized private network. Each app binds loopback. Use an independently managed internal HTTPS reverse proxy on each remote node. Restrict its callers to the listed service identities and private IPs, set upstream Host to 127.0.0.1, verify its CA, and set PostgreSQL clients to sslmode=verify-full. Keep each role's files and environment with that role's administrator.

| Service | Local input | Allowed inbound caller |
|---|---|---|
| Gateway | trust.json and state marker | Approved research clients |
| Identity, policy, budget | Own worker.json, proof.key and scoped read-only DSN | Gateway |
| Protocol profile | Own worker.json and proof.key | Gateway |
| Evidence | Own worker.json, proof.key, ledger.key and evidence volume | Approved proof and evidence clients |
| Resource | resource.json and scoped state DSN | Gateway |
| Containment | containment.json and scoped state DSN | Gateway |

1. Apply migrations on the database host with `python -m aegiscore migrate`. Review table grants in `scripts/verify_process_trust.py` before provisioning roles.
2. Generate role manifests with `python -m aegiscore.authority prepare --directory <provisioner-dir> --port 8100`. Provision only each role's own files on its node. Replace local URLs in consumer manifests with the corresponding internal HTTPS endpoint.
3. Launch roles with `python -m aegiscore.authority serve --directory <role-dir> --port <port>`. Provide AEGIS_AUTHORITY_DATABASE_URL for database readers.
4. With evidence available, initialize state using `python -m aegiscore init --directory <state-dir> --trust <trust.json>`. Share the nonsecret workspace marker with the resource and containment service administrators.
5. Launch each app using `python -m aegiscore serve --directory <state-dir> --trust <manifest> --port <port>`. Use `--resource-only` and `--containment-only` on the respective nodes. Keep the owner credential out of runtime accounts.
6. Validate distinct owners, role and transport restrictions, signing-key rotation, evidence receipts, retained checkpoints and outages before promotion. The local harness provides a loopback reference.
