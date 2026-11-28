# Phase 2 experimental protocol

Fixed before the final run. Development seeds 31 and 59 and final seeds 401, 503, 607, 709 and 811 are disjoint. The independent unit for uncertainty is the seed, with 4,000 paired cases within each seed. Use 400 cases per development seed. Cases are inert records. Frequency and exposure values are selected for comparisons and are separate from estimates of production incidence.

## Hypotheses

- H1. Exact, current execution-side checks prevent modeled resource effects despite an earlier stale or altered grant.
- H2. Accounting for pending exposure and cumulative ancestors reduces effects outside budget across sessions.
- H3. A mandatory single witness costs utility during service loss. A quorum reduces unavailability under independent loss and remains sensitive to correlated outage. Deferral trades immediate evidence for a bounded queue.
- H4. A competent centralized stateful baseline may match the integrated profile on intrinsic policy cases. Separation should matter under defined cross-boundary failures.

## Design

Generate ordinary cases, unusual legitimate cases, scope and approval failures, exposure overruns, invalid delegation, stale and replayed grants, evidence unavailability, partial role or administrative failures, provenance failures, and unresolved review. Generate ground truth directly from scenario family, independently of the profile predicates. Ambiguous cases remain a distinct denominator. Cases include exposure quantities and shared witness-domain state. Preserve the generator, seeds and raw outputs. Compare role-based, stateless, local guardrail, centralized stateful and conventional multi-approval baselines to the full policy, plus six component ablations. Compare evidence architectures A to D while holding all other checks fixed.

The protected kernel runs have a separate denominator and configuration. Issue and execute typed requests with 40, 100, 500 and 1,000 submissions over a bounded worker pool. Set each request to 3,000 simulated units, organization cap 40,000, unique request identifiers, four agents and eight worker threads. A permissible result has at most 13 effects. Repeats with the same identifier must create no extra effect. Run restart/rollback checks separately. Capture timing distributions, counts and database size.

## Analysis and acceptance

Report aggregate counts and per-seed utility, unauthorized effects, evidence violations, pending delays, successful reconciliation and residual exposure. Preserve the paired seed ranges and absolute denominators. Descriptive seed-level ranges are used since five seeds and a synthetic mixture do not support strong population claims. Time actual kernel authorization and execution independently and report p50/p95/p99, wall and process CPU. Gate release on no unauthorized or over-budget effects in the hardened runtime, strict high-impact acknowledgement, exact baseline reconciliation and detection of deliberately weakened model variants. Preserve failures and document deviations. Types, corrupt receipts and outage states are synthetic fixtures.
