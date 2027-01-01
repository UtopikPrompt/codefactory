# ADR-0007: Inference Profiles and Run Pinning

## Status

The V1 inference backend and profile/pinning direction are confirmed. Exact
profile contents and assignments remain open. Code Factory is **NOT
IMPLEMENTED**; this record does not approve implementation.

## Context

Agent types need configurable inference assignments for testing and operation
without changing agent code. Reproducibility requires each workflow run,
including retries and resumes, to retain the profile versions with which it
started.

## Decision

- Use one or more locally hosted llama.cpp API endpoints through the Model
  Gateway for V1 inference. Additional external providers are not selected for
  V1.
- Bind each agent type to a named, versioned inference profile resolving to a
  configured endpoint/deployment and approved model. Assignments may be
  changed for testing, including CPU/GPU targets, without agent-code changes.
- Pin the agent-type-to-profile-version mapping at workflow-run start.
  Updates apply to new runs; retries and resumes keep the original mapping.
- Do not silently fall back across inference providers. An unavailable
  provider produces an explicit failure unless a separately approved profile
  selects another provider.

## Consequences

Inference requests and outcomes can be correlated with an agent type and
run-pinned profile version. A profile update does not mutate the behavior of
an already-running, retried, or resumed workflow.

## Alternatives and limitations

- Profile schema, exact agent-type assignments, model and endpoint selection,
  and deployment details remain open.
- Authorization and audit requirements for activating profiles are addressed
  by the identity/roles decision; implementation contracts remain open.
- This choice does not define autonomous routing or fallback policy, nor select
  an additional V1 provider.
- Autonomous model ranking and selection is explicitly rejected for V1 by the
  Prior Feature Assessment; it is not an alternative provided by this ADR.

## Sources

- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — confirmed backend, profile, pinning, and no-silent-fallback direction.
- [Prior Feature Assessment](../thinktanks/prior-feature-assessment/README.md)
  — autonomous model ranking/selection rejected for V1 and digest-bound
  profile provenance retained as a separate proposal.
