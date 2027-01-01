# ADR-0003: Gate Sequencing

## Status

Preflight-before-execution and Quality-before-publication are recorded,
resolved design concepts. Evaluator, evidence, and exception details remain
open. Code Factory is **NOT IMPLEMENTED**; this ADR does not approve
implementation.

## Context

The workflow needs separate decisions for whether a plan may execute and
whether the resulting patch may be published. Neither orchestration nor model
output is itself a gate verdict or publication action.

## Decision

- Preflight evaluates the coherent plan before matching work executes.
- Quality validates executed work before PR publication.
- Only a passing integrated Quality result may proceed to publication.
- The verdict must apply to the relevant plan revision, and Quality to the
  exact patch and evidence reviewed.

## Consequences

Execution is limited to work covered by the accepted plan. A plan, patch, or
applicable evidence change cannot silently reuse a verdict for different
inputs. A gate verdict alone neither executes work nor publishes a PR.

## Alternatives and limitations

- Evaluator identity, exact verdict inputs, required evidence, and failure
  semantics remain open.
- Exception authority and handling of evaluator failures remain open. This
  ADR does not decide their acceptance or fallback semantics.
- Detailed gate APIs and records are not settled here.
- Evidence and audit retention details remain open; their source status is
  described separately in the storage decision.

## Sources

- **Proposed forward-reference (unapproved):** The
  [validation/implementation-gate register](../thinktanks/prior-feature-assessment/README.md#1-validationimplementation-gate-register)
  remains unapproved and is not accepted architecture.
- [Gates and Evidence thinktank](../thinktanks/gates-and-evidence/README.md)
  — gate sequence and open evaluator/evidence/exception questions.
- [Prior Feature Assessment](../thinktanks/prior-feature-assessment/README.md)
  — proposed, non-authoritative output templates and criterion-specific
  judging; these details are not settled by this ADR.
