# Code Factory V1 trust and data boundaries

**Scope:** CFV1-004 — bounded Phase 1 proposal for trust, credentials, data,
and security work. This document does not accept architecture, select an
implementation, or close any production policy.

**Status:** **PROPOSED / OPEN / NOT IMPLEMENTED.** Accepted statements are
limited to the cited ADRs. `PROPOSED` entries are this plan artifact's proposed
contract shape; `OPEN` and `MISSING` entries still require the normal
thinktank-to-ADR decision path. The inventory row remains `MISSING — OPEN`.

## Source basis and reading order

- Phase scope: [Phase 0](README.md#phase-0--decisions-and-baseline) and
  [Phase 1](README.md#phase-1--contracts-and-trust-foundations).
- Existing bounded map: [authority baseline](authority-baseline.md) and
  [decision and contract inventory](decision-and-contract-inventory.md).
- Product context: [business needs](../../business-needs/business-needs.md)
  and the [proposed C4 views](../../architecture/c4-architecture.md).
- Authority sources: [ADR-0001](../../ADR/0001-ready-intake-and-revocation.md),
  [ADR-0002](../../ADR/0002-coordinated-domain-planning.md),
  [ADR-0003](../../ADR/0003-gate-sequencing.md),
  [ADR-0004](../../ADR/0004-workflow-runtime.md),
  [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md),
  [ADR-0006](../../ADR/0006-isolated-execution-attempts.md),
  [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md),
  [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md),
  [ADR-0009](../../ADR/0009-repository-publication-and-human-review.md), and
  [ADR-0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md).
- Relevant unresolved material: [Gates and Evidence](../../thinktanks/gates-and-evidence/README.md),
  [Execution and Recovery](../../thinktanks/execution-and-recovery/README.md),
  [Operator Access and Operations](../../thinktanks/operator-access-and-operations/README.md),
  [Platform Contracts and Traceability](../../thinktanks/platform-contracts-and-traceability/README.md),
  [PR Feedback](../../thinktanks/pr-feedback/README.md),
  [Domain Planning](../../thinktanks/domain-planning/README.md), and
  [Ready Intake](../../thinktanks/ready-intake/README.md).

## Non-negotiable proposal boundaries

These constraints apply to the proposed Phase 1 contract:

1. **No credential inheritance (PROPOSED; required by this bounded proposal).**
   A component cannot receive, discover, reuse, or assume another component's
   credentials by process inheritance, shared runtime context, configuration,
   storage reference, or portal identity. Phase 1 must represent each
   credential domain separately, with no transitive or default permission.
   [Phase 1](README.md#security-data-and-operations-boundaries-1) requires
   credential separation; concrete credential mechanisms remain **MISSING**.
2. **No credentials or host access in an execution attempt (ACCEPTED).**
   Each accepted attempt is an ephemeral Kubernetes Job using Kata
   Containers, runs non-root, has no host mounts or worker credentials, uses an
   attempt-scoped workspace, and is cleaned up
   ([ADR-0006](../../ADR/0006-isolated-execution-attempts.md#decision)).
3. **Execution attempts have no egress except the documented default-deny
   baseline (ACCEPTED baseline; OPEN enforcement detail).** Egress is denied by
   default; any allowlist, enforcement mechanism, and verification remain
   **OPEN** in
   [ADR-0006](../../ADR/0006-isolated-execution-attempts.md#alternatives-and-limitations).
   This proposal does not create an exception or endpoint.
4. **No authority widening (ACCEPTED within cited bounds).** Planning does not
   grant gate authority
   ([ADR-0003](../../ADR/0003-gate-sequencing.md#consequences)); gates do not
   execute or publish; agents cannot select arbitrary providers, endpoints, or
   models ([ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md));
   and publication cannot imply merge or issue closure
   ([ADR-0009](../../ADR/0009-repository-publication-and-human-review.md)).

## Authority matrix

This matrix states only accepted authority and the proposal's explicit
non-authority. An unlisted permission is not granted.

| Actor or component | Accepted authority and source | Credential or control boundary | Explicitly not granted / unresolved |
| --- | --- | --- | --- |
| `READY` intake | Read and reconcile the recorded V1 eligibility source; a verified webhook may accelerate but not replace polling ([ADR-0001](../../ADR/0001-ready-intake-and-revocation.md)). | Source-read credential delivery is **MISSING**; no credential may be shared with execution, inference, or publication. | Cannot infer or renew `READY`; write, model, gate, and publication authority are not granted. Snapshot and invalidation details are **OPEN**. |
| Workflow orchestrator / planning | Coordinates specialist plans into one coherent plan ([ADR-0002](../../ADR/0002-coordinated-domain-planning.md)); Temporal controls durable workflows and dispatches bounded LangGraph activities while LangGraph runs graphs ([ADR-0004](../../ADR/0004-workflow-runtime.md)). | Runtime credential domain is **MISSING**. It cannot confer its credentials to an attempt. | Cannot issue Preflight or Quality verdicts, execute outside accepted work, or publish. Service topology and runtime security are **OPEN**. |
| Preflight and Quality | Preflight evaluates the relevant plan revision; Quality evaluates the exact patch and evidence, and only a passing integrated Quality result may precede publication ([ADR-0003](../../ADR/0003-gate-sequencing.md#decision)). | Evaluator identity and credential delivery are **MISSING**. | Cannot edit, execute, publish, approve exceptions, or broaden scope. Exact inputs, failure semantics, and exception authority are **OPEN**. |
| Execution attempt | Executes only work covered by matching accepted work in the ephemeral isolation boundary ([ADR-0006](../../ADR/0006-isolated-execution-attempts.md)). | **ACCEPTED: no credentials, host mounts, or host/socket access; default-deny egress.** | Cannot publish, call repository/inference control surfaces directly, change profiles, issue verdicts, or widen scope. Enforcement configuration, limits, and incident policy are **OPEN**. |
| Model Gateway | Resolves a run-pinned approved profile to configured local llama.cpp inference and returns correlated outcomes ([ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md)). | Backend credential ownership/delivery is **MISSING**; any proposal to own it is not authority in this document. | Cannot select arbitrary endpoints/models/providers, mutate workflow state, issue verdicts, or publish. Exact profile, endpoint, model, and data policy are **OPEN**. |
| Model Profile Operator | May create, test, activate, and roll back profiles through authorized Code Factory APIs ([ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md#decision)). | Activation authority is limited to profile operations; implementation identity/session contracts are **OPEN**. | Cannot read provider secrets, administer RBAC, grant privileges, or control the cluster. The complete action/resource matrix is **OPEN**. |
| Platform Administrator | Grants and revokes internal Code Factory roles through authorized APIs, with changes audited; performs one recorded out-of-band first-admin bootstrap ([ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md#decision)). | Human identity mapping and bootstrap procedure are **OPEN**. | Broader administrator permissions, break-glass authority, and incident authority are **OPEN/MISSING**; none are inferred. |
| Generic operator / portal | Authentication and read/control surface details are not accepted beyond the bounded role actions above. | Portal/API enforcement is **PROPOSED** by the Phase 1 baseline; the UI is not a trust boundary. | Cannot bypass gates, infer privileges from a sign-in provider, execute arbitrary work, change agent definitions, or publish/merge unless a separately accepted authority says so. Complete permissions are **MISSING**. |
| Repository/PR adapter | Requests PR publication only after integrated Quality passes, and reads revision-bound feedback through a provider-neutral boundary ([ADR-0009](../../ADR/0009-repository-publication-and-human-review.md#decision)). | Repository credential selection, binding, and delivery are **OPEN/MISSING**. | Cannot merge or close. Cannot inherit intake or execution credentials. Provider protocol and concurrency are **OPEN**. |
| Human PR review | Review feedback is associated with the reviewed patch revision; humans retain merge and issue-closure authority ([ADR-0009](../../ADR/0009-repository-publication-and-human-review.md#decision)). | The exact reviewer-to-internal-principal mapping and feedback authorization are **OPEN**. | A comment alone cannot broaden scope or authorize a merge/closure operation. The specific human/role for merge or closure, scope-change authority, and closure detail are **OPEN**. |
| Agent definition / model profile boundary | Graph nodes/edges, instructions, tool bindings, and input/output contracts are versioned separately from model/endpoint assignments ([ADR-0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md#decision)). | Definition/profile activation credentials and service boundaries are **MISSING**. | The separation grants no edit, activation, tool, model, or runtime authority. Lifecycle and authorization are **OPEN**. |

## Credential-domain matrix

Credential values, endpoints, provider products, secrets, KMS choices, workload
identity, rotation, and delivery topology are deliberately absent.

| Domain | Required holder at the contract boundary | Other components | Status and source |
| --- | --- | --- | --- |
| Issue source read | **OPEN/MISSING:** the intake adapter requires only the accepted source-read capability, but no credential shape is selected. | No execution, model, repository-write, gate, or storage authority. | Bounded source function: [ADR-0001](../../ADR/0001-ready-intake-and-revocation.md); mechanism: **MISSING**. |
| Workflow / control plane | **OPEN/MISSING:** no component-level runtime credential is selected. | An attempt receives none; sharing by process environment, mount, network identity, or ambient context is prohibited by this proposal. | Runtime choice accepted by [ADR-0004](../../ADR/0004-workflow-runtime.md); security mechanism **OPEN**. |
| Structured storage and artifact access | **OPEN/MISSING:** exact identities, key/object access, and provider configuration are not selected. | Cross-tenant or ambiguous scope must deny; tenant scoping in APIs/object keys is accepted ([ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md)). | [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md) accepts storage direction, not credentials or key management. |
| Inference backend | **OPEN/MISSING:** only the selected local llama.cpp path is accepted; no backend credential or endpoint is selected. | Execution attempts receive no backend credential. Agents cannot supply an arbitrary endpoint/model/provider. | [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md); credential mechanism **MISSING**. |
| Repository publication | **OPEN/MISSING:** exact target, protocol, and credential are unselected. | Intake cannot reuse it; execution attempts receive none; it cannot be used to merge or close. | [ADR-0009](../../ADR/0009-repository-publication-and-human-review.md); binding/contract **OPEN**. |
| Identity sign-in | GitHub OAuth is the V1 sign-in adapter, while Code Factory owns authorization ([ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md)). | Authentication alone grants no Code Factory permission; GitHub roles/team claims are not authorization. | Principal/session/token mapping and all secret handling are **OPEN**. |
| Human privileged control | A signed-in human identity still requires the bounded internal role action accepted by [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md). | No inherited machine credential or direct runtime-console bypass. | Exact permission matrix, bootstrap mechanics, and broader human authority are **OPEN/MISSING**. |

**Phase 1 representation rule (PROPOSED):** contracts may refer to a named
credential domain or a capability descriptor, but must not contain a credential
value, make it a replay/gate input, or encode implicit ambient inheritance.
Tests for cross-domain access must expect an authorization denial; the concrete
credential delivery and secret manager remain **MISSING**.

## Threat-model outline

This is a **PROPOSED Phase 1 outline**, not a completed threat model or
production-security approval. Each row localizes work to the bounded plan.

| Asset or trust boundary | Representative threat (PROPOSED) | Accepted invariant or open gap | Affected work |
| --- | --- | --- | --- |
| External issue state → intake | Readiness/source revision is forged, stale, duplicated, or replaced with latest. | `Ready` is the external eligibility signal and is not inferred ([ADR-0001](../../ADR/0001-ready-intake-and-revocation.md)); exact snapshots and reconciliation are **OPEN**. | CFV1-007/008, 012–015 |
| Plan → Preflight → execution | Caller substitutes authorization, a plan revision, or a missing input. | Accepted sequencing and exact revision binding are in [ADR-0003](../../ADR/0003-gate-sequencing.md); evaluator/input contracts are **OPEN**. | CFV1-007/008, 016, 018, 043–045 |
| Workflow control plane → attempt | An attempt inherits credentials, host access, sockets, configuration authority, or network reachability. | No worker credentials, no host mounts, and default-deny egress are accepted by [ADR-0006](../../ADR/0006-isolated-execution-attempts.md); enforcement details are **OPEN**. | CFV1-007/008, 016, 020, 024, 041, 045 |
| Attempt workspace → patch/evidence | Untrusted output changes scope or claims evidence for another revision. | Exact-input gate binding is accepted by [ADR-0003](../../ADR/0003-gate-sequencing.md); schemas and evidence contracts are **OPEN**. | CFV1-007/008, 018, 023, 043–045 |
| Model profile → inference | An agent overrides endpoint/model/provider, or a retry uses a changed mapping. | Run-pinned profiles and no silent cross-provider fallback are accepted by [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md); data handling and profile content are **OPEN**. | CFV1-007–009, 016, 021–024, 031, 045 |
| Portal/identity → privileged operation | Authentication is mistaken for authorization, a claim is trusted as a role, or an operator exceeds the bounded role. | Internal RBAC and the bounded Platform Administrator / Model Profile Operator authorities are accepted by [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md); matrix/bootstrap are **OPEN**. | CFV1-007/008, 029–031, 045 |
| Quality → repository | Publication uses mismatched evidence or is retried ambiguously, then merges or closes automatically. | Quality precedes publication; human merge/closure only ([ADR-0009](../../ADR/0009-repository-publication-and-human-review.md)); provider protocol is **OPEN**. | CFV1-007/008, 025–028, 045 |
| Tenant/API/storage boundary | One tenant reads, writes, exports, or correlates another tenant's records or bytes. | Tenant scope in APIs and object keys is accepted by [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md); complete tenancy and access policy is **OPEN/MISSING**. | CFV1-007/008, 017, 029, 032, 038, 045 |
| Logs, support, and exports | Secrets, credentials, prompt bodies, or sensitive issue/repository data are disclosed. | General plan redaction intent is stated in [the cross-cutting baseline](README.md#security-data-and-operations-baseline); field contract and accepted data policy are **OPEN**. | CFV1-004/005, 007/008, 021, 029, 037, 040/041 |
| Storage/reference integrity | A record references absent, altered, or untrusted bytes, or retention deletes evidence/audit history inconsistently. | Stable references and hashes, separate retention, encryption, and backup are accepted by [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md); exact integrity, retention, keys, and recovery are **OPEN**. | CFV1-007/008, 016/017, 029, 035/038, 041/045 |

**Threat-completeness rule (PROPOSED):** CFV1-041 must complete the production
threat model, dispositions, and release-blocking rules. No row above proves a
runtime configuration, provider security property, incident response, or
compliance position.

## Data classes and redaction boundary

The class list is **PROPOSED** for contracts and tests. Concrete schemas, field
lists, export rules, retention periods, and incident policy remain
**OPEN/MISSING**.

| Data class | Examples used only to identify the class | Contract treatment | Status / source |
| --- | --- | --- | --- |
| Credential / secret | Provider token, backend secret, signing secret, private key, session secret | Never place values in source, fixtures, contracts, logs, evidence, hashes intended for public correlation, support exports, or error text. **PROPOSED**. | Secret selection/mechanism is **MISSING**; Phase 1 says credentials are not contract evidence ([README](README.md#security-data-and-operations-boundaries-1)). |
| Authentication / authorization material | Authenticated identity, internal principal, role assignment, denial result | Retain only the accepted, minimal identifiers needed by a future contract; do not copy provider claims as authority. Exact fields are **OPEN**. | [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md); session/token detail **MISSING**. |
| Source issue / project data | Eligibility, source/provider identity, revisions, task context | **PROPOSED:** capture no more than the accepted bounded snapshot requires; provider/history semantics remain **OPEN**. Exclude raw data from general logs until a field contract is accepted. | [ADR-0001](../../ADR/0001-ready-intake-and-revocation.md) and [Ready Intake](../../thinktanks/ready-intake/README.md#open-questions). |
| Plan / scope / verdict metadata | Revision references, scope, dependencies, criteria, result, rationale, policy versions | May be structured after exact schemas are accepted; exact-input references must not silently use `latest`. **PROPOSED within accepted revision principle.** | [ADR-0003](../../ADR/0003-gate-sequencing.md); schema **MISSING**. |
| Prompt / model request / response | Instruction payload, source context, model output, diagnostics | **OPEN/MISSING:** handling, minimization, logging, retention, and provider/model transmission policy are not decided. Treat as sensitive-by-default in Phase 1 proposal fixtures and keep raw payloads out of general logs. | [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md) leaves data handling open. |
| Repository patch / workspace data | Base and patch, files, check outputs, generated diagnostics | **PROPOSED:** bind exact revisions and scope; do not place secrets or unrelated repository data in broad telemetry or exports. Publication fields/protocol remain **OPEN**. | [ADR-0003](../../ADR/0003-gate-sequencing.md), [ADR-0009](../../ADR/0009-repository-publication-and-human-review.md). |
| Check / evidence data | Per-check result, environment descriptor, artifact reference/hash, failure detail | Actual `PASS`/`FAIL`/`NOT_RUN`/`ERROR` contract and evidence completeness are **OPEN/PROPOSED**; artifacts are linked from structured records under the accepted storage split. | [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md), [Gates and Evidence](../../thinktanks/gates-and-evidence/README.md). |
| Audit data | Actor/internal principal, requested action, authority decision, denial, profile/role change | **PROPOSED:** capture only the fields necessary to prove authorization and transition; do not duplicate secret or sensitive payload bodies. Exact access and retention are **OPEN/MISSING**. | Role/profile changes are audited by [ADR-0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md); separate retention accepted by [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md). |
| Observability / support data | State, outcome, budget, safe identifiers, versions, diagnostics | **PROPOSED:** contract fields exclude secret values, credentials, prompt bodies, and sensitive raw issue/repository data. Numeric/retention/access policy is **OPEN**. | [Phase 1 baseline](README.md#deliverables-1) and [production operations](README.md#reliability-observability-and-capacity). |

**Redaction rule (PROPOSED):** redact or exclude a field rather than transform a
secret into a reversible or correlatable substitute unless an accepted policy
permits that representation. Do not log raw secret-bearing configuration,
headers, prompt bodies, or authorization material. This proposal does not
define masking format, field allowlists, detection tooling, or incident policy;
all are **OPEN/MISSING**.

## Separate audit and evidence proposal

[ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md) accepts PostgreSQL
for structured workflow/evidence metadata, S3-compatible storage for large
artifacts, stable references/hashes, encryption/backup, tenant scoping, and
**separate evidence-artifact and audit-record retention policies**. It does not
accept schemas, ownership, periods, keys, access, backup objectives, or
recovery behavior.

The following separation is therefore **PROPOSED**, not accepted:

| Record purpose | What it is for | What it must not be treated as |
| --- | --- | --- |
| Execution / Quality evidence | Supports a stated check or criterion with an exact revision binding, observed result, and artifact/metadata reference. | An assertion that an action was authorized, a complete audit history, or a credential. |
| Audit record | Shows an authorization-sensitive request, internal principal/role context, policy decision, outcome, and version/transition reference after the exact fields are accepted. | A substitute for check evidence, patch/evidence bytes, gate verdicts, or provider confirmation. |
| Gate verdict | States the decision for exact accepted plan/patch/evidence inputs under [ADR-0003](../../ADR/0003-gate-sequencing.md). | A permission grant for another operation, execution output, or publication confirmation. |
| Publication record | Distinguishes a requested write from a provider-confirmed revision after the publication contract is accepted. | A merge, issue closure, or proof of a safe unknown-write retry. |

**Open policy register (MISSING):** authoritative ownership, canonical
schemas, audit access, evidence access, export/deletion, retention periods,
key management, tenant controls, tamper/error handling, backup/restore, and
incident behavior. None are created by this document.

## Open item-to-task register

Each item remains task-local. Completion of CFV1-004 does not satisfy a later
task's decision or evidence requirement.

| Open item | Current status | Next decision/evidence source | Task(s) and task-local blocker |
| --- | --- | --- | --- |
| Full principal/role/action/resource matrix and bootstrap | **OPEN / MISSING ADR** | Accepted amendment/new ADR plus audited negative authorization evidence | CFV1-007/008, 029–031; blocks privileged identity/control implementation, not unrelated Phase 1 fixtures |
| No-inheritance credential contract | **PROPOSED; MISSING accepted credential design** | Accepted boundary/secret ADR and secret-free contract fixtures | CFV1-007/008; blocks cross-domain fixtures. Secret manager/KMS delivery blocks CFV1-035 |
| Attempt RuntimeClass, enforcement, egress exceptions, numeric limits, cleanup verification, incident handling | **OPEN / MISSING detail** | Accepted [ADR-0006](../../ADR/0006-isolated-execution-attempts.md) extension and isolation evidence | CFV1-016, 020, 024, 041/045; no endpoint or allowlist is inferred |
| Backend/profile credential ownership, exact profile schema/assignment/endpoint/model, and model-data policy | **OPEN / MISSING detail** | Accepted ADR for bounded profile and data contract plus conformance evidence | CFV1-007–009, 016, 021–024, 031; no provider/model binding is inferred |
| Gate evaluators, exact inputs, evidence, failure and exception semantics | **OPEN / MISSING detail** | [ADR-0003](../../ADR/0003-gate-sequencing.md) amendment/new ADR and deterministic fixtures | CFV1-007/008, 016, 018, 023–028, 043–045 |
| Record schemas, ownership, storage implementation, tenant/key/object details, integrity, and recovery | **OPEN / MISSING detail** | [ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md) extension/new contract ADR and recovery evidence | CFV1-007/008, 016/017, 029, 032, 035/038 |
| Evidence and audit schemas, access, retention/deletion, export, and backup policy | **OPEN / MISSING policy** | Accepted policy ADRs with exact fields; no periods or KMS choices invented | CFV1-005, 007/010, 017, 029, 035/038, 040/041, 045/049 |
| Sensitive issue, prompt, patch, output, log, support, and export handling/redaction | **OPEN / MISSING policy** | Accepted data-handling and observability ADR/policy plus adversarial fixtures | CFV1-005, 007/008, 015/021, 029, 037, 040/041, 043/045 |
| Repository binding, publication protocol, concurrency, unknown-write reconciliation, and feedback authority | **OPEN / MISSING detail** | Accepted [ADR-0009](../../ADR/0009-repository-publication-and-human-review.md) extension | CFV1-007/008, 025–028, 043–045; does not alter human-only merge/closure |
| Production threat model, incident rules, supply-chain/security review, and release-blocking policy | **OPEN / MISSING** | Accepted policy and completed CFV1-041 evidence | CFV1-041, 042, 045/049; this proposal is not a release approval |

## Acceptance assessment

CFV1-004 is complete as a **bounded documentation proposal** because this
artifact:

- maps accepted authority without adding an endpoint, role permission,
  credential, secret, topology, numeric limit, retention period, incident
  policy, provider/model binding, or accepted security policy;
- states the no-credential-inheritance rule and the no-credential/no-host/
  default-deny execution baseline;
- preserves human-only merge and closure and all bounded role, gate, inference,
  publication, and operator authorities;
- provides the authority matrix, credential-domain matrix, threat-model
  outline, data/redaction boundary, separate audit/evidence proposal, and
  open-item-to-task register; and
- leaves the inventory's trust, credentials, and data-boundary decision at
  `MISSING — OPEN`.

This acceptance is only for the requested proposal artifact. It is not
implementation, production readiness, an accepted ADR, or policy closure.
