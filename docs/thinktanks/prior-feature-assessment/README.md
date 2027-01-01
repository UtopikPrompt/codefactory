# Prior Feature Assessment

## Status and authority

**PROPOSED / EXPLORING / NOT IMPLEMENTED.** This is a Code Factory feature
assessment and an authoritative input to ADR derivation for the decisions it
records, proposes, or leaves open. It is not an implementation decision, ADR,
or plan. “Adopt now” means evaluate the proposal during normal decision review;
it does not add architecture to the plan or authorize implementation.

External Aro material is identified throughout as **`mockup/aro-control-plane`**.
It is a composite label for the linked Aro repositories, all of which are
**proposed/exploring and non-authoritative** for Code Factory. Current behavior
in an external repository is evidence for comparison only: it does not establish
Code Factory requirements, approval, safety, or precedence.

## Recommendation summary

| Disposition | Features | Associated ADRs (design context only) |
| --- | --- | --- |
| Adopt now | 1. Validation/implementation-gate register; 2. versioned deterministic orchestration regression corpus; 3. output-specific evidence templates plus criteria-specific Quality judging; 4. digest-bound provenance/integrity for agent definitions, tool bundles, and activated model profiles | 1. [0003](../../ADR/0003-gate-sequencing.md); 2. [0004](../../ADR/0004-workflow-runtime.md); 3. [0003](../../ADR/0003-gate-sequencing.md); 4. [0005](../../ADR/0005-workflow-and-evidence-storage.md), [0007](../../ADR/0007-inference-profiles-and-run-pinning.md), [0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md) |
| Consider later | 5. capability-gap log with governed improvement proposals; 6. task-scoped immutable procedures/skills | 5. —; 6. [0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md) |
| Reject for V1 | 7. interactive pre-dispatch planning; 8. `NO_RIGHT_FIT` fallback; 9. autonomous model ranking/selection | 7. [0002](../../ADR/0002-coordinated-domain-planning.md), [0003](../../ADR/0003-gate-sequencing.md); 8. [0002](../../ADR/0002-coordinated-domain-planning.md); 9. [0007](../../ADR/0007-inference-profiles-and-run-pinning.md) |

These links are to accepted architecture that is related to the assessment.
They do not make an assessment proposal accepted, alter a
reject/consider-later disposition, or change any ADR or thinktank source
status. The plan must not be cited as evidence for architecture.

## Adopt now

### 1. Validation/implementation-gate register

- **CodeFactory fit:** Strong. Every unresolved implementation dependency needs
  an explicit owner, decision state, source, blocker, validation method, and
  implementation entry condition. The assessment proposes a register as a way
  to expose those dependencies without changing their authority.
- **Current status:** ADR-0003 accepts gate sequencing, while its associated
  thinktank leaves evaluator, evidence, exception, and retention details open
  ([ADR-0003](../../ADR/0003-gate-sequencing.md);
  [Gates and Evidence](../gates-and-evidence/README.md)). No accepted ADR
  establishes this register.
- **Value:** Prevents proposed choices from becoming implicit approvals, makes
  blocked work visible, and supplies auditable entry/exit evidence for delivery
  phases.
- **Risks/constraints:** A stale register can create false confidence; register
  ownership, schema version, decision citations, and synchronization with ADRs
  are therefore required. The register must not issue decisions or replace
  human authorization.
- **Recommendation:** Add a V1 register before implementation planning. Each row
  should bind a work package to prerequisites, authority, evidence, current
  state (`OPEN`, `APPROVED`, `BLOCKED`, `SATISFIED`), and superseding revisions.

### 2. Versioned deterministic orchestration regression corpus

- **CodeFactory fit:** Strong. The V1 lifecycle depends on exact ordering,
  revision matching, recovery, and concurrency behavior described by the
  thinktanks ([Execution and Recovery](../execution-and-recovery/README.md);
  [PR Feedback](../pr-feedback/README.md)). A versioned corpus could exercise
  those contracts independently of a chosen model's prose.
- **Current status:** ADR-0004 accepts the runtime choice but does not establish
  a deterministic scenario catalog, corpus version, or expected machine-readable
  result contract ([ADR-0004](../../ADR/0004-workflow-runtime.md)). Those
  remain a proposal. In `mockup/aro-control-plane`, the manual catalog and live
  runner demonstrate useful scenario structure, while the repository itself
  says deterministic extension-host coverage remains proposed
  ([regression catalog](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/testing/regression-prompts.md),
  [validation plan](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/testing/testing-and-validation.md#L9-L28),
  [runner](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/testing/regression-runner.md)).
- **Value:** Makes orchestration regressions repeatable across runtime and
  profile changes, exposes ordering and revision-boundary failures, and creates
  durable acceptance evidence.
- **Risks/constraints:** Live-model variability must not be mistaken for a
  deterministic product assertion. Pin corpus, fixtures, policy, tool-bundle,
  profile, and expected-state versions; isolate external providers behind
  deterministic test seams; record `NOT_RUN` and environment-blocked cases rather
  than treating them as passes.
- **Recommendation:** Adopt a versioned corpus for V1 contract and recovery
  scenarios, including expected state transitions and evidence bindings. Treat
  live-host/model scenarios as a separate, explicitly non-deterministic layer.

### 3. Output-specific evidence templates plus criteria-specific Quality judging

- **CodeFactory fit:** Strong. Quality already applies to exact patches and
  evidence
  ([ADR-0003](../../ADR/0003-gate-sequencing.md)).
- **Current status:** The Gates and Evidence thinktank leaves exact evidence
  and verdict details open; ADR-0003 deliberately does not settle output-type
  schemas or criterion-by-criterion verdicts
  ([Gates and Evidence](../gates-and-evidence/README.md);
  [ADR-0003](../../ADR/0003-gate-sequencing.md)). `mockup/aro-control-plane` shows
  a criteria-led, actual-evidence Quality review pattern
  ([Quality Judge](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/agents/QualityJudge.agent.md#L13-L31),
  [verdict contract](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/agents/QualityJudge.agent.md#L44-L83)).
- **Value:** Makes evidence completeness testable before the gate, maps every
  acceptance criterion to observed proof, and reduces prose-only approvals.
- **Risks/constraints:** A template must not force irrelevant evidence or hide
  absent criterion coverage. Preserve structured `PASS`, `FAIL`, `NOT_RUN`, and
  `ERROR` semantics, attach artifact digests, and allow explicit
  `not-applicable` only with recorded rationale and authority.
- **Recommendation:** Define evidence templates for code, configuration,
  documentation, operational, and failure/recovery outputs. Quality must return
  one result and evidence reference per criterion before any aggregate verdict.

### 4. Digest-bound provenance and integrity for agent definitions, tool bundles, and activated model profiles

- **CodeFactory fit:** Strong. Current design already separates versioned
  agent-graph configuration from model profiles and pins profile versions per
  run ([ADR-0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md);
  [ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md)). Evidence
  artifacts are linked with stable references and hashes
  ([ADR-0005](../../ADR/0005-workflow-and-evidence-storage.md)).
- **Current status:** Partial. Versions and run pinning are directed, but the
  required records do not yet bind cryptographic digests of agent definitions,
  tool bundles, activated profiles, or the composition used by an attempt.
  `mockup/aro-control-plane` uses result/route hashes and versioned manifests,
  but that is not evidence of this complete Code Factory integrity boundary
  ([approved flow](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/approved-execution-flow.md#L275-L280),
  [agent-plugin validation](https://github.com/UtopikPrompt/aro-agents-for-copilot/blob/main/scripts/validate.mjs),
  [skills distribution](https://github.com/UtopikPrompt/aro-skills-for-copilot/blob/main/README.md#L1-L15)).
- **Value:** Permits a reviewer to reconstruct exactly which instructions,
  tools, profile, model endpoint assignment, and run inputs governed an
  attempt; detects unreviewed drift; and makes profile rollback auditable.
- **Risks/constraints:** Digesting bytes is insufficient without signed or
  otherwise trusted publication, canonicalization, activation authority,
  dependency-closure rules, and retention of the referenced content. Secrets
  must never be included in a digest-bound definition.
- **Recommendation:** Make the run manifest include canonical digests for the
  activated agent definition, each resolved tool bundle, profile, and policy
  revision. Enforce digest verification before dispatch and record the verified
  manifest on attempts and verdicts.

## Consider later

### 5. Capability-gap log with governed improvement proposals

- **CodeFactory fit:** Moderate after V1 contracts stabilize. A structured record
  could reveal recurring unsupported domains without letting them mutate
  permissions or gate policy. This is only an assessment proposal; the
  thinktank's bounded-evolution entry does not accept the proposal
  ([Execution and Recovery](../execution-and-recovery/README.md)).
- **Current status:** The thinktanks discuss blockers, rework, and a partial V1
  domain taxonomy, but no accepted ADR establishes a governed capability-gap
  lifecycle ([Domain Planning](../domain-planning/README.md)). In
  `mockup/aro-control-plane`, missing-agent requests and an evolution roadmap
  provide examples, not Code Factory authority
  ([missing-agent request behavior](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/technical-overview.md#L82-L92),
  [request template](https://github.com/UtopikPrompt/aro-agents-for-copilot/blob/main/.github/ISSUE_TEMPLATE/agent-request.yml),
  [evolution roadmap](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/self-improvement-roadmap.md)).
- **Value:** Converts repeated gaps into privacy-bounded, deduplicated,
  evidence-backed proposals and gives operators a measurable improvement
  backlog.
- **Risks/constraints:** Telemetry could contain sensitive task data; repeated
  failures could be misread as missing capability; proposals could become
  shadow approvals. Require redaction, aggregation thresholds, human ownership,
  explicit proposal approval, and rollback.
- **Recommendation:** Consider after V1 has stable blocker categories and
  sufficient audited outcomes. Keep recording, proposal, approval, activation,
  and observation as separate states.

### 6. Task-scoped immutable procedures/skills

- **CodeFactory fit:** Potentially high for regulated, repeatable work, but not
  until agent-definition, tool, schema, and activation lifecycles are settled.
  Versioned graph configuration currently includes instructions and tool
  bindings (`docs/ADR/0010-agent-definition-and-model-profile-boundary.md:18-27`).
- **Current status:** Code Factory has no procedure/skill activation record.
  `mockup/aro-control-plane` distributes reusable skill files as a separate
  plugin surface ([skills repository](https://github.com/UtopikPrompt/aro-skills-for-copilot),
  [task-specific skill example](https://github.com/UtopikPrompt/aro-skills-for-copilot/blob/main/skills/release-contract-preflight/SKILL.md)).
- **Value:** Could reduce prompt drift, make procedures reviewable, and allow
  tasks to pin only the methods and tools they require.
- **Risks/constraints:** Immutable procedure snapshots add lifecycle, signature,
  compatibility, dependency, revocation, and conflict-resolution obligations.
  Task-local overrides can undermine a reviewed baseline; mutable dependencies
  can make a version label non-reproducible.
- **Recommendation:** Revisit after digest-bound definitions and tool bundles
  exist. Start as opt-in, task-run-pinned reference material without authority
  to change scope, gates, permissions, or publication policy.

## Reject for V1

### 7. Interactive pre-dispatch planning

- **CodeFactory fit:** Poor for V1. Coordinated domain planning and the
  independent Preflight decision are already explicit workflow stages
  ([Domain Planning](../domain-planning/README.md);
  [Gates and Evidence](../gates-and-evidence/README.md);
  [ADR-0002](../../ADR/0002-coordinated-domain-planning.md);
  [ADR-0003](../../ADR/0003-gate-sequencing.md)). Inserting an interactive model conversation
  before every dispatch would duplicate that authority.
- **Current status:** `mockup/aro-control-plane` uses competitive read-only
  planning and preflight for consequential work, including interactive
  revisions ([execution flow](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/approved-execution-flow.md#L194-L239)).
  Code Factory has no approval for an additional conversational stage.
- **Value:** Can clarify uncertainty in an open-ended assistant.
- **Risks/constraints:** Adds nondeterministic latency, inconsistent operator
  experience, hidden state, and ambiguity between planning, plan approval, and
  execution. It can bypass revision-bound records or pressure operators into
  informal approval.
- **Recommendation:** **Reject for V1.** Resolve material inputs in planning,
  then submit one immutable revision to Preflight. If a later improvement is
  considered, make operator interaction an explicit, auditable plan revision,
  not a hidden dispatch conversation.

### 8. `NO_RIGHT_FIT` fallback

- **CodeFactory fit:** Weak for V1. Existing domain ownership requires named
  owners and routes missing ownership to explicit escalation or blocking, not
  an unapproved generalist fallback (`docs/thinktanks/domain-planning/README.md:11-26`).
- **Current status:** `mockup/aro-control-plane` can record a
  privacy-safe `NO_RIGHT_FIT` request and also uses a generalist last resort
  ([repository README](https://github.com/UtopikPrompt/aro-mgmt-for-copilot#how-aro-works),
  [technical overview](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/technical-overview.md#L82-L92)).
  Neither behavior is a Code Factory contract.
- **Value:** Prevents dead ends and can collect useful capability evidence.
- **Risks/constraints:** A fallback can silently lower specialization, security,
  or verification quality. Recording `NO_RIGHT_FIT` can also be mistaken for
  automatic execution authorization or expose sensitive task context.
- **Recommendation:** **Reject for V1.** Block with the exact missing capability,
  affected criteria, and required human decision. A capability-gap record may be
  considered later under item 5, but must not dispatch a fallback.

### 9. Autonomous model ranking/selection

- **CodeFactory fit:** In conflict with the V1 profile boundary. Agents cannot
  choose arbitrary providers, endpoints, or models; a run pins operator-activated
  profile versions, and unavailable providers fail unless an approved profile
  defines an alternative ([ADR-0007](../../ADR/0007-inference-profiles-and-run-pinning.md);
  [Execution and Recovery](../execution-and-recovery/README.md)).
- **Current status:** `mockup/aro-control-plane` dynamically ranks eligible
  models from quality and benchmark evidence and owns task-to-model selection
  ([execution flow](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/approved-execution-flow.md#L241-L273),
  [technical overview](https://github.com/UtopikPrompt/aro-mgmt-for-copilot/blob/main/docs/technical-overview.md#L41-L56)).
  Code Factory's approved direction deliberately does not select this behavior.
- **Value:** May optimize cost or quality and adapt to changing model
  availability in an assistant environment.
- **Risks/constraints:** Ranking feedback can be sparse, biased, non-portable,
  stale, or privacy-sensitive. Automatic selection weakens reproducibility,
  operator approval, and accountability and conflicts with run-pinned profile
  activation.
- **Recommendation:** **Reject for V1.** Keep autonomous selection outside the
  orchestrator. Operators may create, test, activate, and roll back approved
  profiles; any later ranking experiment must still resolve to an authorized
  profile version before dispatch.

## Source note

Local evidence is cited from thinktanks or accepted ADRs; the plan is not an
evidentiary source for Code Factory architecture. External links are relevant
comparison material under `mockup/aro-control-plane`; they are **proposed or
exploratory and non-authoritative**. None of these recommendations changes
existing thinktank, ADR, plan, or implementation status.
