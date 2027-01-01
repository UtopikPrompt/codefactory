# Phase 1 contract implementation and reconciliation

## Phase 1 state

**CFV1-011 state:** COMPLETE — the bounded reconciliation checks passed.

CFV1-007 through CFV1-011 are complete only for their accepted Phase 1
contract scope. This record does not authorize Phase 2 implementation, close
later technical choices, or establish production readiness.

## CFV1-007 — versioned logical contracts

The version-pinned `1.0.0` schema and manifest define immutable record revisions
and provider-neutral boundaries for intake, tasks, planning, verdicts,
execution attempts, evidence, gateway records, ModelProfile identity,
definitions, identity operations, publication, repeated-command operations,
and feedback. Validation enforces exact revisions, explicit tenant scope,
secret-field exclusion, accepted authority boundaries, and fail-closed
reference behavior.

CFV1-004 and CFV1-005 are separate plan tasks. CFV1-005 is COMPLETE as a
bounded strategy-documentation task, but its proposed strategy and the
underlying test, release, policy, and ADR decisions remain OPEN. Completion of
CFV1-005 does not by itself approve CI, release, provenance, signing,
supply-chain, or go-live policy.

## CFV1-008 — canonical and adversarial fixtures

The current corpus contains 49 checked-in JSON fixtures covering canonical
records and adversarial duplicate, stale, unknown, cross-tenant, unauthorized,
mismatched, missing-check, publication-binding, repeated-command, and
ModelProfile cases. `fixture-expectations.json` is the exact versioned
inventory and expected observation source.

Expected negative findings remain fail-closed raw observations. They produce an
outer PASS in local evidence only when the observed statuses exactly match the
versioned expectation. Unexpected, missing, extra, malformed, or unrecognized
observations remain errors.

## CFV1-009 — Model Gateway and llama.cpp conformance

Gateway records preserve exact run/agent correlation, immutable request
identity, and the same identity-only ModelProfile pin across request, result,
retry, and resume records. Outcomes are normalized as `SUCCESS`, `FAILURE`, or
`UNKNOWN`; agent-supplied routing and silent fallback are rejected.

The contract records a future provider-neutral llama.cpp conformance direction.
It does not configure a model, endpoint, provider, deployment, credentials,
backend, profile assignment, activation lifecycle, or live inference.

## CFV1-010 — deterministic local evidence

`--local-evidence` emits deterministic JSON with separate `PASS`, `FAIL`,
`NOT_RUN`, and `ERROR` check status. Raw validator findings retain their native
statuses, including `OPEN`, `DENY`, `UNKNOWN`, `NOT_RUN`, `ERROR`, and
`FAIL/STALE_REVISION`.

The check covers:

- schema and manifest validity;
- exact fixture inventory and direct record validation;
- expected canonical-catalog and adversarial-context observations;
- exact schema, manifest, and fixture version-pin consistency;
- the bounded exact-pin/no-promises compatibility statement;
- bounded local Markdown link and fragment validation.

Fixture provenance is the sorted repository-relative path and SHA-256 of each
fixture's local bytes. It is not trusted provenance, a signature, publication
evidence, or a compatibility claim. The 49-fixture evidence output is
deterministic and contains no timestamp or absolute workspace path.

`validate_fixture_expectations(data)` is the pure expectation validator.
`load_fixture_expectations()` only loads the checked-in JSON and delegates to
that function. Tests inject malformed expectation data directly and do not use
temporary directories or mocks.

## Phase 1 publication correction

Publications bind every relevant field from the exact resolved, same-tenant
Quality verdict: reference, outcome, plan, patch, evaluator, policy revision,
inputs, and evidence. Copied input and evidence sets are order-independent;
duplicate identities, malformed references, stale/unknown/cross-tenant
resolution, outcome mismatches, and copied-field mismatches fail closed.

This correction establishes logical publication binding only. It does not add
a provider, protocol, concurrency policy, expected-head procedure, confirmed
write, unknown-write reconciliation, idempotent live API behavior, merge, or
closure behavior. Repository protocol and live idempotency remain later
CFV1-025/026/028 work.

## Phase 1 repeated-command correction

`CommandOperation` provides a local logical operation key, canonical command
fingerprint, exact operation/result authority, and replay/reconciliation
outcome fields. The validator reuses an exact same-key/same-fingerprint command
and denies key conflicts, fingerprint reuse, missing or conflicting authority,
and ambiguous external `UNKNOWN`.

This is contract-level idempotency and replay evidence, not provider
confirmation, durable execution, concurrency control, storage, migration, or
live write behavior.

## Phase 1 ModelProfile baseline correction

Phase 1 adds only the immutable, tenant-scoped ModelProfile identity envelope
and `spec.canonicalDigest`, computed as lowercase SHA-256 over canonical UTF-8
JSON with that field excluded. Exact digest-bearing profile references are
resolved tenant-locally and fail closed for malformed, stale, unknown,
duplicate, cross-tenant, or digest-drifted data.

The profile is identity-only, non-routable, and non-live. It adds no endpoint,
model, provider, deployment, backend, secret, routing rule, assignment policy,
activation, rollback, or lifecycle API.

## CFV1-011 reconciliation evidence

Final direct validation from `/home/user/sources/codefactory`:

- `python3 -m unittest discover -s tests -p 'test_contract_v1_*.py'`:
  exit 0; 23 tests passed.
- `python3 contracts/v1/validate.py --self-check`: exit 0, `PASS`.
- canonical catalog validation: exit 0, `PASS`.
- adversarial catalog validation with canonical context: exit 1 as expected,
  because the raw fail-closed findings are intentional.
- two consecutive `--local-evidence` invocations: exit 0, byte-identical,
  overall `PASS`, all checks `PASS`, 49 fixture provenance entries.
- deterministic evidence SHA-256:
  `95cf9e1d173386112207bcd25bf6915c33d7da81f9786a219801249512f70513`.
- Python syntax/compile validation and `git diff --check`: exit 0.
- stale-reference, mock, and temporary-directory scans: no prohibited
  reconciliation findings.

## Remaining limitations and localized blockers

Phase 1 is not evidence of:

- intake, planning, gate, runtime, storage, security, tenancy, identity, or
  operations implementation;
- a live llama.cpp backend, endpoint, provider, deployment, model, or
  ModelProfile assignment;
- live publication, provider confirmation, repository concurrency,
  idempotency, or unknown-write reconciliation;
- a test/release platform, registry, signing, trusted provenance,
  supply-chain, CI/CD, deployment, recovery, or go-live policy;
- compatibility behavior, forward/backward promises, production capacity,
  resilience, security enforcement, or release acceptance.

CFV1-012 and later work remain pending behind their accepted technical
decisions. CFV1-043 remains PENDING because CFV1-028 is pending. Phase 2
implementation has not started, and the unresolved policy/ADR items remain
open at their own later task boundaries.

## Rollback

Rollback is selection of the previous immutable contract artifact revision or
removal of an unused new revision. It never rewrites history, mutates a pinned
record, deletes evidence, or silently substitutes a newer source, plan, patch,
profile, policy, or provider state.
