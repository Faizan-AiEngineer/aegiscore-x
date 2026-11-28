# PostgreSQL verification

PostgreSQL 17.12 ran on Windows from the checksum-verified EDB portable distribution. The archive, binaries, data, logs and credentials reside under `.runtime/phase2` on D:. The health check reported synchronous WAL commit. This cluster was bound to 127.0.0.1.

At READ COMMITTED, each authorized writer takes the row lock on `transaction_guard` before reading policy, reservations, revocation or resources. The next guarded writer sees the previous commit. Decision, effect, reservation consumption and outcome outbox update share one state transaction. A separate witness database records the precommit receipt and can retain it across rollback. Acknowledgement and TTL are checked again before effect. This database policy trusts direct DML by provisioned service accounts, and a shared transaction guard is a deliberate throughput tradeoff. [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html)

| Requests | Workers | Commits | Blocks | Exposure |
|---:|---:|---:|---:|---:|
| 40 | 8 | 13 | 27 | 39,000 / 40,000 |
| 100 | 8 | 13 | 87 | 39,000 / 40,000 |
| 500 | 8 | 13 | 487 | 39,000 / 40,000 |
| 1,000 | 8 | 13 | 987 | 39,000 / 40,000 |

The injected transaction failure left no resource effect. The reservation survived the real PostgreSQL fast stop/start, then produced one effect. A retry returned that effect. Quarantine rejected a pending request. This verifies a local restart and application rollback rather than durability under physical power loss or synchronous replica failover.

At 1,000 requests, throughput was 27.75 attempts/s, authorization p50/p95/p99 was 270.62/372.88/464.86 ms, and successful end-to-end p50/p95/p99 was 897.93/931.66/931.77 ms across 13 commits. The client used 23.77 CPU seconds and 1,965,706 peak traced Python bytes. Database storage was 9,421,327 bytes and witness storage was 2,326,528 bytes. These are in-process gateway measurements with a real PostgreSQL server and a local SQLite witness. The separate process check measures behavior, with no latency claim. [Raw PostgreSQL results](../../research/results/phase2/postgresql-v2.json)

The three transactional migrations initialize schema, add data constraints and create an indexed exposure-record table. Workspace markers prevent accidental reuse of SQLite evidence with a new PostgreSQL deployment. There is no automatic copy of legacy SQLite records. SQLite is retained as a restricted demo.

A follow-up checked expired reservation release, three concurrent grant/execution/revocation races and PostgreSQL immediate-mode restart. Two effects linearized before quarantine. The other test committed none, and none left pending grants. The immediate restart preserved an acknowledged committed effect and its replay returned the existing result. Physical power-loss tests and replica failover remain outside verification. [Boundary run](../../research/results/phase2/postgresql-boundaries.json)
