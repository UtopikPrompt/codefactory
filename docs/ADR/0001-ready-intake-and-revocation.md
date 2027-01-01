# ADR-0001: Ready Intake and Revocation

## Status

The V1 intake behavior is recorded, and the Ready Intake thinktank describes
the start-from-`READY` concept as a resolved design decision. Snapshot and
transition details remain open. Code Factory is **NOT IMPLEMENTED**; this ADR
records design direction and is not implementation approval.

## Context

The V1 direction starts from an upstream eligibility signal rather than
having Code Factory infer whether work should begin. Intake must reconcile
provider state, preserve source context, and respond to revocation without
silently replacing task history.

## Decision

- Use GitHub Projects `Ready` as the V1 eligibility signal.
- Use GraphQL polling as authoritative reconciliation. A webhook may
  accelerate discovery but does not replace reconciliation.
- Keep or resume the single parent task for a source issue.
- When an issue leaves `Ready`, quiesce work: before a PR exists, cancel
  without creating one; after a PR exists, stop and leave that PR unchanged.

## Consequences

Readiness remains an upstream decision. Intake reconciles the current Project
and issue state, and revocation must not create a PR or rewrite an existing
one.

## Alternatives and limitations

- The minimum Project/issue snapshot and transition evidence remain unresolved.
- The precise reconciliation and invalidation contract remains open.
- Provider adapter contracts are not settled by selecting this V1 intake
  behavior.
- Webhooks are an optional discovery accelerator in the source, not an
  alternative authority to GraphQL reconciliation.

## Sources

- [Ready Intake thinktank](../thinktanks/ready-intake/README.md) — recorded
  decision status and outstanding snapshot/transition details.
- [Thinktank source-status note](../thinktanks/README.md) — recorded
  GitHub Projects `Ready` and GraphQL choices, with CF-P13 details open.
