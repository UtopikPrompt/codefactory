# Code Factory V1 logical contracts

These artifacts implement CFV1-007 without modifying the authoritative plan or
ADRs.

- `codefactory-logical-contract.schema.json` defines immutable revision-bound
  records for intake, planning, gates, execution, evidence, inference,
  definitions, identity operations, publication, and feedback.
- `contract-manifest.json` maps each record and logical interface to its
  accepted ADR basis and explicitly labels unresolved fields.
- `validate.py` performs strict schema, authority-boundary, and cross-record
  checks. Consumers must pin `contractVersion` and exact record revisions.

See the [logical schema](./codefactory-logical-contract.schema.json), the
[contract manifest](./contract-manifest.json), and the
[CFV1-009 implementation record](../../docs/progress/CFV1-007.md#cfv1-009-model-gateway-and-llamacpp-conformance-contract)
for the source files and preceding gateway work.

## Boundaries

The Model Gateway records provider-neutral run/agent/request correlation and an
immutable ModelProfile reference. Agents cannot select or override a provider,
endpoint, deployment, model, or profile; the workflow-pinned profile reference
is the only routing key. For V1, any
future backend integration must conform to the accepted locally hosted
llama.cpp API endpoint direction through the gateway. This contract configures
no endpoint, deployment, model, credentials, live backend, or inference.

Requests for the same agent type in one workflow run must retain the exact
profile reference across retries and resumes; profile changes apply only to
new runs. Results bind to the exact immutable request and repeat that request's
exact profile reference. Outcomes are normalized as `SUCCESS`, `FAILURE`, or
`UNKNOWN`; `UNKNOWN` is not success. The current contract permits no fallback
(`fallbackUsed` is always false), and silent cross-provider fallback is
forbidden. The validator checks profile stability among the request records it
is given and checks result/request/profile bindings when the referenced
request is in context.

The contract intentionally does not select request payloads or protocol
details, evaluator identities, role mappings, profile schema/content or
assignments, endpoint/deployment/model resolution, normalized diagnostic and
retry mappings, publication protocols, tenancy, retention, compatibility, or
deployment details. These remain explicitly OPEN in the manifest. A
ModelProfile reference is provisional: validation reports it as OPEN and never
turns that unresolved reference into PASS. This is a logical contract, not
evidence of a live llama.cpp backend or configured inference.

ADR-0004 separates durable Temporal control from LangGraph execution, while
ADR-0006 constrains attempts to no worker credentials and default-deny egress.
ADR-0007 requires run-pinned profiles and forbids silent provider fallback.
ADR-0003 and ADR-0009 constrain verdict and publication authority. These
accepted boundaries are enforced by the validator.

## Validation

Run from the repository root:

```bash
python3 contracts/v1/validate.py --self-check
python3 contracts/v1/validate.py path/to/record.json
python3 contracts/v1/validate.py --catalog contracts/v1/fixtures/canonical
python3 contracts/v1/validate.py --catalog contracts/v1/fixtures/adversarial --context contracts/v1/fixtures/canonical
python3 contracts/v1/validate.py --local-evidence
```

A valid record contains no direct credential or secret fields. A publication
must carry a passing Quality verdict bound to the same plan and patch. A
Model Gateway result must reference its exact profile-bound request. Catalog
validation with `--context` checks request-profile stability by run and agent
type and exact result/request/profile matching. An unresolved profile remains
OPEN and fail-closed; contract validation does not exercise a backend.

`--local-evidence` extends this production validator with deterministic JSON
evidence (`codefactory-local-contract-evidence/v1`). Check and overall statuses
are `PASS`, `FAIL`, `NOT_RUN`, or `ERROR`; raw validator findings are reported
separately and retain their native statuses (including `OPEN`, `DENY`,
`UNKNOWN`, and `FAIL/STALE_REVISION`). `PASS` means the named local check
actually passed. The command exits 1 for overall `FAIL` and 2 for `ERROR`;
expected fail-closed fixture outcomes remain `FAIL`, not success. An overall
`NOT_RUN` alone exits 0 because it is an explicit, non-error unrun check.

The evidence checks schema/manifest validity, direct validation of real
canonical and adversarial fixture records, canonical catalog behavior,
adversarial context behavior, exact equality of the manifest and fixture
`apiVersion`/`contractVersion` pins to the schema constants, and the bounded
documentation check below. The forward/backward compatibility check is
`NOT_RUN` while the manifest compatibility policy is `OPEN`: exact pin
consistency is not a compatibility guarantee, and no compatibility behavior
is inferred or tested. The canonical catalog command currently exits 1 because
provisional `ModelProfile` references are `OPEN`; the adversarial catalog
command exits 1 for its intentional fail-closed findings. The JSON evidence
preserves these actual nonzero outcomes and raw findings.

Fixture provenance is a path-sorted list of repository-relative JSON fixture
paths and SHA-256 hashes of their local bytes. These hashes identify only the
bytes observed locally; they are not signatures, trusted provenance, or
evidence of publication. The output includes no timestamp or absolute
workspace path.

### Bounded documentation check

The local link/fragment check reads links in only
`contracts/v1/README.md` and `docs/progress/CFV1-007.md`. It checks inline
Markdown links and images for repository-local target existence and, for local
Markdown destinations, verifies fragments against heading anchors. Fenced code
blocks are ignored. External links are neither fetched nor checked; reference
links, raw HTML links, links in other documents, and links inside destination
documents are outside this bounded check. A local link cannot escape the
repository root. This check makes no claim about network availability or the
correctness of external documentation.

This is local contract evidence only: it does not define a test/release
strategy, run a test harness, invoke live services, or select a CI platform,
registry, signing, provenance publication, or supply-chain policy. CFV1-005
remains `PENDING`; all compatibility policy beyond exact pin consistency and
the listed production/release decisions remain open. No test framework,
pytest suite, mock, or live backend is introduced.
