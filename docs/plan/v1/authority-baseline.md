# Code Factory V1 authority baseline

**Scope:** CFV1-001 — establish a source-cited map of ADRs 0001–0010, their
limits, candidate work, and originating thinktank references.

**Authority status:** This document records the current source hierarchy. It
does not accept proposals, resolve open decisions, approve implementation, or
change the status of any plan item. Code Factory remains **NOT IMPLEMENTED**.

## Reading the sources

1. [Thinktanks](../../thinktanks/README.md) are the inputs to ADR derivation;
   they contain decisions, partial decisions, proposals, and open questions.
2. [ADRs](../../ADR/README.md) are authoritative for accepted architecture,
   only within each ADR's stated decision and limitations.
3. The [V1 plan](README.md) and its
   [flat checklist](flat-implementation-plan.md) translate accepted scope into
   candidate delivery work. Plan details are not architectural evidence or
   implementation authorization.

In the map below, **accepted** means recorded by an ADR as an architecture
decision, not implemented or approved for implementation. **Open/partial**
means the originating thinktank or ADR explicitly leaves the matter unresolved
or only partly decided. **Proposed/deferred/rejected** preserves the assessment
status and is not promoted by its appearance in the plan. “Candidate work”
identifies relevant flat-plan rows only; it is not an authorization or a claim
that every detail in a row is already accepted.

## ADR authority and scope map

| ADR | Accepted architecture (bounded to the cited decision) | Scope limits, open or partial requirements | Originating thinktank evidence | Candidate flat-plan work (not approval) |
| --- | --- | --- | --- | --- |
| [0001 — Ready intake and revocation](../../ADR/0001-ready-intake-and-revocation.md#decision) | GitHub Projects `Ready` is the V1 eligibility signal; GraphQL polling is authoritative reconciliation; a webhook may accelerate discovery; one parent task is kept or resumed per issue. Leaving `Ready` quiesces work: before a PR exists, cancel without creating one; after a PR exists, stop and leave it unchanged. | Minimum Project/issue snapshot, transition evidence, reconciliation and invalidation contract, and provider-adapter details remain open. The source does not settle those details. | [Ready Intake — decision log](../../thinktanks/ready-intake/README.md#decision-log), [workflow](../../thinktanks/ready-intake/README.md#workflow), and [open questions](../../thinktanks/ready-intake/README.md#open-questions); source-status distinction in the [thinktank index](../../thinktanks/README.md#source-status-note). | CFV1-012 (close intake decisions), CFV1-013 (candidate intake implementation), CFV1-015 (validation). See the [flat checklist](flat-implementation-plan.md). |
| [0002 — Coordinated domain planning](../../ADR/0002-coordinated-domain-planning.md#decision) | A workflow orchestrator coordinates domain specialists; their owned plans expose dependencies and shared contracts; the orchestrator assembles one coherent plan set for Preflight. Coordination grants no gate authority. | V1 taxonomy and stable ownership are partial; assignment, backups, delegation, escalation, broader decomposition, and module/API boundaries remain open. | [Domain Planning — decision log](../../thinktanks/domain-planning/README.md#decision-log) and [open questions](../../thinktanks/domain-planning/README.md#open-questions); [Gates and Evidence](../../thinktanks/gates-and-evidence/README.md#workflow) records Preflight as a separate authority. | CFV1-012, CFV1-014 (candidate planning), CFV1-015. See the [flat checklist](flat-implementation-plan.md). |
| [0003 — Gate sequencing](../../ADR/0003-gate-sequencing.md#decision) | Preflight evaluates a coherent plan before matching execution; Quality validates executed work before PR publication; a passing integrated Quality result may proceed to publication; verdicts bind to relevant plan and exact patch/evidence revisions. | Evaluator identity, exact inputs, evidence, failure semantics, exceptions, APIs, and retention details remain open. The narrowly scoped accepted/active autonomous-policy sub-entry noted under CF-P18 does not resolve CF-P18 as a whole. | [Gates and Evidence — decision log](../../thinktanks/gates-and-evidence/README.md#decision-log) and [open questions](../../thinktanks/gates-and-evidence/README.md#open-questions). Prior Feature Assessment items 1 and 3 remain proposals; see [proposal dispositions](#prior-feature-assessment-proposals). | CFV1-016 (close dependencies), CFV1-018 (candidate gate implementation), CFV1-023–024 (evidence and validation). See the [flat checklist](flat-implementation-plan.md). |
| [0004 — Workflow runtime](../../ADR/0004-workflow-runtime.md#decision) | LangGraph executes agents/graphs; Temporal on Kubernetes is the durable workflow control plane and dispatches bounded LangGraph activities, not graph nodes or individual agents. | Deployment/service boundaries, configuration, recovery guarantees, retry classifications/limits, and detailed runtime security remain open. The broader runtime proposal is not accepted wholesale. | [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log) and [open questions](../../thinktanks/execution-and-recovery/README.md#open-questions). Prior Feature Assessment item 2 is a proposal, not part of this runtime decision; see [proposal dispositions](#prior-feature-assessment-proposals). | CFV1-016, CFV1-019 (candidate runtime), CFV1-022, CFV1-024. See the [flat checklist](flat-implementation-plan.md). |
| [0005 — Workflow and evidence storage](../../ADR/0005-workflow-and-evidence-storage.md#decision) | PostgreSQL holds structured workflow state/evidence metadata; S3-compatible storage holds large evidence artifacts linked by stable references and hashes; artifact and audit retention are separate; storage is encrypted and backed up, with tenant access scoped in APIs/object keys. | Schemas, serialization, providers, ownership, retention periods, key management, backup schedules, recovery objectives, topology, service boundaries, and object-key format remain open. Digest-bound provenance is a separate proposal. | [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log), [Gates and Evidence — decision log](../../thinktanks/gates-and-evidence/README.md#decision-log), and [Platform Contracts and Traceability — decision log](../../thinktanks/platform-contracts-and-traceability/README.md#decision-log). Prior Feature Assessment item 4 remains proposed; see [proposal dispositions](#prior-feature-assessment-proposals). | CFV1-016, CFV1-017 (candidate storage), CFV1-038 (recovery validation). See the [flat checklist](flat-implementation-plan.md). |
| [0006 — Isolated execution attempts](../../ADR/0006-isolated-execution-attempts.md#decision) | Each accepted attempt uses an ephemeral Kubernetes Job with Kata Containers, non-root/no host mounts/no worker credentials, default-deny egress, an attempt-scoped workspace, bounded resources, and cleanup. | RuntimeClass and cluster configuration, enforcement/verification, egress allowlists, numeric limits, incident handling, and detailed isolation policy remain open. | [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log) and [open questions](../../thinktanks/execution-and-recovery/README.md#open-questions). | CFV1-016, CFV1-020 (candidate isolated execution), CFV1-024. See the [flat checklist](flat-implementation-plan.md). |
| [0007 — Inference profiles and run pinning](../../ADR/0007-inference-profiles-and-run-pinning.md#decision) | V1 uses locally hosted llama.cpp API endpoint(s) through a Model Gateway; agent types bind to named, versioned profiles; each run pins its mapping, retained across retries/resumes; profile changes affect new runs; no silent cross-provider fallback. Additional external providers are not selected for V1. | Profile schema/content, exact assignments, model/endpoint/deployment, activation contracts, and operational details remain open. Autonomous model ranking/selection is rejected for V1 by the Prior Feature Assessment; that disposition is not an authorization for a different selector. | [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log) and [open questions](../../thinktanks/execution-and-recovery/README.md#open-questions); [Operator Access and Operations — decision log](../../thinktanks/operator-access-and-operations/README.md#decision-log). Prior Feature Assessment items 4 and 9 are respectively proposed and rejected for V1; see [proposal dispositions](#prior-feature-assessment-proposals). | CFV1-016, CFV1-021 (candidate gateway/profile integration), CFV1-024. See the [flat checklist](flat-implementation-plan.md). |
| [0008 — Provider-neutral identity and V1 roles](../../ADR/0008-provider-neutral-identity-and-v1-roles.md#decision) | Provider-neutral identity with GitHub OAuth as the V1 sign-in adapter; Code Factory owns RBAC and API authorization. A Platform Administrator grants/revokes roles, with an audited one-time out-of-band first-admin bootstrap. Model Profile Operator can manage profiles but not provider secrets, RBAC, privileges, or cluster control. | Full role/permission matrix, principal mapping, broader administrator permissions, bootstrap procedure, Developer/Project Manager permissions, and other identity/API contracts remain open. GitHub claims do not grant Code Factory authorization; this does not approve other sign-in providers. | [Operator Access and Operations — decision log](../../thinktanks/operator-access-and-operations/README.md#decision-log) and [open questions](../../thinktanks/operator-access-and-operations/README.md#open-questions); [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log). | CFV1-029 (close identity/operations decisions), CFV1-030 (candidate identity/RBAC), CFV1-031 (candidate profile controls). See the [flat checklist](flat-implementation-plan.md). |
| [0009 — Repository publication and human review](../../ADR/0009-repository-publication-and-human-review.md#decision) | Use a provider-neutral repository/PR adapter; GitHub is preferred first for GitHub-hosted targets, but binding is open. Publish only after integrated Quality passes; feedback is tied to reviewed PR/patch revision; humans retain merge and issue-closure authority. | Provider/repository binding, adapter/API and publication protocols, concurrency, feedback disposition/scope authority, and detailed closure rules remain open. No automated merge or closure is authorized. | [PR Feedback — decision log](../../thinktanks/pr-feedback/README.md#decision-log) and [open questions](../../thinktanks/pr-feedback/README.md#open-questions); [Platform Contracts and Traceability — decision log](../../thinktanks/platform-contracts-and-traceability/README.md#decision-log). | CFV1-025 (close decisions), CFV1-026 (candidate publication), CFV1-027–028 (feedback and validation). See the [flat checklist](flat-implementation-plan.md). |
| [0010 — Agent definition and model profile boundary](../../ADR/0010-agent-definition-and-model-profile-boundary.md#decision) | Version agent graph configuration separately from model profiles. The definition boundary includes nodes/edges, instructions, tool bindings, and input/output contracts; model/endpoint assignments belong to profiles, whose run pinning is specified in ADR-0007. | Definition lifecycle, authorization, activation, service/API and deployment boundaries remain open. Preview-only mockup controls are not implementation decisions. Digest binding and task-run-pinned tool/procedure bundles remain proposals. | [Operator Access and Operations — decision log](../../thinktanks/operator-access-and-operations/README.md#decision-log); [Execution and Recovery — decision log](../../thinktanks/execution-and-recovery/README.md#decision-log); [Platform Contracts and Traceability — decision log](../../thinktanks/platform-contracts-and-traceability/README.md#decision-log). Prior Feature Assessment items 4 and 6 remain proposed/deferred; see [proposal dispositions](#prior-feature-assessment-proposals). | CFV1-007 (candidate contract foundations), CFV1-029, CFV1-031 (candidate lifecycle/control work). See the [flat checklist](flat-implementation-plan.md). |

## Open and partial originating thinktank requirements

These are source-status summaries, not decisions made by this baseline. The
linked thinktank sections retain the detailed statements and their originating
CF-P identifiers where supplied.

| Thinktank | Recorded status that remains open or partial | Source |
| --- | --- | --- |
| Ready intake | CF-P06 and CF-P13 remain open: provider-adapter details, minimum snapshots, transition evidence, and invalidation/reconciliation specifics. | [Decision log](../../thinktanks/ready-intake/README.md#decision-log), [open questions](../../thinktanks/ready-intake/README.md#open-questions) |
| Domain planning | CF-P14 is partial: taxonomy/stable ownership are recorded, but assignments, backups, delegation, and escalation remain unresolved; CF-P01 remains open. | [Decision log](../../thinktanks/domain-planning/README.md#decision-log), [open questions](../../thinktanks/domain-planning/README.md#open-questions) |
| Gates and evidence | CF-P02 and CF-P15 remain open for verdict inputs, evaluators, evidence, failure semantics, and exception authority. CF-P18 remains open for evidence/audit retention; its narrowly scoped accepted/active sub-entry does not resolve the parent proposal. | [Decision log](../../thinktanks/gates-and-evidence/README.md#decision-log), [open questions](../../thinktanks/gates-and-evidence/README.md#open-questions) |
| Execution and recovery | Retry classification/budgets, recovery, schemas/providers, deployment topology, key management, backup/recovery targets, data handling, profile contents/assignments, detailed isolation/runtime policy, and remaining CF-P08/P11/P16/P17/P19 proposal scope remain unresolved. Narrowly scoped autonomous-policy sub-entries under CF-P11 and CF-P16 do not resolve their parent proposals. | [Decision log](../../thinktanks/execution-and-recovery/README.md#decision-log), [open questions](../../thinktanks/execution-and-recovery/README.md#open-questions) |
| Platform contracts and traceability | CF-P03, CF-P05, and CF-P07 remain open for record ownership, replaceability, APIs, and configuration boundaries; proposed logical modules do not establish deployment topology. | [Decision log](../../thinktanks/platform-contracts-and-traceability/README.md#decision-log), [open questions](../../thinktanks/platform-contracts-and-traceability/README.md#open-questions) |
| Operator access and operations | CF-P09, CF-P10, and CF-P20–P22 remain open. Role matrix/principal mapping, broader permissions, bootstrap details, telemetry/SLOs, quotas, tenant policy, and definition lifecycle remain unresolved where stated. Mockup confirmations are not live-system decisions except for the separately recorded ADR-0010 boundary and ADR-0008 role/identity decisions. | [Decision log](../../thinktanks/operator-access-and-operations/README.md#decision-log), [open questions](../../thinktanks/operator-access-and-operations/README.md#open-questions) |
| PR feedback | CF-P04 and CF-P12 remain open for feedback disposition, repository/PR contracts, publication protocol, concurrency, and closure details; repository binding and scope-change authority are unresolved. | [Decision log](../../thinktanks/pr-feedback/README.md#decision-log), [open questions](../../thinktanks/pr-feedback/README.md#open-questions) |

The [thinktank index](../../thinktanks/README.md) identifies its underlying
source session as `ReadMe.md`, `Summary.md`, `Decisions.md`, and `Thoughts.md`.
Those session files are not included among the local thinktank documents
reviewed for this baseline; source citations therefore point to the checked-in
subthinktank summaries and the ADRs, not to an independently re-verified
session transcript.

## Prior Feature Assessment proposals

The [Prior Feature Assessment](../../thinktanks/prior-feature-assessment/README.md)
is **PROPOSED / EXPLORING / NOT IMPLEMENTED**. “Adopt now” means evaluate in
normal decision review, not accepted architecture. These dispositions remain
distinct from the decisions in related ADRs.

| Assessment item | Source disposition and authority boundary |
| --- | --- |
| 1. Validation/implementation-gate register | **Adopt-now proposal.** ADR-0003 accepts gate sequencing, not this register. [Source](../../thinktanks/prior-feature-assessment/README.md#1-validationimplementation-gate-register) |
| 2. Versioned deterministic orchestration regression corpus | **Adopt-now proposal.** ADR-0004 accepts runtime responsibilities, not a corpus or its result contract. [Source](../../thinktanks/prior-feature-assessment/README.md#2-versioned-deterministic-orchestration-regression-corpus) |
| 3. Output-specific evidence templates and criteria-specific Quality judging | **Adopt-now proposal.** ADR-0003 does not settle evidence schemas or criterion-level judging. [Source](../../thinktanks/prior-feature-assessment/README.md#3-output-specific-evidence-templates-plus-criteria-specific-quality-judging) |
| 4. Digest-bound provenance/integrity for definitions, tools, and activated profiles | **Adopt-now proposal, not settled by ADR-0005/0007/0010.** [Source](../../thinktanks/prior-feature-assessment/README.md#4-digest-bound-provenance-and-integrity-for-agent-definitions-tool-bundles-and-activated-model-profiles) |
| 5. Capability-gap log with governed improvement proposals | **Consider-later/deferred.** No accepted ADR establishes this lifecycle. [Source](../../thinktanks/prior-feature-assessment/README.md#5-capability-gap-log-with-governed-improvement-proposals) |
| 6. Task-scoped immutable procedures/skills | **Consider-later/deferred.** The configuration boundary in ADR-0010 does not accept a procedures/skills lifecycle. [Source](../../thinktanks/prior-feature-assessment/README.md#6-task-scoped-immutable-proceduresskills) |
| 7. Interactive pre-dispatch planning | **Assessment rejects for V1.** ADR-0002/0003 do not establish an additional conversational stage. [Source](../../thinktanks/prior-feature-assessment/README.md#7-interactive-pre-dispatch-planning) |
| 8. `NO_RIGHT_FIT` fallback | **Assessment rejects for V1.** This remains an assessment disposition, not a new ADR decision; missing ownership/escalation details remain open. [Source](../../thinktanks/prior-feature-assessment/README.md#8-no_right_fit-fallback) |
| 9. Autonomous model ranking/selection | **Assessment rejects for V1**, consistent with ADR-0007's operator-activated profile boundary. [Source](../../thinktanks/prior-feature-assessment/README.md#9-autonomous-model-rankingselection) |

Mockup-specific presentation directions in
[Operator Access and Operations](../../thinktanks/operator-access-and-operations/README.md#decision-log)
remain mockup scope unless an ADR explicitly records a broader boundary.
External Aro references in the assessment are comparison material, not
Code Factory authority.

## CFV1-001 acceptance assessment

**Assessment: meets the stated CFV1-001 criterion for the checked-in ADR and
thinktank scope.** All ten ADRs are mapped to their bounded decisions,
limitations, originating thinktank evidence, and relevant candidate checklist
rows. Open/partial statuses and all nine Prior Feature Assessment dispositions
are source-linked. No plan item or thinktank proposal is presented as accepted
architecture.

**Evidence limitation:** the thinktank index names an underlying source
session, but those four session files are not present in the local thinktank
material reviewed here. This baseline does not claim independent verification
against that transcript. The source index and checked-in subthinktank
summaries remain the cited origin for this mapping. The checklist row remains
`PENDING` until its owner records status; this document neither edits that row
nor approves implementation.
