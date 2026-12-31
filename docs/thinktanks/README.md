# Code Factory Thinktanks

This folder organizes the existing Code Factory exploration into focused
subthinktanks. These are **proposed discussion boundaries**, not approved
architecture or implementation plans.

The source session is the existing CodeFactory thinktank (`ReadMe.md`,
`Summary.md`, `Decisions.md`, and `Thoughts.md`). Its overall status is
**NOT IMPLEMENTED**. The subthinktanks summarize that source; they are not an
independent audit of the codebase.

## Subthinktanks

| Area | Focus |
| --- | --- |
| [Ready intake](./ready-intake/README.md) | Eligibility, issue snapshots, reconciliation, and revocation |
| [Domain planning](./domain-planning/README.md) | Work decomposition, domain ownership, dependencies, and conflicts |
| [Gates and evidence](./gates-and-evidence/README.md) | Preflight, Quality, revision-bound verdicts, and evidence |
| [Execution and recovery](./execution-and-recovery/README.md) | Agent execution, inference, isolation, retries, and recovery |
| [PR feedback](./pr-feedback/README.md) | Publication, human review, comment triage, and rework routing |
| [Platform contracts and traceability](./platform-contracts-and-traceability/README.md) | Module boundaries, APIs, workflow state, and trace ownership |
| [Operator access and operations](./operator-access-and-operations/README.md) | Roles, portal, authorization, observability, and tenancy |

Each subthinktank has a summary, source decision status, workflow, and open
question. Discuss those questions one at a time; no subthinktank proposal is
considered accepted by being recorded here.

## Source-status note

The source records GitHub Projects `Ready` and GraphQL polling as MVP choices,
while CF-P13 remains open for details such as snapshots and transition evidence.
Treat those exact MVP choices as recorded, but do not treat the broader CF-P13
proposal as resolved. Resolved design concepts remain **NOT IMPLEMENTED**.
