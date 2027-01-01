# Code Factory Thinktanks

This folder organizes the existing Code Factory exploration into focused
subthinktanks. These are the authoritative inputs for ADR derivation, including
accepted directions, open questions, and proposals; the discussion boundaries
and the unaccepted material are not approved architecture or implementation
plans.

The source session is the existing CodeFactory thinktank (`ReadMe.md`,
`Summary.md`, `Decisions.md`, and `Thoughts.md`). Its overall status is
**NOT IMPLEMENTED**. The subthinktanks summarize that source; they are not an
independent audit of the codebase.

## Subthinktanks

| Area | Focus | Associated ADRs (derived design context) |
| --- | --- | --- |
| [Ready intake](./ready-intake/README.md) | Eligibility, issue snapshots, reconciliation, and revocation | [0001](../ADR/0001-ready-intake-and-revocation.md) |
| [Domain planning](./domain-planning/README.md) | Work decomposition, domain ownership, dependencies, and conflicts | [0002](../ADR/0002-coordinated-domain-planning.md) |
| [Gates and evidence](./gates-and-evidence/README.md) | Preflight, Quality, revision-bound verdicts, and evidence | [0003](../ADR/0003-gate-sequencing.md), [0005](../ADR/0005-workflow-and-evidence-storage.md) |
| [Execution and recovery](./execution-and-recovery/README.md) | Agent execution, inference, isolation, retries, and recovery | [0004](../ADR/0004-workflow-runtime.md), [0005](../ADR/0005-workflow-and-evidence-storage.md), [0006](../ADR/0006-isolated-execution-attempts.md), [0007](../ADR/0007-inference-profiles-and-run-pinning.md), [0008](../ADR/0008-provider-neutral-identity-and-v1-roles.md), [0010](../ADR/0010-agent-definition-and-model-profile-boundary.md) |
| [PR feedback](./pr-feedback/README.md) | Publication, human review, comment triage, and rework routing | [0003](../ADR/0003-gate-sequencing.md), [0009](../ADR/0009-repository-publication-and-human-review.md) |
| [Platform contracts and traceability](./platform-contracts-and-traceability/README.md) | Module boundaries, APIs, workflow state, and trace ownership | [0005](../ADR/0005-workflow-and-evidence-storage.md), [0007](../ADR/0007-inference-profiles-and-run-pinning.md), [0008](../ADR/0008-provider-neutral-identity-and-v1-roles.md), [0009](../ADR/0009-repository-publication-and-human-review.md), [0010](../ADR/0010-agent-definition-and-model-profile-boundary.md) |
| [Operator access and operations](./operator-access-and-operations/README.md) | Roles, portal, authorization, observability, and tenancy | [0007](../ADR/0007-inference-profiles-and-run-pinning.md), [0008](../ADR/0008-provider-neutral-identity-and-v1-roles.md), [0010](../ADR/0010-agent-definition-and-model-profile-boundary.md) |
| [Prior feature assessment](./prior-feature-assessment/README.md) | Adopt-now, consider-later, and reject-for-V1 comparison of external Aro concepts | [0002](../ADR/0002-coordinated-domain-planning.md), [0003](../ADR/0003-gate-sequencing.md), [0004](../ADR/0004-workflow-runtime.md), [0005](../ADR/0005-workflow-and-evidence-storage.md), [0007](../ADR/0007-inference-profiles-and-run-pinning.md), [0010](../ADR/0010-agent-definition-and-model-profile-boundary.md) |

Each subthinktank has a summary, source decision status, workflow, and open
question. Discuss those questions one at a time; no subthinktank proposal is
considered accepted by being recorded here. Associated ADR links identify the
accepted architecture derived from this input. They do not change the thinktank
status of open or proposed material or imply implementation approval.

ADRs, not the plan, are the authoritative accepted-architecture source for the
delivery plan. The plan may add implementation detail derived from accepted ADR
scope and must label open or proposed dependencies rather than using itself as
architectural evidence.

## Source-status note

The source records GitHub Projects `Ready` and GraphQL polling as MVP choices,
while CF-P13 remains open for details such as snapshots and transition evidence.
Treat those exact MVP choices as recorded, but do not treat the broader CF-P13
proposal as resolved. Resolved design concepts remain **NOT IMPLEMENTED**.
