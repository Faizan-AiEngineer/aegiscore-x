# Phase 2 implementation plan

1. Preserve v0.1 artifacts, reproduce the catalog and classifications, and record audit findings.
2. Install PostgreSQL locally from portable, verified binaries on D if the host supports them. Add schema migration, writer serialization, hardening constraints and backend integration tests. Keep SQLite for restricted demonstration.
3. Develop credential-restricted role processes, separate key custody and local verification, and document constraints of shared Windows and database administration.
4. Add strict precommit evidence, signed witness acknowledgements, and explicit opt-in bounded deferral with a small cap where feasible. Compare all four architectures with seed-level uncertainty.
5. Inspect model availability. Keep a deterministic driver and a tool boundary capable of enforcing policy independently of model output.
6. Expand typed record accounting, controlled fault modeling and formal checks before interface work.
7. Run fixed final experiments and comparative ablations. Preserve measured and modeled artifacts separately.
8. Verify the actual application in Chrome, run security scans and document ready and pending gates.

The critical shared-trust finding has a concrete remediation plan. Administrative and physical independence remain release blockers for Category A. Keep all package, browser, database, and pytest paths under the D checkout. Never remove the two historical fixtures.
