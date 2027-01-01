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
- CF-P06 and CF-P13 remain open. This page does not resolve their outstanding
  adapter, snapshot, event-evidence, and invalidation details.

Associated ADR (derived design context only):
[0001](../../ADR/0001-ready-intake-and-revocation.md). This link does not
resolve the open CF-P06 or CF-P13 details.

## Workflow

`Ready` issue → reconcile current Project and issue state → retain the intake
snapshot → create or resume the single parent task for that issue → hand off to
planning. Under the recorded V1 rule, revocation before a PR cancels work and
creates no PR; after a PR exists, work stops and the existing PR is unchanged.

## Open questions

What minimum issue/Project snapshot and transition evidence are needed, and
how should the open CF-P13 details be reconciled with the recorded V1 choices?
