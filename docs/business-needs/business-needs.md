# Code Factory Business Needs

**Status: DRAFT / SOURCE-DERIVED / NOT APPROVED.** This document distills the
existing Code Factory thinktank. It is not validated stakeholder research, an
approved requirements baseline, or implementation approval. The source marks
Code Factory **NOT IMPLEMENTED**.

The current V1 scope direction includes every feature area in the thinktank,
including areas the original source classified as deferred or production
scope. This expands the delivery scope; it does not resolve the related
proposals or approve their implementation.

## Purpose

The supplied concept is to take a software task already marked `READY` and
produce a validated patch for human review. The workflow concept includes
planning, a Preflight decision before execution, Quality validation before PR
publication, and a return path for human review feedback (CF-D01 through
CF-D04).

## Business needs

The needs below are derived from the source. “Recorded” means the thinktank
contains that concept or V1 decision; it does not mean stakeholders validated
it or the system implements it.

| ID | Business need | Source basis and status |
| --- | --- | --- |
| BN-01 | Start work only from an explicitly eligible `READY` task; do not infer readiness inside the Factory. | V1 records GitHub Projects `Ready` as the eligibility source. CF-P13 remains open for intake details. |
| BN-02 | Preserve the issue context and distinguish one parent task from its revisions, so repeated or changed source events do not silently create or overwrite work. | V1 records one parent task per issue and separate retry revisions; minimum snapshot and transition evidence remain open (CF-P03, CF-P13). |
| BN-03 | Make cross-domain work, dependencies, owners, and shared contracts visible before execution. | Domain planning is a resolved concept, not implementation (CF-D01). CF-P01 is open; CF-P14 is partial, with taxonomy recorded and assignment/escalation details open. |
| BN-04 | Prevent execution unless the matching plan has passed Preflight. | Resolved design concept, not implemented (CF-D02); detailed gate contracts remain open (CF-P02, CF-P15). |
| BN-05 | Validate the exact patch and its evidence before publishing it for human review. | Resolved design concept, not implemented (CF-D03); evidence, evaluator, and failure contracts remain open (CF-P02, CF-P15, CF-P18). |
| BN-06 | Return human PR feedback for triage and adjustment without treating every comment as authorization for new scope. | Resolved feedback-loop concept, not implemented (CF-D04); V1 merge and issue closure remain human-authorized and are not automated. Feedback disposition and adapter details remain open (CF-P04, CF-P12). |
| BN-07 | Keep enough revision-linked traceability to explain what was requested, accepted, validated, published, and changed after review. | PostgreSQL and S3-compatible artifact storage are selected; evidence and audit retention remain separate. Record ownership, integrity, and exact retention periods remain open (CF-P03, CF-P18). |
| BN-08 | Distinguish infrastructure recovery from application rework, bound retries, and preserve blockers rather than presenting unknown outcomes as success. | LangGraph plus Temporal on Kubernetes is the confirmed V1 runtime choice; retry classes and budgets remain open (CF-P08, CF-P11, CF-P19). CF-P11 also has a separately scoped autonomous-policy sub-entry recorded ACCEPTED / ACTIVE. |
| BN-09 | Keep issue intake, agent execution, gate verdicts, inference, repository access, and PR publication within explicit authority boundaries. | V1 RBAC is Code Factory-owned and API-enforced; Platform Administrator and Model Profile Operator boundaries are partly confirmed. The full role matrix and other security controls remain open. |
| BN-10 | Give operators appropriate status visibility and controlled operational access without bypassing workflow gates. | The Management Portal/API is the authorized control surface. Tenant scope is enforced in APIs and storage object keys; numeric SLOs, quotas, broader tenant policy, and remaining role details are open. |

## Actors evidenced in the source

- **Issue user / Issue Manager:** The V1 record assigns responsibility around
  setting or revoking Project `Ready`; exact actor authorization and the
  relationship between the issue user and Issue Manager need careful
  reconciliation.
- **Human PR reviewer:** Reviews the published patch and can return feedback.
- **Developer / Project Manager:** A proposed role under CF-P09; its V1 status
  and permissions remain open.
- **Platform Administrator:** Confirmed V1 authority to grant and revoke
  internal Code Factory role assignments through the Management Portal and
  authorized Code Factory APIs; changes are audited. The first Platform
  Administrator is assigned out of band once, with the bootstrap recorded.
  Broader platform permissions and the exact bootstrap procedure remain open.
- **Model Profile Operator:** Confirmed V1 role for model-profile changes,
  separate from broader platform administration. It can create, test, activate,
  and roll back profiles, but cannot access provider secrets, administer RBAC,
  or control the cluster. The Platform Administrator grants and revokes this
  role; profile operators cannot assign privileges.

These are source terms, not a complete stakeholder map. The source does not
provide validated personas, organizational ownership, or decision approvers.

## Original V1 scope record

- **Starting condition:** A task is already `READY`; upstream intake policy is
  not inferred by Code Factory.
- **Intended result:** A validated patch presented for human review. The
  recorded V1 scope does not automate merge or issue closure.
- **Authority:** Gate verdicts, human scope decisions, and merge authority are
  distinct from orchestration and model inference.
- **Originally deferred or unresolved:** Provider-neutral support, Temporal,
  broad multi-tenancy, Model Gateway implementation, portal authorization, and
  numeric service/retry targets. These remain in the source record as its
  earlier V1 baseline.

## Current V1 scope direction

The current direction is to deliver all source feature areas in V1, including
provider support, durable workflow, Model Gateway, portal and authorization,
evidence retention, observability, tenancy, and cost/quota controls. This is a
scope instruction, not approval of the proposed module, provider, or policy
choices. Confirmed V1 technology choices include the runtime, storage,
execution isolation, and initial inference backend; remaining technology and
policy choices stay open until decided.

V1 uses a provider-neutral repository/PR adapter, with GitHub as the preferred
first adapter for GitHub-hosted targets; the configured target binding remains
open. Publish only after integrated Quality passes. Humans retain merge and
issue-closure authority; neither is automated in V1.

The V1 runtime choice is confirmed: LangGraph runs agent graphs, and Temporal
on Kubernetes provides durable workflow control. The storage direction is also
confirmed: PostgreSQL for structured workflow records and evidence metadata,
plus S3-compatible object storage for large evidence artifacts linked by
stable references and hashes. Schemas, exact storage providers, retention
periods, key management, backup schedules/recovery objectives, and remaining
operational details remain open. Evidence-artifact and audit-record retention
policies are separate; PostgreSQL and object storage are encrypted and backed
up. Tenant access is scoped in APIs and storage object keys. For V1, accepted
execution attempts use ephemeral Kubernetes Jobs with Kata Containers; workers
are non-root, have no host mounts or credentials, default-deny egress, use
attempt-scoped workspaces and bounded resources, and are cleaned up. Exact
runtime enforcement and numeric limits remain open. The Model Gateway connects
to one or more locally hosted llama.cpp API endpoints for V1 inference.
Cross-provider fallback is not silent: an unavailable provider produces an
explicit failure unless a separately approved profile selects another
provider. Each agent type binds to a named, versioned
inference profile that resolves to a configured endpoint/deployment and model.
V1 must allow profile assignments to be changed for testing, including
different CPU/GPU targets by agent type, without changing agent code. Exact
assignments, future external providers, and data-handling policies remain open.
Each workflow run must retain its pinned profile versions; updates apply only
to new runs so tests and replays remain traceable.
Only an authenticated, authorized operator may activate a profile update, and
every activation must be audited. Agents cannot change profiles; the operator
uses the Management Portal through authorized Code Factory APIs. GitHub OAuth
is the selected V1 sign-in adapter behind a provider-neutral identity boundary.
Authentication does not grant Code Factory permissions; authorization must
not depend on GitHub-specific roles or team claims. Code Factory owns V1 RBAC;
the role/permission matrix and mapping identities to internal principals
remain open. Role grants and revocations use the authorized Portal/API and
are audited. Bootstrap the first Platform Administrator out of band once and
record the assignment; the exact procedure remains open.

## Evidence limits and unresolved needs

- The source is a conceptual thinktank, not stakeholder interview evidence or
  an implementation audit.
- No quantified benefits, business KPIs, service-level objectives, acceptance
  thresholds, or cost targets are established here.
- The original V1 record selects GitHub Projects `Ready` and authoritative GraphQL
  polling, while CF-P13 remains open for exact snapshots, transition evidence,
  deduplication, and invalidation. Those details are not silently treated as
  resolved.
- CF-P14 is partial, not wholly open or wholly resolved. CF-P11, CF-P16, and
  CF-P18 each contain a narrowly scoped autonomous-policy sub-entry recorded
  ACCEPTED / ACTIVE; those sub-entries do not resolve their parent proposals.

## Open question

What minimum issue and Project context must be captured when a task becomes
`READY`, so the Factory can preserve an auditable source revision without
reassessing the upstream readiness decision?
