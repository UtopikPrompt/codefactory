# Code Factory V1 Implementation Plan

## Status and authority

**Status: DRAFT / PROPOSED / NOT IMPLEMENTATION APPROVAL.** Code Factory is
not implemented. This is the single authoritative V1 delivery and
implementation plan; no companion phase plan is required.

The source hierarchy is:

1. [Thinktanks](../../thinktanks/README.md) are the source of truth for ADR
   derivation. They contain accepted directions as well as open and proposed
   material.
2. [ADRs](../../ADR/README.md) are the source of truth for accepted
   architecture in this plan.
3. This plan translates that accepted architecture into delivery detail and
   records unresolved dependencies. It is not evidence for architecture.

Conflicts about accepted architecture resolve to the relevant ADR. Questions
that an ADR does not settle retain the status of their originating thinktank.
Business needs, C4 views, mockups, this plan, and the
[Prior Feature Assessment](../../thinktanks/prior-feature-assessment/README.md)
cannot promote open or proposed material into accepted architecture.

Labels in this plan have these meanings:

| Label | Meaning |
| --- | --- |
| **ACCEPTED ARCHITECTURE** | Explicitly accepted within the stated scope of an ADR. It is not implementation approval. |
| **DERIVED PLAN DETAIL** | A proposed way to implement accepted architecture. It requires phase approval. |
| **PROPOSED** | A delivery choice with no complete accepted-architecture basis. |
| **OPEN DEPENDENCY** | A missing decision or measurable contract that blocks dependent implementation. |
| **IMPLEMENTATION APPROVED** | Explicit authorization for a bounded work package under the gate below. No V1 implementation currently has this status. |

## Goal

Deliver one traceable, production-ready V1 from an issue explicitly marked
`Ready` through coordinated planning, Preflight, isolated execution, Quality,
PR publication, revision-bound human feedback, and operational control. The
target includes the product implementation and the production engineering
needed to build, test, deploy, operate, secure, recover, support, and release
it. This is not a plan for a disposable proof of concept.

For each delivered result, the system must preserve the source revision,
accepted plan, run inputs, patch, actual check evidence, verdicts, publication
confirmation, and any authorized follow-up.

## Non-goals

V1 implementation must not:

- infer, grant, or renew `Ready`;
- let orchestration, model output, or a portal action substitute for a gate
  verdict;
- execute outside the accepted plan or publish without a matching integrated
  Quality pass;
- automate merge or issue closure;
- give execution workers issue-provider, model-provider, gateway, or PR
  credentials;
- permit agents to select arbitrary inference providers, endpoints, or models;
- implement additional issue or inference providers as accepted V1 scope merely
  because they appear in thinktank exploration;
- promote Prior Feature Assessment, mockup, or bounded-evolution proposals;
- choose unresolved schemas, topologies, numeric limits, retention periods,
  recovery objectives, quotas, or SLO values without a recorded decision; or
- treat approval of this plan as authorization to write production code. A
  bounded work package still requires the execution gate below.

## Accepted architecture baseline

The following baseline is the only architecture this plan treats as accepted:

- [ADR-0001](../../ADR/0001-ready-intake-and-revocation.md): GitHub Projects
  `Ready` is the V1 eligibility signal; authoritative GraphQL reconciliation
  may be accelerated, not replaced, by a verified webhook. One issue retains
  one parent task. Leaving `Ready` quiesces work.
- [ADR-0002](../../ADR/0002-coordinated-domain-planning.md): an orchestrator
  coordinates specialist domain plans, then assembles a coherent plan for
  Preflight. Coordination does not grant gate authority.
- [ADR-0003](../../ADR/0003-gate-sequencing.md): Preflight precedes matching
  execution, and Quality precedes publication. Verdicts bind to the relevant
  exact revisions.
- [ADR-0004](../../ADR/0004-workflow-runtime.md): LangGraph executes agents and
  graphs; Temporal on Kubernetes is the durable workflow control plane.
- [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md): PostgreSQL holds
  structured state and evidence metadata; S3-compatible object storage holds
  large artifacts linked by stable references and hashes. Evidence and audit
  retention policies are separate; storage is encrypted and backed up, with
  tenant scope in APIs and object keys.
- [ADR-0006](../../ADR/0006-isolated-execution-attempts.md): each accepted
  attempt uses an ephemeral Kubernetes Job with Kata Containers, an
  attempt-scoped workspace, no worker credentials, default-deny egress,
  non-root execution, bounded resources, and cleanup.
- [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md): V1
  inference uses one or more locally hosted llama.cpp API endpoints through a
  Model Gateway. Agent types bind to operator-activated versioned profiles;
  each run pins its profile mapping. Additional external inference providers
  and silent cross-provider fallback are not V1 selections.
- [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md): the
  identity boundary is provider-neutral; GitHub OAuth is the V1 sign-in
  adapter, while Code Factory owns authorization. Platform Administrator and
  Model Profile Operator have the stated limited authorities and all role and
  profile mutations are audited.
- [ADR-0009](../../ADR/0009-repository-publication-and-human-review.md):
  publication uses a provider-neutral repository/PR adapter, GitHub is the
  preferred first adapter for a GitHub-hosted target, only integrated Quality
  may authorize PR publication, and humans retain merge and closure authority.
- [ADR-0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md):
  versioned agent-graph definitions remain separate from versioned model
  profiles and their endpoint/model assignments.

## V1 outcome and scope boundary

**DERIVED PLAN DETAIL / PROPOSED:** Given an issue observed in GitHub Projects
as `Ready`, the V1 target is a reviewable and validated patch published to its
configured repository, with traceable human feedback and authorized follow-up.

The accepted V1 issue-intake choice is GitHub Projects. GitHub is the preferred
first repository adapter for GitHub-hosted targets, but the actual repository
binding remains configuration and open decisions. Jira, Azure DevOps, Linear,
and other issue adapters are not V1 commitments in the current ADR set.

The accepted V1 inference choice is local llama.cpp through the Model Gateway.
Phase 1 establishes provider-neutral contracts and llama.cpp conformance
requirements; Phase 3 is the phase that implements the accepted llama.cpp
integration and exercises run-pinned profile resolution. Phase 1 must not be
phrased as building or operating a live Model Gateway. Production endpoint,
capacity, resilience, and deployment details remain open and block live
production use.

### V1 milestones

Production delivery has two distinct milestones:

1. **V1 functional completion (the MVP milestone)** demonstrates the accepted
   workflow in a controlled environment. It is an implementation milestone,
   not production or go-live approval.
2. **V1 production readiness** additionally demonstrates secure deployment and
   operations, CI/CD, tested recovery, accepted service objectives, capacity,
   governance, support ownership, release/rollback, runbooks, and go-live
   evidence. All Phase 6 production-readiness checks must pass before
   production use.

Work may be staged, but earlier-phase deliverables must be designed toward the
production target rather than leaving a disposable prototype for replacement.

## Flat execution plan

The authoritative ordered checklist is maintained in the
[flat implementation plan](flat-implementation-plan.md).

The source-cited [V1 authority baseline](authority-baseline.md) maps ADRs
0001–0010 to their thinktank sources, scope limits, and candidate checklist
work. It is documentation only and does not approve implementation.

## Terms

- **Parent task:** The one Code Factory task associated with one source issue.
  Retries and rework produce revisions or iterations, not duplicate parents.
- **Plan revision:** An immutable scope, owner, dependency, contract, and
  acceptance-criteria record submitted to Preflight.
- **Preflight:** The independent decision whether one exact plan revision may
  execute.
- **Quality:** The independent decision whether one exact patch and evidence
  set satisfies the accepted plan.
- **Retry:** Repetition of an explicitly eligible infrastructure/activity
  failure after reconciliation and within a durable budget.
- **Rework:** A plan or patch change caused by a gate or authorized human
  feedback. It is not an infrastructure retry.
- **Unknown:** An external outcome that cannot yet be confirmed. It must be
  reconciled or blocked, never recorded as success.

## Single execution gate and approval model

**DERIVED PLAN DETAIL / PROPOSED:** The same gate applies to every phase and
work package. This plan is not seven separate approvals and does not authorize
implementation by itself.

1. **Propose a bounded work package.** Identify its phase, accepted ADR
   sources, deliverables, exclusions, dependencies, and affected security,
   data, and operations boundaries.
2. **Disposition every dependency.** Each dependency is `ACCEPTED`,
   `PROPOSED`, `OPEN`, or `DEFERRED`. Any open item required by the work
   package is a hard `BLOCKED` condition. A proposal has no implicit approval.
3. **Approve the bounded implementation.** A named human authority explicitly
   records scope, owner, revision, entry criteria, rollback, required evidence,
   and the exact status `IMPLEMENTATION APPROVED`.
4. **Implement and validate only that scope.** Evidence must identify
   immutable inputs, tests, known limitations, and every acceptance criterion.
5. **Exit or block.** The phase is `SATISFIED` only when all exit evidence
   passes. Missing evidence, a scope change, or an unresolved dependency makes
   it `BLOCKED`; no test-only or code-only shortcut is sufficient.

There is no automatic transition from one phase to the next. Phase approval
never authorizes a later phase. Later work uses this same gate and this
authoritative plan; it does not require a redundant phase-specific plan unless
the scope materially changes, in which case the plan must be revised.

## Cross-cutting records and boundaries

### Logical records

The following are **DERIVED PLAN DETAIL / OPEN DEPENDENCY**. Exact schemas,
ownership, serialization, and compatibility rules block use where they affect
an implementation:

| Record | Required meaning |
| --- | --- |
| Issue snapshot | Provider/project/issue identity, observed `Ready`, immutable source revision, and the fields needed to plan and trace. |
| Issue event | Normalized changed subject and revision plus available provider delivery identity; it triggers reconciliation, not authority. |
| Parent task | One parent per issue, pinned snapshot, iteration/state, plan/patch/PR references, run profile mapping, budgets, and blocker. |
| Domain work item | Parent, iteration, stable key, owner, dependencies, criteria, state, output, evidence, and verdict references. |
| Plan revision | Exact source snapshot, target/base, scope, constraints, owners, dependencies, shared contracts, and criteria. |
| Gate verdict | Gate, exact inputs, evaluator and policy versions, result, rationale, and findings; Quality also binds patch and evidence. |
| Execution evidence | Work-item/integration scope, attempt, pinned inputs, patch if produced, and actual `PASS`, `FAIL`, `NOT_RUN`, or `ERROR` checks. |
| Inference record | Request key, agent type, purpose, pinned profile version, resolved endpoint/deployment/model when known, usage when known, and explicit outcome. |
| Publication record | Task, destination, requested patch, matching Quality verdict, external reference, and provider-confirmed published revision. |
| Review feedback | PR/comment and reviewed-patch revisions, context, disposition, rationale, and authorized follow-up. |
| Policy/profile change | Prior/new version, evidence, authority, affected scope, effective time, outcome, and rollback reference. |

Structured records belong in PostgreSQL; large evidence belongs in compatible
object storage linked by stable references and hashes. A reference or digest is
not evidence that bytes exist or that an operation was authorized. Mutable
`latest` aliases are invalid gate or replay inputs.

### Logical interfaces

These are **DERIVED PLAN DETAIL / PROPOSED**, not settled services or method
signatures:

| Interface | Authority and constraints |
| --- | --- |
| Issue Gateway | List eligible source observations, read an exact revision, and normalize change. It cannot grant `Ready` or silently substitute latest for unavailable history. |
| Workflow coordinator | Reconcile observations, coordinate planning, and persist transitions. It cannot issue a gate verdict or accept arbitrary direct execution. |
| Gate Provider | Evaluate exact Preflight or Quality inputs. It cannot edit, execute, publish, or advance state; failure and unknown are non-pass. |
| Model Gateway | Resolve a run-pinned approved profile to a configured llama.cpp endpoint, own backend credentials, and return correlated normalized outcomes. It cannot choose arbitrary models/providers, alter state, issue verdicts, or publish. |
| Workspace port | Resolve a base, prepare a bounded workspace, capture evidence, integrate validated outputs, and release it. It cannot widen scope or publish. |
| Repository/PR adapter | Publish with idempotency and expected-revision protection, read state/feedback, and reconcile ambiguous writes. It cannot merge or close. |
| Identity/Management API | Map external authentication to internal principals, authorize role/profile operations, and audit them. It cannot infer permissions from provider claims. |

### Security, data, and operations baseline

Every phase inherits these boundaries:

- isolate issue, model, workspace, and publication credentials;
- keep secrets, credentials, prompt bodies, and sensitive issue/repository data
  out of general logs and correlation fields;
- deny cross-tenant or ambiguous scope by default in APIs and storage keys;
- reconcile ambiguous external writes before retry; if no safe reconciliation
  exists, block;
- persist retry eligibility and budgets across restarts;
- separate retryable infrastructure failure from application rework;
- retain gate, plan, evidence, profile, and patch revisions without rewriting
  history;
- make rollback versioned and auditable without deleting evidence or widening
  permissions; and
- require API enforcement for portal operations; the UI is not a security
  boundary.

Exact threat model, data classification, key management, retention periods,
backup/RPO/RTO, runtime limits, incident policy, SLOs, quotas, and costs remain
**OPEN DEPENDENCIES**.

## Production-readiness workstream

The following requirements apply throughout delivery. They are **DERIVED PLAN
DETAIL / BLOCKING PROPOSALS** unless a cited ADR accepts a narrower direction.
They require accepted ADR or proposal decisions before dependent production
work is authorized.

### Implementation and test strategy

- Deliver production code, schemas and migrations, provider adapters, APIs,
  controllers, deployment assets, and operator surfaces through approved work
  packages; mockups and demonstrations are not product substitutes.
- Maintain unit, contract, integration, deterministic end-to-end, security,
  failure-injection, concurrency, recovery, performance, upgrade, and rollback
  tests. Each result must identify tested source/configuration revisions and
  environment.
- Separate deterministic contract assertions from variable live-model output;
  model prose variability is not an orchestration pass.
- Test GitHub outage and lag, duplicate events, revocation, stale revisions,
  concurrent PR writes, unknown outcomes, restarts, Temporal recovery,
  interrupted attempts, llama.cpp unavailability, profile changes, storage
  failure, quota exhaustion, and tenant-boundary attacks.

### CI/CD, supply chain, and configuration

- Define CI/CD for pull-request checks, artifact creation, trusted provenance,
  immutable versioning, promotion, migration, deployment, verification, and
  rollback. Platform, registry, signing, and approval choices require
  accepted decisions.
- Pin and inventory dependencies, base/tool images, agent definitions, tool
  bundles, and model profiles. Define vulnerability and license scanning,
  exception handling, patch SLAs, provenance, and update ownership.
- Keep secrets out of source, images, logs, and build output. Select secret
  management, rotation, least-privilege identities, encrypted configuration,
  and emergency revocation. Issue, inference, workspace, and publication
  credentials must remain separate.
- Deploy from reviewed infrastructure/configuration changes with environment
  separation, drift detection, admission policy, and an auditable source-to-
  artifact-to-deployment chain.

### Reliability, observability, and capacity

- Select SLIs, SLOs, alert thresholds and windows, paging severity, on-call
  ownership, escalation, and error-budget policy only through recorded
  decisions. Alerts must retain safe authoritative identifiers, not secrets or
  sensitive payloads.
- Exercise process, pod, node, Temporal, database, object-storage, Kubernetes,
  network, and llama.cpp disruption. Restart and retry must preserve budgets,
  idempotency, exact revisions, evidence, and pinned profiles.
- Establish backup, encryption, restore verification, and recovery procedures
  for PostgreSQL and object storage. Accepted RPO, RTO, retention, deletion,
  integrity, and disaster-recovery exercises block production.
- Model and test capacity for intake, planning, concurrent workflows and
  attempts, Temporal activities, database/evidence volume, inference
  concurrency, PR operations, and tenants. Validate saturation, fairness,
  backpressure, quota, and cost controls against accepted targets.
- Publish runbooks for dependency outage, degraded inference, retry
  exhaustion, revocation, unknown publication, evidence corruption, credential
  exposure, restore, migration failure, rollback, and security incidents.

### Security, tenancy, and ownership

- Complete a threat model covering providers, prompts/output, supply chain,
  Kubernetes/Kata boundaries, egress, secrets, storage, portal, tenants,
  privilege transitions, evidence integrity, and insider misuse. Security
  review and adversarial testing are required before go-live.
- Enforce tenant scope at identity, API, workflow, query, storage-key,
  observability, support, backup/restore, and export boundaries. Select quota,
  fairness, cost attribution, abuse control, and administrative override
  policy.
- Assign accountable owners for product, security, privacy/data, platform,
  infrastructure, provider integrations, inference, on-call, release, and
  business go/no-go. Named operational ownership is a go-live criterion,
  independent of technical permission.

### Release and documentation

- Support repeatable environment provisioning, accepted upgrade availability,
  schema migration/rollback, artifact promotion, staged exposure, smoke tests,
  rollback criteria, and post-deployment verification.
- Define release notes, compatibility, support, deprecation, emergency rollback,
  break-glass, and residual-risk policy. Rollback cannot destroy evidence,
  rewrite history, or revive revoked credentials.
- Deliver user, operator, administrator, security, incident, API, deployment,
  backup/recovery, upgrade, troubleshooting, and provider configuration
  documentation. Documentation must match the shipped revision and have owners.

## Phase 0 — Decisions and baseline

**Production target:** These decisions are the entry baseline for a supported
production system, not merely for prototype contracts.

### Purpose and dependencies

Establish a dependency and authority baseline before any production coding.
This phase has no predecessor, but every later work package depends on its
decision inventory.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. A source-cited baseline mapping each accepted ADR decision to scope,
   limitations, and candidate work package.
2. A decision register for each required plan contract with owner, source,
   state, blocker, evidence method, and superseding revision.
3. Approved first-phase schemas and compatibility policy only where necessary
   for Phase 1, including canonical identities, revision references, and
   failure outcomes.
4. A phase-by-phase authority and credential matrix, threat-model outline, and
   data-classification/redaction boundary.
5. Explicit dispositions for repository target binding, issue snapshot,
   domain ownership, gate inputs/evaluators, runtime configuration, profile
   contents/assignments, retry classes, provider concurrency, roles, operations,
   retention, and recovery dependencies.
6. A release evidence inventory defining what can pass with deterministic
   doubles versus what requires a controlled integration environment.
7. A production decision backlog and ownership map covering CI/CD, deployment,
   secrets, observability, SLOs, backup/recovery, disaster behavior, tenant
   quota/cost, capacity, threat modeling, supply chain, support,
   release/rollback, documentation, and go-live authority.
8. A test strategy spanning unit through disaster and release validation, with
   evidence, environment, and ownership defined.

### Acceptance checks

- Every proposed requirement has an ADR citation or an explicit open/proposed
  label and originating thinktank reference.
- Every dependency required by Phase 1 is accepted or safely deferred with
  proof that Phase 1 does not depend on it.
- No provider, schema, numeric limit, role permission, or topology is inferred
  from a thinktank proposal.
- The initial execution authorization request is bounded to Phase 1.

### Security, data, and operations boundaries

Phase 0 selects no production secrets or endpoints. It defines how secrets will
be separated, which data classes require redaction, and who owns incident and
recovery decisions. It also records which audit and evidence policies remain
distinct.

### Phase exit

Exit only when the Phase 1 dependency set is decision-complete, production
blockers have named owners, and its work package receives explicit
`IMPLEMENTATION APPROVED`. Otherwise Phase 1 remains `BLOCKED`.

### Unresolved ADR dependencies

All limitations listed in ADRs 0001–0010 remain visible; Phase 0 closes only
the subset needed for the bounded Phase 1 work package.

## Phase 1 — Contracts and trust foundations

### Purpose and dependencies

Create the smallest versioned, deterministic, testable contract and authority
baseline without implementing the end-to-end product. Entry depends on Phase 0
approval and an accepted Phase 1 work package.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. Versioned logical contracts and failure taxonomy for the Issue Gateway,
   coordinator, Gate Provider, Model Gateway, workspace port, repository/PR
   adapter, identity/management boundary, and persistence records.
2. Canonical contract fixtures for source snapshots, tasks, plans, verdicts,
   work outputs/evidence, pinned profiles, publication, feedback, and policy or
   role/profile changes.
3. An authority and credential-boundary matrix proving that no component
   inherits another component's permission.
4. Deterministic contract checks for stale revision, duplicate delivery,
   idempotency, unknown external outcome, authorization denial, exact-input
   matching, and profile pinning.
5. A provider-neutral Model Gateway contract plus llama.cpp conformance
   requirements: local endpoint/deployment/model resolution, normalized
   outcomes, no silent provider fallback, and run-pinned profile references.
   This phase does not deliver or configure a live llama.cpp backend.
6. Safe observability field conventions limited to identifiers, versions,
   state, outcome, budgets, and diagnostics that exclude secrets and sensitive
   payloads.
7. Source traceability for every accepted, proposed, and open contract.
8. A completion record listing decisions satisfied, blocked or deferred items,
   tests, limitations, rollback, and later authorization requests.
9. A test-harness and CI contract for deterministic checks, fixture provenance,
   compatibility, machine-readable evidence, and documentation validation.
   Concrete CI, artifact, signing, and supply-chain choices remain blocking
   decisions where their work is required.

Package and service paths are not settled. Contract documentation and fixtures
may be placed only in paths chosen and versioned by the approved work package.

### Acceptance checks

- Older source/plan/patch/profile references return a typed stale-revision
  result; the contract never silently substitutes a newer input.
- Duplicate delivery or repeated command execution preserves one authoritative
  operation through idempotency and records reconciliation.
- Caller-supplied gate, publication, or direct-execution authority is rejected.
- Retry and resume return the same run-pinned profile mapping; profile changes
  affect only new runs.
- Unknown external operations remain `FAILURE` or `UNKNOWN`, not success.
- Publication denies a Quality verdict bound to a different plan, patch,
  policy, or evidence revision.
- Privileged role/profile operations by an unapproved principal return an
  auditable denial.
- Conflicting, missing, or cross-tenant scope is denied; no default tenant is
  inferred.
- Required check results distinguish `PASS`, `FAIL`, `NOT_RUN`, and `ERROR`;
  absent, errored, or unrun checks cannot satisfy a pass.
- Contract behavior is deterministic; live provider/model variability may be
  supplementary evidence only.

### Security, data, and operations boundaries

Phase 1 creates a trust model and adversarial fixtures, not a deployed security
claim. Execution, issue, model, and publication credentials remain separate and
are never represented as contract evidence. Rollback selects an earlier
immutable contract version or disables an unused activation; it never rewrites
history or deletes evidence.

### Phase exit

Exit when all Phase 1 deliverables and checks pass and no dependent Phase 1
item is open. A later phase may begin only through a new invocation of the
single approval gate.

### Unresolved ADR dependencies

Snapshot and event schemas; record ownership; module/API topology; exact gate
inputs and evaluator behavior; role matrix/bootstrap; profile schema and
assignment; repository binding; RuntimeClass/limits; and retention/recovery
remain open unless explicitly accepted in Phase 0 for a bounded contract.

## Phase 2 — Intake and domain planning

### Purpose and dependencies

Implement GitHub Projects intake, source revision handling, revocation, and
coordinated domain planning. Entry depends on Phase 1 contract approval and
accepted schemas for intake, task, and plan records.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. Authoritative GraphQL polling, with a verified webhook allowed only as a
   discovery accelerator.
2. One-parent-task creation/resumption, immutable snapshots, duplicate
   observation handling, exact source revision reads, and material-change
   reconciliation.
3. Pre-PR revocation cancellation and post-PR quiescence while preserving the
   existing PR unchanged.
4. Domain-plan creation with explicit owners, dependencies, shared contracts,
   and acceptance criteria, assembled into one coherent revision for Preflight.
5. Missing-owner, unavailable-owner, conflict, and source-change blocking or
   escalation according to an approved Phase 0 decision.
6. Adapter contract tests using deterministic doubles and a controlled GitHub
   reconciliation test.

Additional issue-provider adapters require separate architecture and scope
approval; they are not promised by this phase.

### Acceptance checks

- Only an issue currently observed as `Ready` creates eligible work.
- Repeated poll/webhook delivery does not create duplicate parents or regress a
  confirmed revision.
- Historical snapshot unavailability blocks rather than falling back to latest.
- Revocation before publication produces no PR; after publication it stops work
  and leaves the PR unchanged.
- Every submitted plan has explicit ownership, dependencies, criteria, and no
  unresolved conflict.
- Material source change resolution records the exact affected revision and
  requires the appropriate plan revision or block.

### Security, data, and operations boundaries

The intake adapter has only source-read credentials and cannot write repository
or model systems. Snapshots and normalized events are tenant-scoped. Polling,
webhook verification, cursor recovery, deduplication, and source outage
behavior have measurable operational criteria only after those values are
accepted.

### Phase exit

Exit when approved GitHub intake, revocation, and planning scenarios pass and
only coherent, revision-bound plans can reach Preflight.

### Unresolved ADR dependencies

Minimum snapshot/transition fields; reconciliation/invalidation detail;
assignment, backup, delegation, and escalation; Judge authority for material
changes; and broader provider contracts remain open.

## Phase 3 — Gates, execution, recovery, and inference

### Purpose and dependencies

Implement the accepted control-plane and execution choices: independent gates,
Temporal/LangGraph workflow control, isolated attempts, Model Gateway, local
llama.cpp inference, recovery, and rework. Entry depends on accepted gate,
runtime, workspace, storage, profile, and security policies.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. Preflight and Quality evaluation on exact revisions, with non-pass behavior
   for missing, errored, incomplete, or failed inputs.
2. Temporal workflows that dispatch bounded LangGraph activities while keeping
   durable state, timers, waits, budgets, and recovery in the control plane.
3. Ephemeral Kata-backed Kubernetes Jobs, attempt-scoped workspaces, pinned
   inputs/tools, scope validation, cleanup, and evidence capture.
4. Model Gateway implementation resolving run-pinned profiles to one or more
   configured local llama.cpp API endpoints, with CPU/GPU target changes made
   by profile assignment rather than agent-code change.
5. Profile activation checks, backend credential ownership, normalized
   success/failure/unknown inference outcomes, and no silent cross-provider
   fallback.
6. Bounded infrastructure/activity retry, explicit application rework, durable
   budgets, restart recovery, and operator-visible blockers.
7. Actual per-check evidence and integrated patch/evidence assembly.
8. Recovery and concurrency scenarios for interruption, duplicate dispatch,
   unknown provider/model outcome, profile update mid-run, and resume.

### Acceptance checks

- Preflight cannot authorize a different or changed plan revision.
- No accepted work executes without matching plan acceptance.
- Attempts have no host mounts/sockets or credentials, run non-root, default
  to denied egress, and are cleaned up after terminal outcomes.
- A new profile activation changes new runs only; retries and resumes use the
  original mapping.
- llama.cpp requests resolve through approved profiles; agents cannot supply an
  arbitrary endpoint, model, or provider.
- `NOT_RUN`, `ERROR`, missing evidence, or mismatched evidence cannot count as
  Quality pass.
- Restart cannot refill retry budgets or erase attempts.
- Unknown inference, activity, or write outcomes reconcile or block; application
  failures route to rework rather than infrastructure retry.
- Integrated Quality binds the exact plan, patch, evidence, policy, and pinned
  profile references required by its accepted contract.

### Security, data, and operations boundaries

Workers receive attempt-scoped repository access only, not issue/model/gateway
publication credentials. RuntimeClass, enforcement, egress allowlists, resource
limits, model data handling, secrets delivery, and incident response must be
accepted before live execution. Telemetry excludes secrets and sensitive
payloads. Backup/recovery and SLO values must be tested only against accepted
targets.

### Phase exit

Exit when an approved plan can execute in a bounded isolated attempt, obtain
controlled llama.cpp inference, recover durably, and reach only matching
Quality verdicts under the selected retry and rework policies.

### Unresolved ADR dependencies

Evaluator identity and failures; exact evidence; service/activity boundaries;
RuntimeClass/enforcement; resource and retry values; recovery guarantees;
profile schema/contents/assignment; endpoint topology; model data policy; and
incident handling.

## Phase 4 — Publication and human review

### Purpose and dependencies

Deliver Quality-gated PR publication, safe update/reconciliation, revision-bound
feedback, and authorized return paths. Entry depends on Phase 3 integrated
Quality evidence and accepted publication/repository contracts.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. Provider-neutral repository/PR adapter with a GitHub implementation for an
   explicitly configured GitHub target.
2. Idempotent create/update operations, expected-head preconditions, and safe
   unknown-write reconciliation.
3. Publication records that remain requested/unconfirmed until provider
   confirmation of the exact revision.
4. Revision-bound comment ingestion and a triage record distinguishing answer,
   no change, in-scope repair, scope change, or blocked authority.
5. In-scope repair path to execution and Quality; scope-changing path to an
   authorized plan revision and Preflight.
6. Explicit human merge and issue-closure boundaries: neither is automated.

### Acceptance checks

- No PR create/update occurs without a matching integrated Quality pass.
- Concurrent head changes cannot be silently overwritten.
- An unknown write is reconciled or blocked, never treated as success.
- Every feedback record identifies the PR and reviewed patch revision when
  available.
- Ambiguous or missing review context cannot authorize edits.
- In-scope feedback re-runs the required execution/Quality path; scope-changing
  feedback also re-runs authorized planning and Preflight.
- Adapter, user, reviewer, and model/agent identities cannot merge or close
  through a factory path in V1.

### Security, data, and operations boundaries

Publication credentials are isolated from execution and intake. PR operations
carry tenant, destination, expected revision, idempotency, and authority
metadata. Comment access and retention follow the accepted data policy. Alerts
distinguish publication rejected, pending, unknown, reconciled, and confirmed.

### Phase exit

Exit when a Quality-passing patch is safely published and revision-bound
feedback follows the correct rework or block path without automated merge or
closure.

### Unresolved ADR dependencies

Actual repository/provider binding, adapter protocol and topology, concurrency
semantics, feedback disposition, authority for deciding scope change, callback
behavior, and detailed closure policy.

## Phase 5 — Identity, deployment, and production operations

### Purpose and dependencies

Provide authorized operator access and production-operational controls without
making the portal a bypass for workflow or policy. Entry depends on accepted
identity, authorization, audit, telemetry, storage, tenancy, quota, and
operational decisions.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. Provider-neutral identity mapping with GitHub OAuth as the V1 sign-in
   adapter and Code Factory-owned role enforcement.
2. Authorized, audited role grant/revocation and Platform Administrator
   bootstrap procedures.
3. Model Profile Operator controls for create/test/activate/rollback under the
   accepted separation of roles; agents and profile operators cannot grant
   privileges or access backend secrets.
4. Management Portal read projections and privileged operations implemented only
   through authorized Code Factory APIs; no gates are bypassable in the UI.
5. Separate agent-definition and model-profile configuration lifecycles under
   approved APIs.
6. Correlated logs, metrics, traces, alert ownership, SLO measurements,
   evidence/audit access, retention, backup, export, deletion, and recovery
   procedures.
7. Tenant-aware API and object-key enforcement, quotas, cost attribution, and
   fairness controls after values and policy are accepted.
8. Operational runbooks for dependency outage, blocked work, unknown
   publication, profile rollback, storage recovery, revocation, and security
   incident response.
9. A production CI/CD and release path: pull-request gates, dependency and
   artifact scanning, provenance/signing, immutable promotion, migration
   control, deployment verification, rollback, and emergency release authority.
10. Repeatable environment provisioning, secret management and rotation,
    capacity/performance controls, backup/restore automation, disaster
    procedures, and configuration drift detection.
11. Shipped operator, administrator, API, deployment, security, recovery,
    release, and troubleshooting documentation with named owners.

### Acceptance checks

- Authentication alone grants no Code Factory permission.
- Role and profile operations require Code Factory API authorization and produce
  an audit record.
- Model Profile Operator cannot read provider secrets, administer RBAC, or
  control cluster infrastructure.
- Portal actions cannot issue verdicts, execute arbitrary work, change a PR
  without Quality, or invoke an underlying runtime console.
- Tenant access is enforced in both APIs and object storage keys; conflicts
  deny.
- Evidence and audit retention/deletion policy is separate and observable.
- Alerting and runbooks use the accepted SLO, quota, backup, and recovery
  targets rather than invented values.
- Profile/role rollback selects an immutable prior version and does not erase
  history.
- A release candidate can be built, promoted, deployed, verified, and rolled
  back reproducibly without changing source or resurrecting old permissions.
- Dependency and artifact scans, provenance, and exceptions are recorded for
  the exact release candidate.
- Secrets are injected from the approved manager, rotated in a controlled
  exercise, and absent from source, images, logs, and exported support data.
- Backup restore and approved failure/restart scenarios meet the accepted RPO
  and RTO targets.
- Capacity and cost/quota tests establish accepted headroom without violating
  tenant fairness or inference/execution limits.

### Security, data, and operations boundaries

UI authentication and authorization are defense layers, not the authority.
Privileged bootstrap is one-time and recorded out of band; subsequent role
changes use authorized APIs. Exact role/permission matrix, principal mapping,
bootstrap mechanics, SLOs, quotas, tenant policy, retention, key management,
and RPO/RTO must be accepted before the related live control is enabled.

### Phase exit

Exit when authorized operator journeys, production deployment, CI/CD, secrets,
observability, capacity, backup/recovery, and documentation all have passing
evidence against accepted targets. Phase 5 completion enables production
validation but is not itself go-live approval.

### Unresolved ADR dependencies

Complete permissions, principal mapping, bootstrap, Developer/Project Manager
roles, agent-definition lifecycle, portal behavior, telemetry contracts,
numeric SLO/quota/cost targets, tenant policy, key management, retention, and
recovery values.

CI/CD platform, artifact registry, signing/provenance, secret manager,
deployment topology, capacity targets, SLO windows, alert routing, and
backup/restore technology are additional production blockers; no ADR currently
accepts those choices.

## Phase 6 — Functional acceptance, production readiness, and release

### Purpose and dependencies

Prove the accepted V1 outcome end to end, separately establish V1 functional
completion, and separately determine production readiness and go-live. Entry
depends on all prior phases satisfying their exits and on no unresolved
production-critical dependency.

### Deliverables

**DERIVED PLAN DETAIL / PROPOSED:**

1. A traceable end-to-end scenario from `Ready` observation through planning,
   gates, isolated execution, controlled llama.cpp inference, Quality, PR
   publication, feedback, and authorized follow-up.
2. Cross-phase contract, concurrency, retry/resume, revocation, stale-revision,
   unknown-write, profile-pinning, tenant, and access-control evidence.
3. Provider conformance evidence only for the explicitly accepted GitHub intake
   and configured repository integration.
4. Security/isolation review, rollback and backup/restore exercises, operational
   readiness review, and SLO/quota evidence against approved values.
5. Full release-candidate validation of CI/CD, supply-chain controls, secret
   rotation, deployment, migration, upgrade, rollback, monitoring, alerting,
   runbooks, performance/capacity, cost/quota controls, disaster recovery, and
   operator/support handoff.
6. A completed threat-model and security-review record, including findings,
   owners, dispositions, retest evidence, and release-blocking rules.
7. Two distinct decision records:
   - **V1 functional completion**, demonstrating accepted workflow behavior;
   - **V1 production readiness / go-live**, requiring all operational and
     security criteria plus named business, product, platform, security, and
     on-call sign-off.
8. A final traceability matrix from each functional and production criterion to
   ADR or accepted proposal, work package, implementation revision, test
   result, runbook, owner, and observed evidence.

### Acceptance checks

- The final trace proves source revision → task → plan → gate → attempt/profile
  → patch/evidence → Quality → PR confirmation → feedback/follow-up.
- Every accepted phase deliverable has passing evidence and no hidden
  substitution of open architecture.
- Revocation, stale input, unknown outcome, interruption, concurrent update,
  retry-budget, profile-update, and authorization attacks fail closed and
  remain auditable.
- Human merge and issue closure remain outside factory automation.
- Security, recovery, operational, tenant, and release criteria pass their
  approved numeric and procedural targets.
- Open proposals remain explicitly deferred; a green integration path cannot
  promote them.
- The exact release artifact passes clean build, test, scan, provenance,
  promotion, deploy, smoke, upgrade, rollback, and recovery checks.
- Performance, saturation, concurrency, cost, and tenant quotas meet accepted
  targets with documented headroom and backpressure.
- Threat-model and security findings have no unresolved release blocker;
  emergency access, credential rotation, and incident escalation are exercised.
- All production alerts, dashboards, runbooks, backups, restores, ownership,
  support escalation, and business go/no-go approvals are evidenced.

### Security, data, and operations boundaries

Phase 6 uses controlled release evidence and does not weaken isolation to make
tests pass. Any environment-specific limitation is recorded as such. A failed
critical control blocks release. Residual risk acceptance is explicit, bounded,
human-owned, and does not rewrite an ADR or make a proposal accepted.

### Phase exits

1. **Functional exit:** Record `V1 functional completion` (the MVP milestone)
   only when all accepted workflow behavior passes. This milestone may be
   announced internally but does not authorize production traffic or secrets.
2. **Production exit:** Record `PRODUCTION READY` and authorize go-live only
   after all production-readiness evidence and named sign-offs pass. The
   production decision is explicit about environment, exposed capacity,
   residual risks, rollback owner, and go-live date.

Failure of either exit leaves the affected state `BLOCKED`; the smallest work
packages return through the single approval gate. Never relabel functional
completion as production readiness.

### Unresolved ADR dependencies

Any unresolved source limitation needed by a release criterion is a release
blocker. The release record may accept residual operational risk only where an
authorized policy permits it; it cannot resolve architecture gaps by implication.

## Phase dependency summary

| Phase | Depends on | Produces | Exit state |
| --- | --- | --- | --- |
| 0. Decisions and baseline | — | Decision register and bounded Phase 1 authorization input | Decision-complete for Phase 1 |
| 1. Contracts and trust | Phase 0 | Versioned interfaces, records, authority, failure and replay checks | Contract baseline satisfied |
| 2. Intake and planning | Phases 0–1 | GitHub reconciliation, revocation, domain plans | Coherent plans only |
| 3. Gates, execution, recovery, inference | Phases 0–2 plus required policies | Durable gated execution and local llama.cpp path | Revision-bound validated output |
| 4. Publication and review | Phases 0–3 | Quality-gated PR lifecycle and feedback rework | Confirmed PR and authorized feedback route |
| 5. Identity, deployment, operations | Phases 0–4 plus operational decisions | Audited controls, CI/CD, deployment, secrets, recovery, capacity, and support baseline | Production validation enabled |
| 6. Functional acceptance and production readiness | Phases 0–5 | Separate functional and production evidence plus release decision | Functionally complete and then production-ready, or blocked |

## Unresolved-decision register

The following remain **OPEN DEPENDENCIES** until accepted through the
thinktank-to-ADR chain. They must not be inferred from this plan:

| Area | Open decision | Earliest blocked phase |
| --- | --- | --- |
| Intake | Complete snapshot/event fields, transition evidence, reconciliation and invalidation detail, Judge authority | 1 contract use / 2 implementation |
| Planning | Domain assignment, backup, delegation, escalation, and full taxonomy use | 2 |
| Contracts | Record owners, schemas, versions, module/API topology, exact method and compatibility rules | 1 |
| Gates | Evaluator identity, exact inputs/evidence, exceptions, and evaluator failure semantics | 1 contract use / 3 implementation |
| Runtime | Activity/service boundaries, retry classes, numeric budgets, recovery guarantees, and RuntimeClass policy | 3 |
| Inference | Profile schema, assignments, endpoint/deployment, data policy, and operational fallback inside an approved profile | 1 contract use / 3 implementation |
| Storage | Provider, serialization, object keys, retention/deletion, key management, backup/RPO/RTO | 1 contract use / 5 operations |
| Publication | Repository binding, protocol, expected revision/concurrency, feedback authority, callbacks, closure detail | 1 contract use / 4 implementation |
| Identity | Principal mapping, complete role matrix, bootstrap procedure, lifecycle of agent definitions | 1 contract use / 5 implementation |
| Operations | Portal scope, telemetry data contract, SLOs, alert ownership, quota/cost/fairness, incident policy | 5 |
| CI/CD and release | Build/promotion platform, artifact/signing provenance, registry, environment promotion, approval and rollback model | 5 / 6 |
| Secrets and configuration | Secret manager, encryption/KMS, workload identities, rotation, emergency revocation, configuration source | 5 / 6 |
| Production reliability | Backup/restore technology, RPO/RTO, disaster behavior, restart/retry limits, degradation policy, incident ownership | 5 / 6 |
| Performance and cost | Workload model, concurrency, latency/throughput, evidence and inference capacity, quotas, fairness, and cost policy | 5 / 6 |
| Security and supply chain | Threat model, security review, vulnerability/license policy, dependency/update SLAs, provenance requirements, release exceptions | 5 / 6 |
| Go-live governance | Documentation acceptance, support/on-call ownership, maintenance windows, residual-risk policy, business release authority | 6 |

## Explicitly proposed or excluded material

The Prior Feature Assessment's validation register, deterministic regression
corpus, output templates, digest provenance, capability-gap log, and
task-scoped procedures are **PROPOSED / OPEN** and are not required by this plan.
Interactive pre-dispatch planning, `NO_RIGHT_FIT` fallback, and autonomous
model ranking/selection are rejected for V1 in that assessment and are outside
this plan. These dispositions do not become architecture merely by appearing
here; only ADR acceptance can do that.

## Final plan acceptance checks

Before V1 release:

- all phases use the single execution gate;
- accepted architecture is cited only to its ADR scope;
- open and proposed dependencies remain labeled and block affected work;
- GitHub is not expanded into unsupported V1 issue providers without a
  decision;
- local llama.cpp is not confused with external V1 inference providers, and
  live llama.cpp implementation belongs to Phase 3, not Phase 1 contracts;
- V1 functional completion is distinct from production readiness and neither
  CI/CD, deployment, observability, recovery, capacity, security, tenancy,
  supply-chain, release, operations, ownership, nor go-live evidence is
  omitted;
- all Markdown links resolve;
- Markdown has no trailing or whitespace errors; and
- `git diff --check` passes.
