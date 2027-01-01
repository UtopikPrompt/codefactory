# ADR-0010: Agent Definition and Model Profile Boundary

## Status

The separation of versioned agent-graph configuration from model profiles is
an approved boundary for the operator mockup direction and a recorded V1
design boundary. Definition lifecycle, authorization, and service contracts
remain open. Code Factory is **NOT IMPLEMENTED**; this ADR is not
implementation approval.

## Context

Agent graph configuration and inference endpoint/model assignments are
separate concerns. The source records a boundary so profile assignment is not
part of the agent definition.

## Decision

Version agent graph configuration separately from model profiles. The
agent-definition boundary covers graph nodes and edges, instructions, tool
bindings, and input/output contracts. Model and endpoint assignments belong
to Model Profiles, whose versions are pinned for workflow runs as described in
[ADR-0007](./0007-inference-profiles-and-run-pinning.md).

## Consequences

Graph configuration and inference assignments have separate versioning
boundaries. This is a configuration boundary, not a settled module/service
design or a decision about editor behavior.

## Alternatives and limitations

- Definition lifecycle, authorization, version activation, and service/API
  contracts remain open.
- This decision does not settle deployment boundaries.
- Preview-only controls in the portal mockup are not treated as a persisted
  implementation or as additional architectural decisions.
- Digest binding and task-run-pinned tool/procedure bundles remain proposed
  requirements in the Prior Feature Assessment, not part of this boundary.

## Sources

- [Operator Access and Operations thinktank](../thinktanks/operator-access-and-operations/README.md)
  — recorded agent-definition boundary and open lifecycle, authorization, and
  service contract.
- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — separate versioned model-profile assignment and run pinning.
- [Prior Feature Assessment](../thinktanks/prior-feature-assessment/README.md)
  — proposed provenance and deferred task-scoped procedure/skill concepts.
