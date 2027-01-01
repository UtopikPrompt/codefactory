# Platform Contracts and Traceability

## Summary

Explore the proposed boundaries between Issue Gateway, Agents, and Model
Gateway, along with public APIs, authoritative workflow state, and trace links.
These are proposed logical boundaries, not a settled deployment topology.

## Decision log

- CF-P03, CF-P05, and CF-P07 remain open for state ownership, replaceability,
  API contracts, and configuration boundaries.
- The source proposes three core logical modules. It does not approve their
  implementation or require a particular service topology.
- The repository/PR adapter is provider-neutral; GitHub is the preferred first
  adapter for GitHub-hosted targets. Publish only after integrated Quality
  passes. Humans retain merge and issue-closure authority; neither is
  automated in V1. Exact provider bindings and adapter contracts remain open.
- The V1 Model Gateway backend is one or more locally hosted llama.cpp API
  endpoints. Additional external provider adapters and deployment details
  remain open.
- Agent types bind to named, versioned inference profiles; the Model Gateway
  resolves each profile to a configured endpoint/deployment and approved
  model. V1 must support changing profile assignments for testing without
  agent-code changes, including different CPU/GPU targets by agent type.
  Each workflow run pins its profile versions at start; updates apply only to
  new runs, while retries and resumes keep the pinned versions. Profile schema
  and exact model assignment remain open. Only an authenticated, authorized
  operator may activate an audited profile update through the Management
  Portal and authorized Code Factory APIs; agents cannot change profiles.
  Identity integration is provider-neutral, with GitHub OAuth selected as the
  V1 sign-in adapter. Authentication grants no Code Factory permissions, and
  authorization must not rely on GitHub-specific roles or team claims.
  Code Factory owns V1 role definitions, assignments, and API enforcement.
  The role/permission matrix and mapping identities to internal principals
  remain open. Role grants/revocations use the authorized Management Portal/API
  and are audited. Bootstrap the first Platform Administrator out of band once
  and record the assignment; the exact procedure remains open. V1 includes a
  separate Model Profile
  Operator role that can create, test, activate, and roll back profiles, but
  cannot access provider secrets, administer RBAC, or control the cluster.
  The Platform Administrator grants or revokes Code Factory role assignments;
  broader platform permissions remain open, and profile operators cannot
  assign privileges.
- Gate and audit evidence are discussed in [Gates and Evidence](../gates-and-evidence/README.md).

Associated ADRs (derived design context only):
[0005](../../ADR/0005-workflow-and-evidence-storage.md),
[0007](../../ADR/0007-inference-profiles-and-run-pinning.md),
[0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md),
[0009](../../ADR/0009-repository-publication-and-human-review.md), and
[0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md). They do
not settle the module, API, provider, topology, schema, or record-ownership
questions that remain open.

## Workflow

Provider adapters normalize external facts at module boundaries → Agents
coordinate workflow state and bounded work → Model Gateway handles inference
requests → records link source revisions, plans, verdicts, patches, and PR
feedback without transferring gate or publication authority.

## Open questions

Which module owns each authoritative record, and what API guarantees are
required to replace providers without widening authority?
