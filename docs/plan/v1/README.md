# Code Factory V1 Delivery Plan

**Status: DRAFT / PROPOSED / NOT IMPLEMENTATION APPROVAL.** Code Factory is not
implemented. This document is self-contained: it defines the V1 outcome,
scope, responsibilities, sequence, unresolved decisions, and acceptance
criteria without requiring another project document to understand the plan.

## Confirmed scope direction

V1 must deliver every capability area explored for Code Factory, including
areas previously described as deferred or production scope. That scope
instruction does not approve a proposed technical design or authorize
implementation.

Every capability below is in V1. Mutually exclusive implementation options
(for example, different workflow runtimes) are alternatives to decide between,
not systems to build simultaneously. The selected option for each area must be
explicitly approved before its dependent implementation begins.

## Confirmed behavior and design status

The workflow direction is:

1. A task already marked `Ready` enters the Factory.
2. A workflow orchestrator coordinates specialist domain planning.
3. Preflight evaluates the plan before matching work executes.
4. Quality validates executed work before PR publication.
5. Human PR feedback returns to the Factory for triage and possible adjustment.

These five behaviors are resolved as workflow concepts, not implemented
features. The detailed authority, input, evidence, and failure contracts below
remain to be decided before dependent implementation.

The recorded V1 intake behavior is GitHub Projects `Ready` as the sole
eligibility signal and GraphQL polling as authoritative reconciliation. An
optional verified webhook may accelerate discovery. GitHub Actions is
temporary intake infrastructure only. One issue has one parent task; retries
are revisions of that task. The minimum Project/issue snapshot is not yet
defined. Moving out of `Ready` quiesces work: before a PR, cancel without
creating one; after a PR exists, stop and leave that PR unchanged. `Ready`
does not expire automatically. A Judge resolves material issue changes.

The recorded actor rule says the issue creator/user sets `Ready`, while the
Issue Manager owns authorized setter/revoker behavior and Project
authorization. How those responsibilities interact must be resolved. No
readiness decision may be inferred by Code Factory.

The user has selected **LangGraph for agent/graph execution and Temporal on
Kubernetes as the durable workflow control plane**. Temporal dispatches bounded
LangGraph activities; it does not execute graph nodes or route individual
agents. The V1 storage direction is also selected: PostgreSQL for structured
workflow state and evidence metadata, plus S3-compatible object storage for
large evidence artifacts linked by stable references and hashes. These
decisions do not approve implementation or settle schemas, storage providers,
retention periods/deletion, backup schedules and recovery objectives, key
management, access controls, worker topology, retry limits, detailed security
policy, or deployment configuration. V1 keeps evidence-artifact and audit-
record retention policies separate, encrypts and backs up PostgreSQL and
object storage, and scopes tenant access in APIs and object keys. The V1
execution unit is also selected: an ephemeral Kubernetes Job using Kata
Containers for each accepted attempt; the exact cluster/runtime configuration
and sandbox policy remain open. The Model Gateway's V1 inference backend is
one or more locally hosted llama.cpp API endpoints. Each agent type binds to a
named, versioned inference profile; the Gateway resolves that profile to a
configured endpoint/deployment and approved model. V1 must allow profile
assignments to be changed for testing without modifying agent code, including
directing different agent types to CPU- or GPU-hosted inference targets.
Additional external providers may be added later, but are not selected as V1
backends. Agents cannot choose arbitrary providers, endpoints, or models.
Each workflow run snapshots and pins its agent-type-to-profile-version
assignments at start. Profile updates apply only to new runs; retries and
resumes retain the run's pinned assignments. Only an authenticated,
authorized operator may activate a new profile version; each change must be
audited. Agents cannot edit profile definitions or assignments. The operator
publishes profile versions through the Management Portal using authorized Code
Factory APIs. Identity integration must remain provider-neutral; GitHub OAuth
is the selected V1 sign-in adapter, not a Code Factory role system. The
provider authenticates the user but grants no Code Factory permissions by
itself. Authorization belongs to Code Factory and must not depend on
GitHub-specific roles or team claims. Code Factory owns V1 role definitions,
assignments, and API enforcement. The exact role/permission matrix, mapping
from authenticated identities to internal principals, and Platform
Administrator permissions beyond RBAC remain open. The Platform Administrator
grants and revokes roles through the same Management Portal and authorized
Code Factory APIs; each change is audited. Bootstrap the first Platform
Administrator by a one-time out-of-band assignment to an internal Code Factory
principal. Record the bootstrap in the audit trail; the exact provisioning
procedure remains open.

Earlier scope notes deferred Temporal, provider neutrality, callbacks and
webhooks, multitenancy, Model Gateway implementation, merge, and closure. The
current full-scope direction includes those capability areas. This changes
scope, not their technical decisions or approval status.

## V1 outcome

Given a software issue explicitly marked `Ready`, Code Factory produces a
reviewable, validated patch, publishes it through the configured repository
and pull-request workflow, and supports the human review and operational
process around it.

The result must be traceable from the original issue and its observed revision
through the accepted plan, executed changes, validation evidence, published
patch, and any review-driven revision.

## Defined terms

- **Ready:** The explicit GitHub Projects status that makes an issue eligible
  for intake. Code Factory must not infer or grant readiness.
- **Parent task:** The single Code Factory task for one source issue. Retries
  and later work are revisions or iterations of this parent, not duplicate
  parent tasks.
- **Plan revision:** An immutable, reviewable plan containing the work scope,
  owners, dependencies, and acceptance criteria for an iteration.
- **Preflight:** The independent decision whether a specific plan revision may
  proceed to execution.
- **Quality:** The independent decision whether a specific patch and its
  actual check evidence satisfy the accepted plan.
- **Retry:** Repeating an eligible failed infrastructure or activity attempt
  after reconciliation, within a finite budget.
- **Rework:** Changing a plan or patch because of a gate result or human
  feedback. Rework is not an infrastructure retry.
- **Unknown outcome:** An operation whose completion cannot yet be confirmed.
  It must be reconciled or blocked, never reported as success.

## Complete V1 scope

### Intake and planning

- GitHub Projects `Ready` is the V1 eligibility source. GraphQL polling is
  authoritative; verified webhooks may accelerate discovery but do not replace
  reconciliation.
- GitHub Actions is temporary intake infrastructure, not the target provider
  contract. The V1 provider boundary must support the provider-neutral
  capability described in this plan, including adapters for GitHub Issues,
  Jira, Azure DevOps, and Linear.
- Capture an immutable, revisioned Project/issue snapshot. The exact required
  fields remain to be decided. Deduplicate repeated and delayed observations,
  preserve the one-issue/one-parent-task rule, and treat later source changes
  as new observations rather than silent replacement.
- Moving an issue out of `Ready` immediately quiesces work. Before a PR exists,
  cancel without creating a PR. After a PR exists, stop and leave that PR
  unchanged. There is no automatic Ready expiry. The Judge resolves material
  issue changes.
- Decompose accepted issues into domain work items with named owners,
  dependencies, shared contracts, and acceptance criteria. A fixed V1 domain
  taxonomy is recorded as a partial decision; assignment, backup, delegation,
  and escalation rules still require confirmation.

### Gates, execution, and inference

- Preflight evaluates the coherent plan revision before any matching work
  executes. An unresolved conflict, missing owner, or changed plan input must
  not pass by default.
- Execute only work covered by the exact accepted plan. Agents receive bounded
  work objectives, pinned inputs, and only the workspace permissions required
  for that work.
- Deliver a Model Gateway for model routing, backend credentials, call limits,
  replay behavior, and normalized success, failure, or unknown outcomes.
  Connect it to one or more locally hosted llama.cpp API endpoints for V1
  inference. Bind each agent type to a named, versioned inference profile; the
  Gateway resolves profiles to configured endpoints/deployments and approved
  models. Profile assignments must be changeable for testing without modifying
  agent code, including different CPU/GPU targets per agent type. Additional
  external providers are not V1 selections. Inference output is not a gate
  verdict, workflow transition, or repository action. Snapshot profile
  versions at workflow-run start; profile changes affect new runs only, while
  retries and resumes retain the original mapping. Do not silently fall back
  across inference providers; return an explicit failure unless a separately
  approved profile selects another provider.
- Provide isolated repository workspaces, execution identity and egress
  controls, provenance, cleanup, and incident handling. Use an ephemeral
  Kubernetes Job with Kata Containers for each accepted attempt. Workers run
  non-root and unprivileged, with no host mounts or sockets, no credentials,
  default-deny egress, attempt-scoped workspaces, bounded resources, and cleanup.
  Exact RuntimeClass, egress allowlists, enforcement, numeric limits, and
  incident handling remain open.
- Record actual check results as `PASS`, `FAIL`, `NOT_RUN`, or `ERROR`.
  Missing, failed, errored, or unrun required checks cannot count as passing.
- Quality validates both required work-item outputs and the integrated patch.
  A verdict applies only to the exact plan, patch, evidence, and policy
  revision it evaluated.
- Retry only approved infrastructure/activity failures, after reconciliation
  and within finite, durable budgets. Application failures go to rework or
  blocking. A restart must not refill budgets or erase evidence.

### Publication and human review

- Use a provider-neutral repository/PR adapter independently from the issue
  provider. GitHub is the preferred first adapter for GitHub-hosted targets;
  actual repository/provider binding remains configuration. Create or update a
  PR only after integrated Quality passes.
- Reconcile uncertain writes and protect concurrent PR updates; do not
  overwrite a changed PR head without resolving the conflict.
- Support review feedback and callbacks. Tie each comment to the PR and patch
  revision the reviewer saw. Classify feedback as an answer, no-change,
  in-scope repair, or scope change. Scope changes require an authorized plan
  revision and another Preflight decision.
- Keep merge and issue closure human-authorized in V1; do not automate either.

### Platform and operations

- Deliver replaceable Issue Gateway, Agents, and Model Gateway contracts with
  explicit public APIs, provider adapters, configuration boundaries, record
  ownership, schema versions, and failure semantics.
- Provide durable workflow state, revision-bound traceability, evidence and
  audit retention, integrity controls, access rules, deletion, and export.
- Provide the Management Portal using Code Factory APIs, status projections,
  and telemetry. It must not bypass gates or depend on the Temporal or Dapr
  operator UI. Use it as the authorized surface for profile-version and role
  assignment changes; enforce permissions and audit both in the APIs, not only
  in the UI.
- Define and enforce Developer / Project Manager and Platform Administrator
  access boundaries, including object scope, read versus control access,
  privileged operations, and audit. V1 has a **Platform Administrator** role
  authorized to grant and revoke internal Code Factory role assignments; its
  broader platform permissions remain open. A separate **Model Profile
  Operator** role may create, test, activate, and roll back model profiles. It
  cannot access provider secrets, administer RBAC, or control the cluster.
  Profile operators cannot grant privileges to themselves or others. Bootstrap
  the first Platform Administrator out of band; subsequent role changes go
  through the authorized Portal/API and are audited. The bootstrap procedure
  and remaining role permissions remain open.
- Deliver correlated logs, metrics, traces, alert ownership, and service-level
  objectives. Numeric SLO targets must be decided before they can be treated
  as acceptance criteria.
- Keep evidence-artifact and audit-record retention policies separate. Encrypt
  and back up PostgreSQL and object storage. Exact retention periods, key
  management, backup schedules, and recovery objectives remain open.
- Deliver an initial tenant-isolation boundary and tenant-aware cost and quota
  controls. Enforce tenant scope in APIs and storage object keys. Exact
  fairness, billing, quota limits, numeric targets, and broader policy remain
  explicit decisions.
- Deliver the selected LangGraph plus Temporal-on-Kubernetes runtime. Dapr
  Workflow and Kubernetes Jobs with PostgreSQL checkpoints are not selected as
  the durable workflow control plane for V1. Kubernetes Jobs using Kata
  Containers are selected as the isolated execution unit. Store structured
  workflow state and evidence metadata in PostgreSQL; store large evidence
  artifacts in S3-compatible object storage and link them with stable
  references and hashes.

## Required records and contracts

The following are the minimum logical records. Their exact schemas,
serialization, and artifact-retention rules remain open. Structured records
belong in PostgreSQL; large evidence artifacts belong in S3-compatible object
storage and must be linked by stable references and hashes. Every revision
must remain addressable; a verdict or evidence record must identify the exact
inputs it covers.

| Record | Required meaning |
| --- | --- |
| **Issue snapshot** | Stable provider instance, project/item and issue identity; source revision; observed `Ready` value; and the issue/Project fields needed to plan and trace the task. The exact field set is a V1 decision. |
| **Issue event** | Source and issue identity, changed subject and revision, event/delivery identity where available, and occurrence time. An event triggers reconciliation; it is not authorization to edit. |
| **Task** | One parent per source issue; pinned intake snapshot; iteration and lifecycle state; target repository/base; current plan, patch, and PR references; agent-type-to-profile-version mapping pinned for each workflow run; budget use and blocker. |
| **Work item** | Parent task and iteration; stable key; domain and accountable owner; dependency keys; criteria; state; output, evidence, and verdict references. |
| **Plan** | Exact source snapshot, repository/base, scope, constraints, work items, dependencies, shared contracts, and acceptance criteria. A changed input requires a new plan revision. |
| **Gate verdict** | Gate name, exact plan revision, evaluator and policy version, outcome, rationale, and findings. A Quality verdict also identifies the exact patch and evidence. |
| **Execution evidence** | Work item or integration scope, attempt, pinned inputs, exact patch if produced, and actual results for every check (`PASS`, `FAIL`, `NOT_RUN`, `ERROR`). |
| **Inference request/response** | Correlated request key, requesting agent type, purpose, input/output contract, inference profile ID and version, resolved endpoint/deployment and backend/model when known, usage when known, and explicit success, failure, or unknown outcome. |
| **PR publication** | Task, destination, requested patch and matching integrated Quality verdict; external PR reference and confirmed published revision only after provider confirmation. |
| **Review feedback** | PR and comment identity/revision, reviewed patch revision when known, context, disposition, rationale, and resulting work item or follow-up. Missing or ambiguous review context cannot authorize edits. |
| **Policy change record** | Prior and new policy, evidence and method, threshold/formula, reason, affected scope, effective time, observed result, version/rollback, and actor or subsystem. |

### Logical interfaces

These names describe required boundaries, not approved network services or
final method signatures.

| Interface | Required operations and constraints |
| --- | --- |
| **Issue Gateway** | List eligible issues, read an exact source revision, and read normalized changes. Provider identity, cursors, and delivery IDs are scoped to a configured source. An unavailable historical revision cannot be replaced silently with the latest issue. |
| **Agent Workflow** | Reconcile a configured source and read an authorized task with trace references. It does not accept caller-supplied gate outcomes or arbitrary direct-execution requests. |
| **Gate Provider** | Evaluate an exact plan for Preflight and an exact plan/patch/evidence set for Quality. It does not edit the repository, publish a PR, or advance workflow state. Missing verdicts and service errors are not acceptance. |
| **Model Gateway** | Accept an inference request with an idempotency key and approved agent-type profile; resolve the run-pinned profile version to its configured endpoint/deployment and backend/model, then return a correlated response or normalized failure/unknown outcome. Only an authenticated, authorized operator can activate profile versions, and each activation is audited; agents cannot change profiles. The Gateway owns backend credentials; it cannot change workflow state, issue gate verdicts, or publish. |
| **Repository workspace interface** | Resolve a base, prepare a bounded workspace with pinned inputs, collect actual evidence, integrate outputs, and release the workspace. It cannot widen accepted scope or publish a PR. |
| **Repository/PR adapter** | Create/update a PR with idempotency and expected-head protection; read PR state and feedback; reconcile uncertain writes. It acts only under the approved publication policy. |

## Lifecycle and transitions

The proposed parent-task lifecycle is:

`READY → PLANNING → PREFLIGHT_REVIEW → ACCEPTED → EXECUTING → QUALITY_REVIEW → VALIDATED → PR_IN_REVIEW`

- Preflight `ACCEPT` permits only the matching plan revision to execute.
  `REVISE` returns to planning if authorized and within budget; `BLOCK` stops
  progress with a reason.
- Quality `PASS` applies only to the exact patch and evidence reviewed.
  `REVISE` routes an in-scope fix to execution or a scope/criteria change to
  authorized replanning and another Preflight review. `BLOCK` stops progress.
- Actionable PR feedback enters `ADJUSTMENT_PENDING`. In-scope work returns to
  execution and Quality; changed scope returns to planning and Preflight.
  Clarification or authority gaps remain blocked until resolved.
- `BLOCKED` can occur at any stage. Resume requires an authorized clearance
  and continues at the affected stage; it never substitutes for a gate verdict.
- A new plan, patch, source, or applicable policy revision cannot reuse a
  verdict whose inputs no longer match.
- Work items progress from `PENDING` to `READY`, `EXECUTING`,
  `QUALITY_REVIEW`, and `VALIDATED`. A work item is `READY` only when its
  accepted scope and required validated dependency outputs are pinned.
- A PR is pending until the provider confirms the requested patch revision.
  During an update, its previous confirmed revision remains distinct from the
  requested revision.

These states are a proposed V1 contract; confirm exact transition rules and
external status mappings before implementation.

## Responsibilities and authority

| Participant or component | Responsibility | Must not do |
| --- | --- | --- |
| Issue user / Issue Manager | Own the upstream issue and authorized `Ready` status changes. | Delegate readiness judgment to Code Factory. The exact setter/revoker permissions need approval. |
| Workflow orchestrator | Reconcile intake, coordinate domain planning, route accepted work, and record state. | Issue Preflight or Quality verdicts, grant scope, or bypass policy. |
| Issue-change Judge | Decide how material source-issue changes affect the current plan and task. | Grant `Ready`, bypass Preflight/Quality, or silently replace a pinned source revision. |
| Domain specialists | Produce owned plans and resolve assigned technical work within approved scope. | Expand scope or execute work without matching Preflight acceptance. |
| Preflight evaluator | Accept, revise, or block a specific plan revision. | Approve an unresolved plan or authorize repository publication. |
| Execution agents and workers | Perform bounded accepted work and return patch and evidence. | Use unapproved credentials, widen workspace scope, or publish a PR directly. |
| Quality evaluator | Pass, revise, or block the exact patch and evidence. | Treat unrun checks as passing or publish the patch. |
| Platform Administrator | Grant and revoke internal Code Factory role assignments through the Management Portal/API; changes are audited. | Broader platform permissions are not determined by this assignment authority. |
| Model Profile Operator | Create, test, activate, and roll back versioned inference profiles through authorized Code Factory APIs; changes are audited. | Access provider secrets, administer RBAC, grant/revoke roles, or control cluster infrastructure. |
| Model Gateway | Route inference and return correlated, normalized outcomes. | Advance workflow state, issue gate verdicts, or access repository publication authority. |
| Repository adapter | Publish and reconcile PR operations after Quality passes; return review context. | Merge, close, overwrite a concurrent update, or treat an unknown write outcome as success without an approved policy. |
| Human reviewer / operator | Review PRs, provide feedback, and perform authorized decisions. | Have comment text automatically grant broader scope or privileged authority. |
| Management Portal | Present status, evidence, and authorized operational controls through Code Factory APIs. | Bypass gates, enforce security only in the UI, or directly control an underlying runtime console. |

The workflow orchestrator, gate evaluators, execution workers, Model Gateway,
repository adapter, and Management Portal are proposed responsibility
boundaries. V1 must decide their contracts and deployment topology before
implementation.

## Security, recovery, and bounded policy evolution

- Keep issue-provider, model-provider, workspace, and PR-publication
  credentials separate. Execution workers receive only attempt-scoped
  repository access; they do not receive issue, model-backend, gateway, or PR
  publication credentials.
- Run each accepted execution attempt in an ephemeral Kubernetes Job using
  Kata Containers. Workers must be non-root, unprivileged, have no host mounts
  or sockets, and deny network egress by default. Give them only an
  attempt-scoped workspace and approved tools/destinations; keep issue, model,
  gateway, and PR credentials out of the sandbox. Pin inputs and tool images,
  record provenance, verify output scope, and clean up workers and grants after
  terminal outcomes. The exact RuntimeClass, policy enforcement, allowlists,
  and incident handling remain to be specified.
- Reconcile uncertain external writes before retrying. Use idempotency keys
  and expected-revision/head preconditions where supported. If an adapter
  cannot confirm a revision or safely reconcile an outcome, block rather than
  perform an unguarded write.
- Retry only explicitly classified infrastructure/activity failures, with
  finite attempts, bounded backoff, and durable budgets. Rejected/blocked gate
  results and application failures route to rework or blocking, never
  automatic infrastructure retry. Exact error classes and numeric limits
  remain open.
- Bounded autonomous evolution is allowed only for operational policies in
  three narrow areas: retry/fallback ordering and failure classification;
  model routing/ranking/fallback within already approved profiles; and
  recurring failure/capability-profile handling. Each change activates only
  after its immutable change record is written and must include its prior/new
  values, evidence, method, threshold, rationale, affected scope, effective
  time, observed result, version/rollback, and actor/process.
- Autonomous policy evolution must never change permissions, data access,
  `Ready` authority, human decision gates, gate acceptance criteria, merge or
  publication authority, approved model capability profiles, or audit
  retention/deletion rules. Those require separate explicit authorization.
- The V1 runtime choice is LangGraph for agent execution with Temporal on
  Kubernetes for durable control. Temporal owns durable scheduling, history,
  timers, human waits, and bounded activity dispatch; LangGraph executes graph
  nodes and routes agents. Dapr Workflow and Kubernetes Jobs with PostgreSQL
  checkpoints remain alternatives, not V1 selections. The selected runtime
  must satisfy durable state, recovery, human waits, retries, and policy-budget
  guarantees.

## End-to-end workflow

1. Poll GitHub Projects for eligible `Ready` issues; optionally consume
   verified webhooks as hints, then reconcile against authoritative Project
   state.
2. Capture the exact issue/Project snapshot and source revision. Deduplicate
   the observation and create or resume one parent task for that issue.
3. Reconcile material issue changes and Ready revocation before progressing.
   The Judge handles material changes; revocation follows the pre-/post-PR
   behavior above.
4. Assign domain owners, record dependencies and shared contracts, and produce
   one coherent plan revision.
5. Submit that exact plan to Preflight. `ACCEPT` permits matching work;
   `REVISE` creates a plan revision; `BLOCK` records the reason and stops.
6. Execute only accepted work in the approved isolated workspace. Record
   actual changes, checks, evidence, attempts, and remaining budgets.
7. Run work-item Quality checks, integrate validated outputs, then run
   integrated Quality on the exact assembled patch.
8. Publish or update the PR only after integrated Quality passes. Confirm the
   exact published revision and reconcile uncertain provider outcomes.
9. Return revision-bound human feedback for triage. In-scope repairs repeat
   execution and Quality; scope changes require an authorized plan revision
   and Preflight.
10. Keep merge and closure within the human-authorized policy approved for V1.
    Record all decisions, evidence, and final outcomes.

## Delivery phases and exit criteria

| Phase | Deliverables | Exit criteria |
| --- | --- | --- |
| **0. Decide and baseline** | Approved V1 scope, role/authority model, provider set, snapshot contract, state/evidence ownership, gate rules, retry/rework policy, security boundary, PR/merge policy, runtime configuration, portal, and operational criteria. | Every decision needed by the next phase is confirmed. Unresolved decisions block dependent implementation; no proposal is treated as approved by default. |
| **1. Platform contracts and trust foundations** | Versioned module APIs; issue, repository, and model-provider adapter contracts; llama.cpp API integration; task/work-item/plan/verdict/evidence/PR/feedback records; identity, permissions, tenant boundary, audit policy, and telemetry contracts. | Contract tests prove identity, revision, authorization, failure, and replay semantics; no module can assume another module's authority. |
| **2. Intake and planning** | GitHub Projects polling and verified webhook path; GitHub, Jira, Azure DevOps, and Linear issue adapters; snapshots, deduplication, reconciliation, revocation, issue-change handling, domain planning, ownership, dependency, and conflict flow. | Ready-start, duplicate, stale, reopen, issue-edit, and revocation scenarios pass for every supported provider; only coherent owned plans reach Preflight. |
| **3. Gates, execution, and recovery** | Independent Preflight and Quality evaluation; Model Gateway; isolated execution workers; selected durable runtime/control plane; bounded retries, rework, blockers, and resume. | Accepted-plan matching is enforced; evidence is complete and revision-bound; worker interruption, unknown outcomes, retry budgets, and blocked resume behave as approved. |
| **4. Repository and review lifecycle** | Provider-neutral repository/PR adapter, safe create/update and reconciliation, callback handling, feedback triage, scope-change route, approved merge and closure behavior. | Concurrent updates are not overwritten; every feedback item is tied to reviewed revision; publication and merge/closure permissions are enforced. |
| **5. Portal and operational controls** | Management Portal, role/object authorization, evidence/audit access and retention, observability/SLOs, tenant isolation, cost and quota controls. | Authorized operations are auditable; tenant isolation and approved operational targets are demonstrated; portal access cannot bypass workflow policy. |
| **6. Full V1 acceptance** | End-to-end tests, security and isolation validation, provider conformance, recovery/concurrency tests, operational evidence, and release decision. | Every capability in the complete V1 scope has acceptance evidence; any unresolved critical failure blocks release. |

No calendar estimates are assigned because staffing, capacity, and delivery
constraints have not been supplied.

## Acceptance criteria

### Intake and task lifecycle

- An issue starts only while its Project status is `Ready`; Code Factory never
  independently grants eligibility.
- Repeated polling or duplicate webhook delivery cannot create duplicate
  parent tasks or regress a newer confirmed source revision.
- The exact intake snapshot is recoverable. Changes are represented as new
  revisions, not silent replacement.
- Ready revocation stops active work. Before publication it leaves no PR;
  after publication it stops work and leaves the existing PR unchanged.
- Material issue changes are resolved by the Judge. Ready does not expire
  automatically.

### Planning, gates, and execution

- Every dispatched work item matches the accepted plan revision, has an owner,
  and satisfies its dependencies.
- Preflight cannot accept unresolved conflicts or incomplete required inputs.
- Quality evaluates the exact patch and its evidence. A plan or patch change
  invalidates any verdict that no longer matches.
- Required check results distinguish pass, fail, not run, and error. Only
  approved required checks that actually pass can satisfy Quality.
- Retry limits and budgets persist through restarts; application rework does
  not consume infrastructure retry behavior by default.
- Workspace access, model access, and publication credentials are isolated
  according to the approved security design.

### Publication, operations, and governance

- A PR is published only after integrated Quality passes and the requested
  revision is confirmed.
- A concurrent PR-head change cannot be silently overwritten.
- Review comments remain linked to their reviewed revision. Scope-changing
  feedback cannot bypass human authorization or Preflight.
- Merge and issue closure remain human-authorized; neither is automated in V1.
- Portal actions require API-enforced authorization and are auditable.
- Evidence and audit retention are separate; both stores are encrypted and
  backed up. Tenant access is scoped in APIs and object keys.
- Tenant isolation, quotas, cost controls, and observability meet the criteria
  and numeric targets approved for V1.

## Confirmed V1 publication authority

Code Factory may publish or update a PR only after integrated Quality passes
and the requested revision is confirmed. Humans retain merge and issue-closure
authority; V1 does not automate either action.
