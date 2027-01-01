# Ready Intake

## Summary

Explore how an eligible issue enters Code Factory, how its source context is
captured and reconciled, and what happens when eligibility is revoked. Keep
issue intake separate from repository and PR publication.

## Decision log

- CF-D01 is recorded as **DESIGN DECISION RESOLVED / NOT IMPLEMENTED**: work
  starts from a `READY` task.
- The source's V1 MVP records GitHub Projects `Ready` as the eligibility
  signal and GraphQL polling as authoritative reconciliation; a webhook may
  accelerate discovery but is not required.
- CF-P13's bounded V1 snapshot, event, transition, and reconciliation details
  are accepted in
  [ADR-0011](../../ADR/0011-phase-2-intake-and-planning-contract.md).
- CF-P06 remains open for provider-adapter and configured-target details.

Associated ADRs:
[0001](../../ADR/0001-ready-intake-and-revocation.md) and
[0011](../../ADR/0011-phase-2-intake-and-planning-contract.md). ADR-0001
accepts the bounded intake direction; ADR-0011 closes the bounded Phase 2
contract without resolving CF-P06 adapter details.

## Workflow

`Ready` issue → reconcile current Project and issue state → retain the intake
snapshot → create or resume the single parent task for that issue → hand off to
planning. Under the recorded V1 rule, revocation before a PR cancels work and
creates no PR; after a PR exists, work stops and the existing PR is unchanged.

## Open questions

Which configured Project/provider target and adapter implementation should
CFV1-013 use for controlled reconciliation evidence?
