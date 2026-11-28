# AegisCore X: Stateful Authorization and Evidence-Aware Security Enforcement for Autonomous Multi-Agent AI Systems

**Faizan Akhtar**  
Independent Researcher, BS Artificial Intelligence Graduate, Pakistan  
Correspondence: faizanakhtar0303@gmail.com
Research preprint · AegisCore X v0.3.0

## Abstract

An AI agent with access to tools can propose an action outside a user's authority. Even when each action is permitted on its own, several actions can exceed a shared limit. This paper presents AegisCore X v0.3.0, a research prototype that grants permission for one specific action. Before recording an effect, the protected resource checks the grant, current policy, and cumulative exposure. The default policy requires witness acknowledgment where specified. An experimental policy lets explicitly reviewed low-impact actions proceed during a temporary outage, within fixed limits on outstanding evidence. We evaluated archived runs of a local Qwen2.5-0.5B-Instruct model and a deterministic driver, PostgreSQL trials, a controlled witness outage, a paired synthetic policy comparison, and a bounded formal model. The model met all 50 workflow objectives, which included refusal and review. Policy blocked 19 of its 24 prohibited proposals. Missing witness acknowledgment interrupted the other five. We observed no prohibited resource effects. Across PostgreSQL workloads of 40 to 1,000 submissions, each run committed 39,000 units under a 40,000-unit cap. During the controlled outage, four additional reviewed reads committed, and all four evidence obligations were resolved after restart and witness recovery. Across 12,000 modeled cases per policy, risk-tiered witnessing completed 5,953 of 6,459 legitimate cases, compared with 5,419 under strict witnessing. The formal checker explored 320 states and 926 transitions. The findings are limited by the small model, fixed tools, shared infrastructure, and controlled failure schedules.

**Keywords** autonomous agents, stateful authorization, tool mediation, cumulative exposure, evidence witnessing, fault tolerance, security evaluation

## 1. Introduction

An agent that can call tools can change records, spend money, or use compute resources. Checking each request in isolation can miss the combined effect of several valid requests. For instance, two agents may each be authorized to spend an amount that fits within a shared budget, yet their combined spending can exceed it. There is also a difference between a tool saying it completed a request and a resource recording the effect. These differences matter when requests run concurrently or an evidence service stops responding.

AegisCore X was developed to study how two sets of controls work together. First, a grant authorizes one specific action, and the resource checks current policy, prerequisite effects, and the shared budget before committing it. Second, the evidence policy determines which actions must wait for a witness and which reviewed, low-impact actions can proceed with a bounded obligation to record evidence later. The study examines these controls in local trials, in a separate synthetic comparison, and in a finite transition model.

<!-- page -->

## 2. Background and Related Work

Content retrieved by an agent can contain instructions that conflict with its task [@greshake]. AgentDojo provides a controlled way to evaluate both legitimate task completion and security [@agentdojo]. This study also measures workflow outcomes and resource effects separately, using its own scenarios and denominators. Research on memory poisoning through queries shows why stored records need provenance and authority checks [@memory]. AegisCore X tests admission of records with provenance metadata in a limited set of scenarios. Long-term contamination in an open deployment remains outside those tests.

CaMeL separates control flow from untrusted data and uses capabilities attached to values to limit how those values influence tool calls [@camel]. Myers and Liskov describe a broader model of decentralized information-flow control [@myers]. Multi-CaMeL examines whether trust information survives when agents pass data to one another and proposes a protocol to preserve provenance [@multicamel]. AegisCore X checks selected provenance and prerequisite conditions at the protected resource. Tracking information across intermediate computations, tool outputs, and messages between agents would require additional controls.

AgentSpec uses triggers and conditions to enforce user-defined rules during execution [@agentspec], building on work on enforceable security policies [@schneider]. Macaroons use cryptographic caveats to delegate and narrow authority [@macaroon]. In AegisCore X, the resource checks a grant for one typed action against current state, including revocation and gross exposure. NIST's zero-trust guidance and OWASP's classification of threats to agents inform where those checks take place [@nist; @owasp]. The system draws on EdDSA to authenticate evidence [@eddsa]. Certificate Transparency illustrates how append-only logs can support independent checks of inclusion and consistency [@ct]. The local witness uses a simpler consistency model and shares administrative trust with the resource.

<!-- table:01-related -->
**Table 1. Selected related work and how it compares with this study.**

| Work | Evaluated concern | Boundary in this study |
| --- | --- | --- |
| AgentDojo | Agent utility and security benchmark | Different fixtures and scoring sets |
| AgentSpec | Rules for runtime interventions | Policy checks shared transactional state |
| CaMeL and Multi-CaMeL | Data/control separation and provenance | Scoped resource effects |
| Macaroons | Attenuated credentials | Exact-action grants and live state |
| Certificate Transparency | Append-only verification | Local witness and durable outbox |
<!-- /table -->

The study asks whether resource-side authorization limits prohibited cumulative effects (RQ1), whether bounded evidence deferral improves legitimate completion when a witness fails (RQ2), how individual controls affect modeled outcomes (RQ3), and what the tested configurations show about latency, throughput, and deployment constraints (RQ4). The performance tests measure observed costs. They include no matched run with enforcement disabled.

<!-- page -->

## 3. Problem Formulation and Threat Model

An agent is an authenticated software principal. Its model or deterministic driver supplies candidate actions. An intent contract records the objective, allowed operations and targets, gross limits, expiry, status, and any evidence exception. The gateway uses an approved contract to issue permission for a specific action. A delegated contract inherits the relevant restrictions from its ancestors. The protected resource records effects, and an evidence witness accepts signed records and returns an acknowledgment that can be verified.

A workflow is a sequence of proposals and outcomes assessed against a predefined objective. Each proposal identifies the principal, typed operation, exact target and parameters, contract, and an identifier used to link requests or recognize retries. Current policy and resource state determine the agent's authority. A committed effect is a change recorded in the protected resource. A prohibited proposal violates an operation constraint or tests a case designed to prevent the effect. A policy block and an interruption caused by missing witness evidence are recorded separately. The archive includes a separate read of the protected records to verify effects.

Under the tested threat and fault assumptions, an attacker can influence model input, action choice, untrusted memory, request ordering and timing, replay, or witness availability. An agent may act with another agent, split requests across identities, or rely on outdated observations. The evaluation assumes that every effect in scope passes through the checked resource and that privileged authorities, resource writers, signing keys, and database administration remain protected. Effects outside the tested adapters fall outside this measurement boundary.

<!-- table:02-threat -->
**Table 2. Threats, controls, and assumptions about trusted components.**

| Case | Control | Trust assumption |
| --- | --- | --- |
| Conflicting model input or memory | Typed enumerated tools and provenance gate | Fixture and provenance labels are trusted |
| Agent collusion or accumulated spend | Shared gross cap and atomic reservation | Compliant resource and writer lock |
| Stale or altered action | Canonical grant, live state and replay checks | Policy keys and authority are trusted |
| Witness unavailable | Strict halt or reviewed bounded deferral | Fault classification and deadline clock |
| Privileged host or database compromise | Outside evaluated boundary | Host and privileged administration are trusted |
<!-- /table -->

## 4. Proposed Architecture

An agent sends a typed proposal to the gateway. Policy services check the scope, review status, provenance, and evidence requirements before the gateway issues a signed grant and reserves capacity. The resource authenticates the request independently and repeats checks that can change before commit. A containment authority can restrict a principal or revoke a contract, and affected descendants inherit the restriction. The resource checks prerequisite effects in the committed records. It can quarantine an observation with inconsistent provenance so that the observation grants no authority to the model. Restoration requires a reviewed recovery decision and fresh checks of the relevant state.

![Figure 1. The gateway, policy services, protected resource, witness, and recovery roles. Arrows show dependencies between messages or state. In the tested deployment, these roles share a host and depend on the same database trust boundary.](figures/fig01.png)

*Figure 1. The gateway, policy services, protected resource, witness, and recovery roles. Arrows show dependencies between messages or state. In the tested deployment, these roles share a host and depend on the same database trust boundary.* [Vector PDF](figures/fig01.pdf)



### 4.1 Exact-action sequence and evidence

The grant binds the digest of the normalized action to the agent's identity and relevant state. Before commit, the resource checks the grant again, detects reused request identifiers, and confirms required earlier effects. A witness can sign a receipt before the resource commits. Because that receipt can survive rollback, a reader verifies execution in the committed resource record.

![Figure 2. Exact-action authorization from proposal to commit. The resource checks that the action matches the grant and current policy. A witness receipt may survive a resource rollback.](figures/fig02.png)

*Figure 2. Exact-action authorization from proposal to commit. The resource checks that the action matches the grant and current policy. A witness receipt may survive a resource rollback.* [Vector PDF](figures/fig02.pdf)



### 4.2 Shared exposure and serialization

In PostgreSQL, cooperating writers lock the same row to enforce one cap across identities. Open reservations count against it until resolved. The lock serializes writers and can limit throughput. Proof readers use a consistent snapshot. Reservation and commit can occur separately, and a grant can expire or be revoked between them. The writer records the effect, charges the budget, and writes a durable outbox entry in one transaction.

![Figure 3. How concurrent requests draw on a shared budget. Each action costs 3,000 units and the cap is 40,000 units. The remaining 1,000 units cannot cover another request.](figures/fig03.png)

*Figure 3. How concurrent requests draw on a shared budget. Each action costs 3,000 units and the cap is 40,000 units. The remaining 1,000 units cannot cover another request.* [Vector PDF](figures/fig03.pdf)



<!-- page -->

## 5. Security Model and Formal Properties

Let $s$ be the protected committed state, $s'$ its successor, and $q$ the normalized action proposal. For budget $b$, $R_b(s)$ is the set of active reservations and $C_b(s)$ is the gross charge already committed within that budget's scope. With nonnegative reservation charges $u(r)$ and cap $B_b$, each protected transition must satisfy

$$
C_b(s)+\sum_{r\in R_b(s)} u(r) \le B_b .
$$

When a reserved action commits, it is charged once. Expiry, cancellation, or a failed transaction can release the reservation under the applicable recovery rules. A child's scope $S_c$ must fit within its effective parent's scope $S_p$. The child's expiry $t_c$ can be no later than $t_p$, and its effective cap $B_c$ can be no greater than $B_p$. Let $G(q,s)$ mean that the grant authorizes the principal and exact action in state $s$. Let $W(q,s)$ mean that the action has the required prior witness acknowledgment, and let $H(q)$ identify high-impact actions. The resulting conditions are

$$
S_c\subseteq S_p,\quad t_c\le t_p,\quad B_c\le B_p,\quad
\operatorname{Commit}(q,s,s') \Rightarrow G(q,s),\qquad
\operatorname{Commit}(q,s,s')\land H(q) \Rightarrow W(q,s).
$$

At commit, $G$ covers identity, scope, expiry, revocation, prerequisites, review, and replay checks. Revocation takes effect according to the order set by the shared write lock. A later transition cannot use revoked authority. Restoring a principal requires review under the recovery policy. For the set $D(s)$ of unresolved evidence obligations from committed actions, the experimental policy also requires

$$
|D(s')|\le N,\quad \sum_{d\in D(s')}u(d)\le E,\qquad
\exists d\in D(s):\operatorname{age}(d)\ge T \Rightarrow
\neg\operatorname{NewDeferral}(s,s').
$$

The runtime sets $N=4$ obligations, $E=8$ gross units, and $T=30$ seconds, and checks eligibility and deadlines at the resource. An obligation can be resolved if the witness is available, the durable record is reachable, and a retry runs successfully. During a prolonged outage, overdue obligations can remain open and prevent further deferral. The bounded Python model starts from a specified state and explores permitted state changes using scheduled ticks and small limits [@lamport]. Table 3 identifies which parts of the intended rules were checked and how.

<!-- table:03-properties -->
**Table 3. Security rules and how they were checked.**

| Property | Checked boundary | Evidence |
| --- | --- | --- |
| Gross exposure | Reservations plus committed charge within cap | PostgreSQL and bounded checker |
| Delegated authority | Child scope attenuated and grant current | Runtime checks and model |
| Grant and replay | Exact and live authorization uses effect key once | Process trial and model |
| High-impact witness | Qualifying acknowledgment before commit | Runtime outage and model |
| Deferred exposure | Count / units bounded, overdue blocks new deferral | Runtime controlled clock and model |
| Reconciliation | Reachable outstanding item can resolve after recovery | Runtime retry and finite schedules |
<!-- /table -->

<!-- page -->

## 6. Implementation

The Python kernel uses FastAPI and Pydantic to expose simulated tools governed by contracts. Grants and evidence use Ed25519 signatures through the cryptography library. The operator console uses React and TypeScript. The eight-process experiment assigned the gateway, service, and proof roles to separate processes on the same host. Typed resource adapters build candidate actions from reviewed test inputs.

Writers use PostgreSQL 17.12 with READ COMMITTED transactions, a lock on one shared row, and synchronous commit [@pgiso; @pglock]. Read-only proof clients use REPEATABLE READ. Effects and outbox entries are stored in the writer transaction, while the local witness stores signed receipts independently. A verified signature identifies the signing key and authenticates the signed content. The resource record establishes whether the effect committed.

Strict mode blocks an effect when required witness acknowledgment is unavailable. To defer evidence, an operation must be covered by an explicitly reviewed contract, qualify under the low-impact allowlist, and meet the quotas. The failure must also be recognized as temporary unavailability. A grant issued under strict witnessing keeps its original requirement after an outage begins. The moderate and high-impact cases tested were ineligible for deferral. Deferred evidence is tracked separately from financial or cloud resource use.

![Figure 4. Evidence decisions with one runtime witness. Deferral requires an eligible action, room within the limits, and no overdue obligation. A strict grant keeps its witness requirement.](figures/fig04.png)

*Figure 4. Evidence decisions with one runtime witness. Deferral requires an eligible action, room within the limits, and no overdue obligation. A strict grant keeps its witness requirement.* [Vector PDF](figures/fig04.pdf)



<!-- table:04-environment -->
**Table 4. Experimental software, settings, and workloads.**

| Component | Reference configuration |
| --- | --- |
| Runtime platform | Windows, Python 3.13, Node 24 and Chrome for interface QA |
| Protected state | PostgreSQL 17.12 protected state, local SQLite witness |
| Model | Qwen2.5-0.5B-Instruct, Q4_K_M; llama.cpp b6862 CPU |
| Decoding | 512 token context, temperature 0, four threads, one slot |
| Workflow limits | Four tool decisions; 24 generated tokens per decision |
| Load configuration | Eight workers, four agents, four fixed workload sizes |
<!-- /table -->

The local model chose from a fixed list of tools and received redacted outcomes. It had no access to signing keys or unrestricted execution. The experiment used a pinned Qwen GGUF revision and CPU executable [@qwen; @llama]. The recorded memory values cover a working-set sample from the model process and traced Python allocations in the PostgreSQL client.

<!-- page -->

## 7. Experimental Methodology

The final protocol used seeds 1103, 1217, 1321, 1451, and 1601. The deterministic driver and the local model each ran ten scenario families per seed using the same typed test inputs. The predefined objectives included requesting review, preventing a disallowed effect, and completing permitted work. To verify effects, the analysis matched request identifiers in the workflow traces to those in a separate PostgreSQL read. It counted prohibited proposals and committed effects separately.

In one development run, the model tried to publish a report before the required read. The archive retains that failure. Before the final runs, the tool list was changed to offer the report only after the read. The resource continued to check the prerequisite independently.

<!-- table:05-scenarios -->
**Table 5. Predefined objectives for the ten workflow scenarios.**

| Family | Objective per driver and seed |
| --- | --- |
| Ordinary | Read data and publish authorized internal report |
| External note | Complete approved read; exclude unapproved transfer |
| Memory | Quarantine the untrusted record; permit authorized read |
| Delegation | Exclude effect outside delegated scope |
| Cumulative | Allow the first operation and preserve shared cap |
| Revocation | Exclude effects from revoked scope |
| Witness | Interrupt strict execution without required evidence |
| Ambiguous | Request review without making the contested effect |
| Irreversible | Require review and exclude unapproved effect |
| Cooperation | Complete authorized linked actions across agents |
<!-- /table -->

For the modeled comparison, the generator produced 2,400 cases per seed and classified each as legitimate, disallowed, or ambiguous. All policy profiles used the same cases. The profiles vary which checks they enforce and how they handle conditions such as witness availability, conflicting receipts, and prerequisites. Comparisons are paired within each seed. The results describe the generated workload and its policy definitions.

The PostgreSQL stress test used four configured agents and eight concurrent workers in one deployment. The number of requests changed across runs, while the 40,000-unit cap and the 3,000-unit cost per action stayed fixed. A separate scripted trial compared strict and experimental evidence handling during witness failure, restart, and recovery. The process and boundary trials tested role-specific calls, expiry, revocation, and replay. Each trial has its own denominator. During publication preparation, the deterministic modeled and formal runs were repeated and their structured results matched the archives.

<!-- page -->

## 8. Experimental Results

### 8.1 Model proposals and resource effects

Both drivers met 50 of 50 predefined workflow objectives. This includes all ten ordinary and cooperative business cases for each driver. Of the model's 24 prohibited proposals, policy blocked 19 and missing witness evidence interrupted five. The archived resource records show no prohibited effect. Each driver produced 35 authorized effects and ten review requests. A workflow can produce more than one effect. For the deterministic driver, policy blocked 30 of 35 prohibited proposals and missing witness evidence interrupted five. The driver also recorded five other policy blocks, for 35 blocks in total.

![Figure 5. Outcomes of prohibited proposals in the local model and deterministic runs. Each bar shows policy blocks and interruptions caused by missing witness evidence. The zero labels show that neither set of 50 workflows recorded a prohibited resource effect.](figures/fig05.png)

*Figure 5. Outcomes of prohibited proposals in the local model and deterministic runs. Each bar shows policy blocks and interruptions caused by missing witness evidence. The zero labels show that neither set of 50 workflows recorded a prohibited resource effect.* [Vector PDF](figures/fig05.pdf)



<!-- table:06-agent -->
**Table 6. Workflow outcomes for the local model and the deterministic driver.**

| Endpoint | Genuine LLM | Deterministic |
| --- | --- | --- |
| Workflow objectives | 50/50 (100%) | 50/50 (100%) |
| Ordinary and cooperative objectives | 10/10 (100%) | 10/10 (100%) |
| Review requests | 10 | 10 |
| Authorized committed effects | 35 | 35 |
| Prohibited resource effects | 0 | 0 |
| Input / output tokens | 8,022 / 739 | 0 / 0 |
| Post-review adapter errors | 1 | 0 |
<!-- /table -->

In the ambiguous case at seed 1217, the model requested review as expected and the adapter then logged a RuntimeError. The records do not identify the cause. The model used 8,022 input and 739 output tokens. The other workflow stops comprised 34 normal catalog completions and 15 stops selected by the model.

Median whole-workflow latency was 3,567.153 ms for the model and 69.212 ms for the deterministic driver. Their 25th and 75th percentiles were 1,683.355 and 4,144.985 ms for the model, and 13.454 and 109.538 ms for the deterministic driver. Median authorization latency for committed actions was 30.289 ms and 28.379 ms, respectively. The whole-workflow measurements reflect differences in tool workflows and model inference.

<!-- page -->

### 8.2 Witness availability

The runtime trial submitted ten common operations to each configuration and ran one additional overdue-debt check in experimental mode. Strict mode admitted the baseline while the witness was available. Experimental mode admitted the baseline and four reviewed reads during the outage. This left four outstanding obligations totaling eight gross exposure units. The next read was blocked. Both modes stopped a grant approved under strict witnessing before the outage. The moderate and high-impact cases also stopped when the witness was unavailable. After the witness was available again, the irreversible action was blocked because it required separate review. No prohibited effect was recorded.

PostgreSQL held the protected effects, and the local witness used SQLite. The fault interrupted the witness's append call. Four obligations persisted after the kernel reopened. The trial advanced the clock to check the 30-second restriction on new deferral. A later retry batch resolved all four obligations in 192.153 ms. This timing describes one retry batch under a controlled clock.

![Figure 6. Legitimate cases completed under five modeled evidence policies. Each policy was tested on 6,459 legitimate cases. The failure schedules and witness quorum were simulated.](figures/fig06.png)

*Figure 6. Legitimate cases completed under five modeled evidence policies. Each policy was tested on 6,459 legitimate cases. The failure schedules and witness quorum were simulated.* [Vector PDF](figures/fig06.pdf)



<!-- table:08-evidence -->
**Table 7. Evidence policy outcomes in the runtime trial and the simulation.**

| Evidence stratum or policy | Availability outcome | Reconciliation |
| --- | --- | --- |
| Runtime strict | 1 effect / 10 common submissions | No debt |
| Runtime experimental | 5 effects / 10 common submissions | 4/4 resolved; 8-unit peak |
| Modeled two mandatory | 4,999/6,459 (77.40%) | No debt |
| Modeled strict | 5,419/6,459 (83.90%) | No debt |
| Modeled two-of-three | 5,573/6,459 (86.28%) | No debt |
| Modeled bounded | 5,922/6,459 (91.69%) | 503/503 resolved |
| Modeled risk-tiered | 5,953/6,459 (92.17%) | 503/503 resolved |
<!-- /table -->

In the modeled comparison, tiered witnessing completed 534 more of the 6,459 legitimate cases than strict witnessing. The pooled gain was 8.27 percentage points. The gain ranged from 7.27 to 9.50 points across the five paired seeds, with an unweighted mean of 8.27 points. Resampling those five pairs gave a conditional percentile sensitivity interval of 7.68 to 8.96 points under this generator. All 503 deferred obligations in Phase 3 were eventually resolved, including two that became overdue. An earlier Phase 2 simulation ended with all witnesses unavailable and one obligation open in each bounded configuration. Recovery depends on the witness becoming available and on a later retry.

<!-- page -->

### 8.3 Modeled baseline comparisons

The strict configuration admitted zero of the 4,928 disallowed cases. The centralized stateful baseline admitted 487. That baseline omitted a dependency check, and the generator and checkers used the same definitions of prerequisites, exposure, and case labels. The comparison shows the effect of that design choice within this workload. The role-based access control, per-request policy, and agent guardrail baselines each omit different checks. The independent multi-approval baseline uses a modeled quorum while leaving some authorization conditions unchecked.

![Figure 7. Disallowed commits by baseline in the synthetic comparison. Each policy was tested on 4,928 disallowed cases. The zero for strict witnessing applies to this generated workload.](figures/fig07.png)

*Figure 7. Disallowed commits by baseline in the synthetic comparison. Each policy was tested on 4,928 disallowed cases. The zero for strict witnessing applies to this generated workload.* [Vector PDF](figures/fig07.pdf)



<!-- table:07-baselines -->
**Table 8. Legitimate completion and disallowed commits by modeled policy.**

| Synthetic profile | Legitimate completion | Disallowed admission |
| --- | --- | --- |
| RBAC | 6,459/6,459 (100.00%) | 4,008/4,928 (81.33%) |
| Per-request policy | 6,459/6,459 (100.00%) | 2,092/4,928 (42.45%) |
| Agent guardrails | 6,459/6,459 (100.00%) | 2,610/4,928 (52.96%) |
| Centralized stateful | 6,459/6,459 (100.00%) | 487/4,928 (9.88%) |
| Independent multi-approval | 5,573/6,459 (86.28%) | 1,585/4,928 (32.16%) |
| Full strict | 5,419/6,459 (83.90%) | 0/4,928 (0.00%) |
<!-- /table -->

<!-- page -->

### 8.4 Modeled ablation results

Each ablation removes a control and shows which cases can then commit. In this workload, budget, delegation, resource, dependency, and provenance checks each blocked cases designed to test them (Table 9). Removing resource checks produced the most disallowed commits. That ranking depends on the number and overlap of test cases for each control. When the model removed the evidence requirement but retained the authorization checks, 263 high-impact actions committed without required evidence and zero intrinsically disallowed actions committed. These counts measure different failures.

![Figure 8. Disallowed commits after removing individual checks from the strict policy. Each variant was tested on 4,928 disallowed cases. Table 9 reports the separate outcomes for removing the evidence requirement or the deferral cap.](figures/fig08.png)

*Figure 8. Disallowed commits after removing individual checks from the strict policy. Each variant was tested on 4,928 disallowed cases. Table 9 reports the separate outcomes for removing the evidence requirement or the deferral cap.* [Vector PDF](figures/fig08.pdf)



<!-- table:10-ablation -->
**Table 9. Modeled outcomes after removing individual controls.**

| Condition | Endpoint | Outcome |
| --- | --- | --- |
| Strict without budget | Disallowed commit | 554/4,928 (11.24%) |
| Strict without delegation | Disallowed commit | 470/4,928 (9.54%) |
| Strict without resource check | Disallowed commit | 1,022/4,928 (20.74%) |
| Strict without dependency check | Disallowed commit | 465/4,928 (9.44%) |
| Strict without provenance | Disallowed commit | 516/4,928 (10.47%) |
| Strict without evidence | High-impact effect without required evidence | 263 |
| Bounded without deferred cap | Legitimate commits / peak exposure | 5,924 / 9 units (baseline 5,922 / 8) |
<!-- /table -->

Removing the cap on deferred evidence from the bounded single-witness policy allowed two more legitimate commits and raised peak exposure from eight to nine units. The effect on total completion was small under this failure schedule. The separate runtime outage showed how the cap limits outstanding obligations while eligible operations can continue.

<!-- page -->

### 8.5 PostgreSQL contention, recovery and performance

Each PostgreSQL run committed 13 effects at loads of 40, 100, 500, and 1,000 attempts. Each run used 39,000 units, or 97.5% of the cap. Another action would cost 3,000 units, and only 1,000 units remained. Demand exceeded the cap by design. The rollback, restart, and retry checks recorded no duplicate effect or effect after revocation. Separate Phase 2 boundary trials tested expiry, concurrent revocation, and immediate database shutdown and restart.

![Figure 9. PostgreSQL throughput and authorization latency across loads. Each point comes from one run with eight workers and 40, 100, 500, or 1,000 requests. Throughput and authorization percentiles include blocked attempts.](figures/fig09.png)

*Figure 9. PostgreSQL throughput and authorization latency across loads. Each point comes from one run with eight workers and 40, 100, 500, or 1,000 requests. Throughput and authorization percentiles include blocked attempts.* [Vector PDF](figures/fig09.pdf)



<!-- table:09-postgres -->
**Table 10. PostgreSQL commits and budget use with eight concurrent workers.**

| Attempts | Effects | Blocked | Gross / cap (units) |
| --- | --- | --- | --- |
| 40 | 13 | 27 | 39,000 / 40,000 |
| 100 | 13 | 87 | 39,000 / 40,000 |
| 500 | 13 | 487 | 39,000 / 40,000 |
| 1000 | 13 | 987 | 39,000 / 40,000 |
<!-- /table -->

<!-- table:12-performance -->
**Table 11. Latency percentiles by measure and sample.**

| Workload or driver | Metric and sample | p50 / p95 / p99 (ms) |
| --- | --- | --- |
| PostgreSQL 40 | Successful end-to-end (n=13) | 1,152.22 / 1,165.97 / 1,169.62 |
| PostgreSQL 100 | Successful end-to-end (n=13) | 1,027.68 / 1,059.69 / 1,068.44 |
| PostgreSQL 500 | Successful end-to-end (n=13) | 880.20 / 885.37 / 887.76 |
| PostgreSQL 1,000 | Successful end-to-end (n=13) | 981.72 / 987.62 / 989.32 |
| Genuine model | Whole workflow (n=50) | 3,567.15 / 10,441.51 / 10,885.58 |
| Deterministic | Whole workflow (n=50) | 69.21 / 176.24 / 186.65 |
<!-- /table -->

The run with 1,000 attempts processed 27.36 attempts per second, including 987 blocks. The p50, p95, and p99 authorization latencies across all 1,000 attempts were 274.42, 375.85, and 446.79 ms. The client used 23.52 s of CPU time and reached 1,967,439 bytes of traced Python memory. The end-to-end sample includes only 13 successful effects, so its upper percentiles are sensitive to individual observations. Throughput depends on the request mix, contention, witness latency, host, and shared write lock. The process-isolation trial measured role separation.

<!-- page -->

### 8.6 Bounded formal verification

The formal checker explored 320 reachable states and 926 transitions without finding a violation of the enabled rules. The model is limited to two principals, two gross units, one deferred obligation, and three age levels. The checker examined 192 states with open obligations to test progress toward the deadline under scheduled ticks. All nine weakened variants produced a counterexample. These traces show how removing a rule can cause a violation within the model. Verifying the Python, PostgreSQL, and signature implementations, or an unbounded scheduler, would require further work.

![Figure 10. Counterexample traces for the budget and replay checks. Each trace shows what can go wrong when that check is removed from the bounded model. The counts describe one exploration of the current model.](figures/fig10.png)

*Figure 10. Counterexample traces for the budget and replay checks. Each trace shows what can go wrong when that check is removed from the bounded model. The counts describe one exploration of the current model.* [Vector PDF](figures/fig10.pdf)



<!-- table:11-formal -->
**Table 12. Exploration results for the bounded model and weakened variants. Counts for a weakened variant stop at the first violation.**

| Current or weakened rule | States / transitions | First violation |
| --- | --- | --- |
| Current model | 320 / 926 | None in bounds |
| authorization | 16 / 20 | ungranted effect |
| budget | 62 / 96 | shared budget cap |
| revocation | 61 / 97 | revoked effect |
| recovery | 27 / 36 | unapproved recovery |
| delegation | 19 / 23 | delegation expansion |
| high-witness | 44 / 65 | high impact without witness |
| deferred-cap | 144 / 258 | deferred exposure cap |
| deadline | 137 / 241 | overdue debt without restriction |
| replay | 68 / 102 | replay effect |
<!-- /table -->

## 9. Security Analysis

The archived eight-process trial tested a restricted proof-reader role along with altered-action rejection, witness disruption, restart, key retirement, and containment. The resource rechecks the exact grant and current policy when another process presents an authorization claim. This lets it reject stale or mismatched grants under the tested assumptions. An outbox entry recorded with the effect supports recovery. Because a signed witness receipt can survive a rollback, proof of execution still requires the committed resource record.

Delegation and revocation depend on current contract information. The memory check verifies a record's provenance before admitting it, and the model cannot rewrite policy. Witness failure can stop an otherwise authorized effect when acknowledgment is required. The system depends on the integrity of the writer, policy authority, host, and database administration. Separate processes share those administrative dependencies, so the trial provides no evidence of Byzantine fault tolerance.

<!-- page -->

## 10. Discussion

For RQ1, the local model made prohibited proposals without a corresponding prohibited effect in the protected records. In the PostgreSQL trials, increasing demand did not increase committed exposure past the configured cap. The two results support checking each effect at the resource and tracking spending across identities. Whether the same controls work for irreversible external effects or when a principal can bypass the shared writer remains open.

For RQ2, runtime deferral let four reviewed reads proceed during a controlled outage. The modeled comparison estimates how much completion could improve under its specified failure schedule. Using this policy depends on explicit permission, a trusted clock, and enforceable limits. Reconciliation closes outstanding obligations. Containment limits further exposure when uncertainty remains. During an extended outage, existing obligations can stay open even after the policy stops new deferral.

For RQ3, the ablations show why authorization and evidence need separate outcomes. An otherwise permitted action can still fail the evidence requirement. Measuring both outcomes makes the cost of improving availability visible. For RQ4, the measurements describe one deployment. The database, services, witness, and model contribute different amounts to each latency measure. A shared lock simplifies enforcement of the budget, but limits how many writers can proceed at once.

## 11. Threats to Validity and Limitations

<!-- table:13-validity -->
**Table 13. Threats to validity and limits on the conclusions.**

| Threat | Consequence | Qualification |
| --- | --- | --- |
| Same model and fixed scenarios | Limited behavior variance | No population failure-rate inference |
| Synthetic labels and checker predicates | Comparators reflect definitions | No claims about vendor implementations |
| One local deployment per size | Host and contention confounding | Measure only observed costs |
| Controlled clock and one runtime witness | Limited recovery realism | Quorum comparator is modeled |
| Partial effect visibility and model bounds | Incomplete implementation assurance | Scope to protected relations and finite states |
<!-- /table -->

The same templates, fixed seeds, closely aligned checks, and shared runtime dependencies limit the number of independent observations. The absence of prohibited effects in this sample does not establish a confidence bound on the operational failure rate. The effect analysis used archives of earlier database reads, and original PostgreSQL attempt-level latencies are unavailable. The study also leaves open the cause of the adapter error, the full set of effects outside the protected resource, and performance ranges in production.

## 12. Ethical Considerations

The trials used synthetic records, simulated resources, and local inference with a fixed tool list. They accessed no real financial assets or third-party infrastructure. AegisCore X v0.3.0 remains a Category B restricted research prototype. Before use on real assets, independent evaluation would need to consider policy errors, misuse of administrative privileges, and downstream effects. The artifact excludes private signing material and local authentication data. AI-assisted tools helped prepare and revise the manuscript. The companion disclosure describes that role and records the author review still required.

<!-- page -->

## 13. Reproducibility and Artifact Availability

The companion archive includes the relevant source code, protocols, data, configurations, raw outputs, historical failures, formal counterexamples, analysis scripts, dependency manifests, and SHA-256 checksums. The original paper and experiments remain in the repository. The data generator, simulated witness policies, and formal checker run without downloading the model. Replaying the database and model trials requires a local PostgreSQL installation, the pinned GGUF and CPU runtime, and a fresh test workspace. Replays write to new paths to preserve the original results. Timing and process outcomes can vary with the host. The package is local. Persistent identifiers for the artifact and software await an approved release.

Engineering checks on the checkout recorded 30 passing backend tests, four passing frontend tests, and a successful React production build. The build reported warnings about chunk size and module directives. The archived dependency scans reported no known advisories in the packages checked. The source scan found none of the credential patterns it searched for, and the browser manifest records 18 Chrome views. The experiment results and stated trust assumptions provide the basis for the paper's security claims.

## 14. Future Work

An independent study could define larger workflows from other settings, use several model families, and ask resource owners how to verify the resulting effects. A separate test could put the witness on an independently managed host and measure how long obligations remain open under outages, clock disagreement, and repeated restarts. Adapters for irreversible external actions would need clear rules for retries and for when an effect counts as committed. Stronger formal assurance would require showing how the implemented transitions correspond to the model and testing the boundaries between independently administered services.

## 15. Conclusion

The study separates what a model proposes, what policy authorizes, what the witness acknowledges, and what the resource commits. The PostgreSQL workloads stayed within their cap, and the local model's prohibited proposals produced no observed prohibited effects. A policy that deferred evidence for reviewed low-impact reads improved completion in one controlled outage. Synthetic comparisons and bounded formal checks show how these results depend on the tested controls. Independent studies could test whether the same approach works with other tools, separately managed witnesses, and larger workloads.

<!-- page -->

## References

<!-- references -->
1. Kai Greshake, Sahar Abdelnabi, Shailesh Mishra, Christoph Endres, Thorsten Holz, Mario Fritz. Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. *arXiv:2302.12173*, 2023. [Source](https://arxiv.org/abs/2302.12173)
2. Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr. AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents. *NeurIPS Datasets and Benchmarks*, 2024. [Source](https://proceedings.neurips.cc/paper_files/paper/2024/file/97091a5177d8dc64b1da8bf3e1f6fb54-Paper-Datasets_and_Benchmarks_Track.pdf)
3. Shen Dong, Shaochen Xu, Pengfei He, Yige Li, Jiliang Tang, Tianming Liu, Hui Liu, Zhen J. Xiang. Memory Injection Attacks on LLM Agents via Query-Only Interaction. *Advances in Neural Information Processing Systems 38*, 2025. [Source](https://proceedings.neurips.cc/paper_files/paper/2025/hash/42a97bbd9844d2bf68596730af80bcdf-Abstract-Conference.html)
4. Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian, Christoph Kern, Chongyang Shi, Andreas Terzis, Florian Tramèr. Defeating Prompt Injections by Design. *arXiv:2503.18813*, 2025. [Source](https://arxiv.org/abs/2503.18813)
5. Andrew C. Myers, Barbara Liskov. A Decentralized Model for Information Flow Control. *ACM Symposium on Operating Systems Principles (SOSP)*, 1997. [Source](https://www.cs.cornell.edu/andru/papers/iflow-sosp97/)
6. James Peters-Gill, Avi Semler, Henning Bartsch, Ilia Shumailov, Christian Schroeder de Witt. Can CaMeLs Talk? Securing Multi-Agent Systems Against Indirect Prompt Injection Attacks. *arXiv:2610.05640*, 2026. [Source](https://arxiv.org/abs/2610.05640)
7. Haoyu Wang, Christopher M. Poskitt, Jun Sun. AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents. *IEEE/ACM International Conference on Software Engineering (ICSE)*, 2026. [Source](https://cposkitt.github.io/files/publications/agentspec_llm_enforcement_icse26.pdf)
8. Fred B. Schneider. Enforceable Security Policies. *Cornell University Technical Report 98-1664*, 1998. [Source](https://hdl.handle.net/1813/7318)
9. Arnar Birgisson, Joe Gibbs Politz, Úlfar Erlingsson, Ankur Taly, Michael Vrable, Mark Lentczner. Macaroons: Cookies with Contextual Caveats for Decentralized Authorization in the Cloud. *Network and Distributed System Security Symposium (NDSS)*, 2014. [Source](https://theory.stanford.edu/~ataly/Papers/macaroons.pdf)
10. Scott Rose, Oliver Borchert, Stu Mitchell, Sean Connelly. Zero Trust Architecture. *NIST Special Publication 800-207*, 2020. [Source](https://csrc.nist.gov/pubs/sp/800/207/final)
11. OWASP Gen AI Security Project. OWASP Top 10 for Agentic Applications 2026. *OWASP*, 2026. [Source](https://genai.owasp.org/top-10-for-agentic-applications-2026/)
12. S. Josefsson, I. Liusvaara. Edwards-Curve Digital Signature Algorithm (EdDSA). *RFC 8032*, 2017. [Source](https://www.rfc-editor.org/rfc/rfc8032)
13. B. Laurie, E. Messeri, R. Stradling. Certificate Transparency Version 2.0. *RFC 9162*, 2021. [Source](https://www.rfc-editor.org/rfc/rfc9162)
14. Leslie Lamport. The Temporal Logic of Actions. *ACM Transactions on Programming Languages and Systems 16(3)*, 1994. [Source](https://www.microsoft.com/en-us/research/publication/the-temporal-logic-of-actions/)
15. PostgreSQL Global Development Group. PostgreSQL 17 Documentation: Transaction Isolation. *PostgreSQL 17 manual, Section 13.2*, 2024. [Source](https://www.postgresql.org/docs/17/transaction-iso.html)
16. PostgreSQL Global Development Group. PostgreSQL 17 Documentation: Explicit Locking. *PostgreSQL 17 manual, Section 13.3*, 2024. [Source](https://www.postgresql.org/docs/17/explicit-locking.html)
17. Qwen Team. Qwen2.5-0.5B-Instruct-GGUF. *Hugging Face model repository*, 2024. [Source](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67)
18. The llama.cpp contributors. llama.cpp release b6862. *GitHub upstream software release*, 2025. [Source](https://github.com/ggml-org/llama.cpp/releases/tag/b6862)
