# ADR-0011: Phase 2 Intake and Planning Contract

## Status

**ACCEPTED — NOT IMPLEMENTED.**

This record accepts the bounded V1 Phase 2 intake and planning contract. It
does not authorize implementation or by itself complete CFV1-012. Code Factory
is **NOT IMPLEMENTED**.

## Context

[ADR-0001](./0001-ready-intake-and-revocation.md) accepts GitHub Projects
`Ready`, authoritative GraphQL reconciliation, optional webhook acceleration,
one parent task per issue, and bounded revocation behavior. It leaves the exact
snapshot, transition, reconciliation, and invalidation details open.

[ADR-0002](./0002-coordinated-domain-planning.md) accepts orchestrator-
coordinated specialist planning without transferring gate authority. It leaves
the V1 ownership, backup, delegation, escalation, conflict, and source-change
details unresolved.

Phase 2 implementation cannot safely choose these behaviors from open
thinktanks or from the Phase 1 logical-contract fixtures. CFV1-012 therefore
requires one accepted Phase 2 decision covering both intake reconciliation and
coordinated planning.

## Decision

### 1. Structured GitHub snapshot and event contract

An authoritative intake snapshot is tenant-scoped and immutable. It contains:

- provider identity fixed to `github`;
- the configured Project node ID and Project number;
- the Project item node ID and item revision observation;
- the Project status-field ID and observed status value;
- repository owner, repository name, issue node ID, and issue number;
- exact issue title and body revision observations required to establish the
  planning input;
- a canonical `sourceRevision` derived from the exact observed provider state;
- the authoritative observation timestamp; and
- the GraphQL cursor or checkpoint identity used to continue reconciliation.

The provider-facing event is discovery metadata only. It may contain the
delivery ID, changed subject, revision hint, and observation time, but it is not
an authoritative snapshot. Webhook delivery never grants or revokes `Ready`.

The complete raw GraphQL or webhook response is not part of the required
contract. Sensitive or unused provider fields are not retained merely because
the provider returned them.

### 2. Authoritative reconciliation

Every provider event schedules reconciliation. Eligibility and source state
change only after GraphQL reconciliation produces a complete structured
snapshot.

The reconciler applies these rules:

1. One GitHub issue maps to one parent task.
2. The same `sourceRevision` is idempotent and does not create a new parent,
   regress state, or refill a budget.
3. A newer complete observation may advance the intake snapshot. It cannot
   mutate a plan already bound to an older snapshot.
4. Stale or out-of-order observations are recorded but cannot regress the
   current accepted source state.
5. Unavailable historical data blocks with `HISTORICAL_SOURCE_UNAVAILABLE`.
   The reconciler never substitutes the mutable latest state.
6. Source outage, expired credentials, malformed responses, and cursor failure
   block with an explicit cause. Eligibility is not inferred during the outage.
7. Recovery starts with full GraphQL reconciliation. Cursor continuation
   resumes only after the current source state has been safely reconstructed.
8. Before publication, leaving `Ready` cancels eligible work and prevents new
   publication.
9. After publication, leaving `Ready` stops further work and preserves the
   existing pull request unchanged.

### 3. Domain responsibility and fallback

Every planning work item has exactly one responsible V1 domain owner. Ownership
controls planning responsibility only; it does not grant Preflight, Quality,
execution, model, or publication authority.

The Phase 2 contract applies these rules:

1. The V1 domain taxonomy is fixed in a versioned Phase 2 contract.
2. Shared dependencies and contracts may name contributor domains, but they do
   not transfer ownership.
3. A specialist may be replaced only by an explicitly declared backup for the
   same domain.
4. Backup assignment preserves the original responsible domain and does not
   create a generalist or `NO_RIGHT_FIT` execution fallback.
5. Delegation names the delegating domain, delegate, revision, and bounded
   responsibility.
6. No responsible or declared backup owner blocks with
   `MISSING_RESPONSIBILITY`.
7. Multiple competing owners or contradictory ownership assignments block with
   `OWNERSHIP_CONFLICT`.
8. Missing responsibility and unresolved conflicts cannot reach Preflight.

### 4. Source changes, conflicts, and escalation

Source-change materiality is determined from the accepted snapshot contract,
not by an orchestrator or model.

A change is material when it changes:

- eligibility or observed `Ready` state;
- Project, Project item, repository, or issue identity;
- the status field or status value;
- issue title or body revision;
- a declared repository-binding input; or
- another field explicitly named in the versioned Phase 2 snapshot contract.

Delivery IDs, cursors, repeated events, and duplicated observations are
non-material unless they reveal a material source-state change.

The following transitions apply:

- A material change before Preflight invalidates the current plan and requires
  a new plan revision from the new snapshot.
- A material change after Preflight but before publication invalidates the
  Preflight authorization. Execution blocks until the new snapshot is planned
  and receives a matching Preflight verdict.
- A material change after publication follows the bounded revocation and
  publication rules already established by ADR-0001: work stops without
  rewriting the existing pull request.
- A non-material change is linked as an observation and cannot alter a pinned
  plan.

The orchestrator may reconcile duplicate findings, assemble one coherent plan,
and expose conflicts. It cannot choose the winner of a domain conflict, infer a
new scope, or override a pinned snapshot.

A human maintainer or operator may change the requested scope only through a
new immutable source snapshot, plan revision, and Preflight cycle. There is no
in-place plan override or waiver.

## Consequences

- Phase 2 can define exact deterministic fixtures and a controlled GitHub
  reconciliation environment without selecting production repository binding.
- Intake can preserve exact source state and fail closed when history is
  unavailable.
- Planning assignments are repeatable and auditable because responsibility and
  fallback rules are explicit.
- Source changes either create a new revision cycle or are demonstrably
  non-material; they do not silently mutate accepted work.
- The Phase 2 core must be implemented without a disposable mock runtime or a
  generalist fallback path.

## Boundaries and limitations

This decision does not:

- configure a GitHub Project or repository target;
- authorize webhook subscriptions or provider writes;
- select module, service, API, or deployment topology;
- select a storage provider or schema migration;
- implement Temporal or LangGraph control;
- define Preflight evaluator identity or exact gate behavior;
- authorize source, model, workspace, or publication credentials; or
- close production tenancy, retention, security, observability, or recovery
  policy.

Those decisions remain blocked at their directly affected tasks.

## Alternatives

### Webhook-authoritative intake

Rejected because delivery may be lost, duplicated, or reordered, so webhook
observations cannot independently prove current eligibility.

### Opaque provider snapshot

Rejected because exact field matching, stale-reference detection, and revision
change behavior would depend on provider-specific interpretation outside the
contract.

### Multiple domain co-owners

Rejected because responsibility and escalation would be ambiguous.

### Dynamic orchestrator assignment or model-selected materiality

Rejected because it creates non-repeatable authority decisions that are not
grounded in an accepted deterministic contract.

## Acceptance evidence required for CFV1-012

Before CFV1-012 becomes `COMPLETE`, the repository must contain:

- this accepted ADR;
- one canonical source snapshot;
- duplicate/stale task and revocation fixtures;
- material and non-material source-change fixtures;
- missing-responsibility and ownership-conflict fixtures; and
- a trace from each retained scenario to CFV1-013–015.

## Sources

- [Ready Intake](../thinktanks/ready-intake/README.md)
- [Coordinated Domain Planning](../thinktanks/domain-planning/README.md)
- [ADR-0001](./0001-ready-intake-and-revocation.md)
- [ADR-0002](./0002-coordinated-domain-planning.md)
- [V1 authority baseline](../plan/v1/authority-baseline.md)

