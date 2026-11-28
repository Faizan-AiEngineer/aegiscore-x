# Phase 2 failure analysis

- A first Windows database launch began before the portable archive finished extracting. After extraction completed, the checksum-verified PostgreSQL package initialized successfully.
- The first 40-request run reached its cap but failed serializing a PostgreSQL decimal aggregate. The report was preserved and the rerun explicitly converts integral exposure before writing JSON. [Failed report](../../research/results/phase2/postgresql-v1.json)
- Browser development and the initial process check detected a trust endpoint function name shadowing the captured runtime trust object. The corrected endpoint is covered by an API execution test. [Initial process run](../../research/results/phase2/process-trust-v1.json)
- Correlated witness failure reduces utility. One deferred record remained unresolved at the modeled horizon under C and D. Neither policy is enabled in the runtime.
- Peak Python allocation excludes database server and native memory. The test uses a PostgreSQL fast restart and a controlled exception, so physical power loss and replica failover stay unverified.
- Both historical C-drive pytest fixtures were inventoried without deleting or writing them. The project-local harnesses now use the D-drive workspace.

- The first corrected isolated-process check rejected work during witness interruption but the client deadline expired before the failure response crossed both hops. Shorter witness deadlines and longer outer forwarding deadlines returned an explicit 503 in the next pass. [Preserved timeout run](../../research/results/phase2/process-trust-v2.json) · [Passed rerun](../../research/results/phase2/process-trust-v3.json)
- Static checking originally found untyped report and storage unions. Package paths and model types were corrected, and all 18 backend/model source modules passed.
