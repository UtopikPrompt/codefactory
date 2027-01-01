# Code Factory V1 logical contracts

These artifacts implement the bounded Phase 1 contract scope through CFV1-011
and the Phase 2 intake/planning decision contract completed by CFV1-012. They do
not implement a GitHub adapter, planner runtime, workflow engine, or provider
integration.

- `codefactory-logical-contract.schema.json` defines immutable revision-bound
  records for intake, planning, gates, execution, evidence, inference,
  ModelProfile baselines, definitions, identity operations, publication,
  repeated-command operations, and feedback.
- `contract-manifest.json` maps each record and logical interface to its
  accepted ADR basis and explicitly labels unresolved fields.
- `validate.py` performs strict schema, authority-boundary, and cross-record
  checks. Consumers must pin `contractVersion` and exact record revisions.

ADR-0011 strengthens the bounded `SourceSnapshot`, `Task`, and `CoherentPlan`
contracts. The Phase 2 corpus covers exact revisioning, duplicate/stale task
handling, revocation, material/non-material source change, missing
responsibility, and conflicting ownership without selecting a runtime,
credential, database, or deployment.

See the [logical schema](./codefactory-logical-contract.schema.json), the
[contract manifest](./contract-manifest.json), the
[fixture expectations](./fixture-expectations.json), and the
[Phase 1 implementation and reconciliation record](../../docs/progress/implementation-progress.md)
for the current evidence and limitations.

## Boundaries

The Model Gateway records provider-neutral run/agent/request correlation and an
exact immutable ModelProfile reference. Phase 1 ModelProfile has only the base
record fields plus `spec.canonicalDigest`. It is an identity-only, non-routable,
non-live bounded reference. It does not declare activation or assignment. The digest is
the lowercase SHA-256 of canonical UTF-8 JSON for the complete profile with
`spec.canonicalDigest` removed: sorted object keys, compact separators, and
`ensure_ascii=false`. ModelProfile references repeat that digest, so request,
result, retry, resume, execution-attempt, and ProfileChange pins include the
exact revision and digest. Profile resolution is tenant-local and fails closed
for malformed, unknown, stale, duplicate, cross-tenant, or
digest-drifted profiles.

Agents cannot select or override a provider, endpoint, deployment, model, or
profile; the workflow-pinned profile reference is the only routing key. For V1, any
future backend integration must conform to the accepted locally hosted
llama.cpp API endpoint direction through the gateway. This contract configures
no endpoint, deployment, model, credentials, live backend, or inference.

Requests for the same agent type in one workflow run must retain the exact
profile reference across retries and resumes; profile changes apply only to
new runs. Results bind to the exact immutable request and repeat that request's
exact profile reference. Outcomes are normalized as `SUCCESS`, `FAILURE`, or
`UNKNOWN`; `UNKNOWN` is not success. The current contract permits no fallback
(`fallbackUsed` is always false), and silent cross-provider fallback is
forbidden. The validator checks exact digest-bearing profile stability among
request records and checks result/request/profile bindings when the referenced
request is in context.

The contract intentionally does not select request payloads or protocol
details, evaluator identities, role mappings, agent-type assignment policy,
endpoint/deployment/model/provider/backend resolution, normalized diagnostic and
retry mappings, publication protocols, tenancy, retention, compatibility, or
deployment details. These remain explicitly OPEN in the manifest. A
ModelProfile permits no concrete endpoint, model, provider, deployment,
backend, secret, routing, activation, or assignment field. It is an
identity-only baseline record, not an assignment policy or lifecycle service.
This is a logical contract, not evidence of a routable profile, live llama.cpp
backend, or configured inference.

ADR-0004 separates durable Temporal control from LangGraph execution, while
ADR-0006 constrains attempts to no worker credentials and default-deny egress.
ADR-0007 requires run-pinned profiles and forbids silent provider fallback.
ADR-0003 and ADR-0009 constrain verdict and publication authority. These
accepted boundaries are enforced by the validator.

`CommandOperation` records a tenant-scoped immutable `operationId`, a
`RoleChange`, `ProfileChange`, or `Publication` command payload, and its exact
canonical SHA-256 fingerprint. The command payload is the command's `kind`
and existing `spec`; no ModelProfile, role-mapping, provider, storage, or
protocol detail is added. The fingerprint is computed over canonical UTF-8
JSON with sorted object keys, no insignificant whitespace, and no ASCII
escaping. Authority is carried by exact immutable operation and result
references. Replay and reconciliation state/outcome fields remain explicit;
an external `UNKNOWN` result is never promoted to success.

## Validation

Run from the repository root:

```bash
python3 contracts/v1/validate.py --self-check
python3 contracts/v1/validate.py path/to/record.json
python3 contracts/v1/validate.py --catalog contracts/v1/fixtures/canonical
python3 contracts/v1/validate.py --catalog contracts/v1/fixtures/adversarial --context contracts/v1/fixtures/canonical
python3 contracts/v1/validate.py --local-evidence
python3 -m unittest discover -s tests -p 'test_contract_v1_*.py'
```

A valid record contains no direct credential or secret fields. A publication
must carry an exact, same-tenant `QualityVerdict` reference and copy its
`reference`, `outcome`, `plan`, `patch`, `evaluator`, `policyRevision`,
`inputs`, and `evidence`. Inputs and evidence are compared as
order-independent immutable-reference sets. Repeating a kind/record identity
at a different (or repeated) revision is a duplicate and is denied. Resolution
and copied-field comparison fail closed for malformed, missing, unknown,
duplicate, stale, cross-tenant, outcome, reference, and revision mismatches;
the publication plan and patch must also equal the resolved verdict. A Model
Gateway result must reference its exact profile-bound request. Catalog
validation with `--context` performs these publication checks plus tenant-local
ModelProfile resolution, digest verification, request-profile stability by run
and agent type, and exact result/request/profile matching. Unknown,
stale, duplicate, cross-tenant, and drifted profiles remain
fail-closed; contract validation does not exercise a backend.

For command operations, resolution is tenant-local. The same operation key
with the same fingerprint, command, authority, and immutable result is reused;
a different command/fingerprint on that key is denied, as is one fingerprint
reused for a different operation key. An authoritative operation and result
must resolve exactly. Missing, stale, malformed, duplicate, cross-tenant, or
conflicting command/result authority fails closed. A replay cannot declare an
unresolved authority, and an ambiguous or external `UNKNOWN` remains unknown.

`--local-evidence` extends this production validator with deterministic JSON
evidence (`codefactory-local-contract-evidence/v1`). Check and overall statuses
are `PASS`, `FAIL`, `NOT_RUN`, or `ERROR`; raw observed validator findings are
reported separately and retain their native statuses (including `OPEN`,
`DENY`, `UNKNOWN`, and `FAIL/STALE_REVISION`). The outer result evaluates
whether each observation matches the versioned expectation in
`fixture-expectations.json`. An intentional negative observation therefore
produces an outer `PASS`; the raw `OPEN`/`DENY`/`ERROR` observation is not
relabeled. Unexpected, missing, extra, malformed, or unrecognized observations
fail closed. The command exits 0 for the current passing expected corpus, 1 for
overall `FAIL`, and 2 for `ERROR`.

The evidence checks schema/manifest validity, direct validation of real
canonical and adversarial fixture records, canonical catalog behavior,
adversarial context behavior, exact equality of the manifest and fixture
`apiVersion`/`contractVersion` pins to the schema constants, a task-local
exact-pin/no-promises check, and the bounded documentation check below. The
no-promises check verifies the accepted OPEN manifest policy and exact current
pins. It performs no forward/backward comparison and asserts no compatibility
behavior. Production fixture commands may still exit nonzero because their raw
native observations fail closed; local evidence separately evaluates that the
observed intentional outcomes are exactly expected.

Fixture provenance is a path-sorted list of repository-relative JSON fixture
paths and SHA-256 hashes of their local bytes. These hashes identify only the
bytes observed locally; they are not signatures, trusted provenance, or
evidence of publication. The output includes no timestamp or absolute
workspace path.

`validate_fixture_expectations(data)` performs pure expectation validation;
filesystem loading is limited to `load_fixture_expectations()`, which reads the
checked-in JSON and delegates to that function. The malformed-input test
injects data directly without temporary directories or mocks.

### Bounded documentation check

The local link/fragment check reads links in only
`contracts/v1/README.md` and `docs/progress/implementation-progress.md`. It checks inline
Markdown links and images for repository-local target existence and, for local
Markdown destinations, verifies fragments against heading anchors. Fenced code
blocks are ignored. External links are neither fetched nor checked; reference
links, raw HTML links, links in other documents, and links inside destination
documents are outside this bounded check. A local link cannot escape the
repository root. This check makes no claim about network availability or the
correctness of external documentation.

This is local contract evidence only: it does not define a test/release
strategy, run a test harness, invoke live services, or select a CI platform,
registry, signing, provenance publication, or supply-chain policy. The CFV1-005
documentation task is complete, but its proposed strategy and the relevant
policy/ADR decisions remain `OPEN`. Phase 1 completes only the bounded local
contract tasks through CFV1-011; it is not production readiness. The Phase 1
evidence corpus contains 49 fixtures and 23 focused standard-library tests.
Later Phase 2 decision fixtures extend the current shared validator corpus to
56 files; they do not change the Phase 1 completion boundary. The focused
publication-binding
standard-library tests cover exact schema shape, order-independent copied sets,
resolved Quality outcome and fields, top-level plan/patch binding, duplicate
identity denial, and fail-closed resolution cases. No dependency, pytest
suite, mock, or live backend is introduced.

Focused command-operation tests additionally cover canonical fingerprint
validation, same-key replay reuse, key and fingerprint reuse denial, exact
authority/result resolution, result conflict, missing/duplicate/stale/malformed/
cross-tenant failure, and preservation of external `UNKNOWN`.

Focused ModelProfile tests cover the closed baseline shape, canonical UTF-8
digest, concrete-routing exclusion, digest-bearing reference shape, tenant-local
resolution, stale/unknown/duplicate/cross-tenant/drift failure, and
identical request/result/retry/resume pins. They do not select or exercise a
live profile assignment or backend.

The original Phase 1-only 49-fixture evidence output has SHA-256
`95cf9e1d173386112207bcd25bf6915c33d7da81f9786a219801249512f70513`. The current
shared 56-fixture corpus is separately evidenced after Phase 2 contract work.
Both are local contract evidence only: publication protocol and
live idempotency, ModelProfile assignment/activation, and later
provider/deployment policy remain unresolved.
