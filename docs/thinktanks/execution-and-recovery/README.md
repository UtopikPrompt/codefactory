# Execution and Recovery

## Summary

Explore how accepted work is executed, how inference and workspace access are
bounded, and how infrastructure recovery differs from application-level
rework. Model output or a retry does not itself advance workflow state.

## Decision log

- **V1 runtime decision confirmed:** LangGraph runs agent/graph execution and
  Temporal on Kubernetes provides the durable workflow control plane. Temporal
  dispatches bounded LangGraph activities; it does not execute graph nodes or
  route agents.
- **V1 storage direction confirmed:** PostgreSQL stores structured workflow
  state and evidence metadata; S3-compatible object storage holds large
  evidence artifacts linked by stable references and hashes.
- **V1 execution isolation direction confirmed:** each accepted attempt runs
  in an ephemeral Kubernetes Job using Kata Containers. Workers are non-root,
  have no host mounts or credentials, deny egress by default, use
  attempt-scoped workspaces and bounded resources, and are cleaned up.
  RuntimeClass availability, allowlists, enforcement, numeric limits, and
  incident handling remain open.
- **V1 inference backend confirmed:** the Model Gateway connects to one or
  more locally hosted llama.cpp API endpoints. Additional external providers
  are not selected for V1.
- **V1 model binding confirmed:** each agent type binds to a named,
  versioned inference profile; the Model Gateway resolves it to a configured
  endpoint/deployment and model. V1 must permit profile remapping for testing
  without agent-code changes, including different CPU/GPU targets by agent
  type. Each workflow run pins its profile-version mapping at start; updates
  apply only to new runs, while retries and resumes retain the original
  mapping. Only an authenticated, authorized operator may activate an audited
  profile update through the Management Portal and authorized Code Factory
  APIs; agents cannot change profiles. GitHub OAuth is the selected V1
  sign-in adapter behind a provider-neutral identity boundary. Authentication
  grants no Code Factory permissions; authorization must not rely on
  GitHub-specific roles or team claims. Code Factory owns V1 role definitions,
  assignments, and API enforcement. V1 has a separate Model Profile Operator
  role that can create, test, activate, and roll back profiles, but cannot
  access provider secrets, administer RBAC, or control the cluster. The broader
  role/permission matrix and identity mapping remain open. The Platform
  Administrator grants or revokes Code Factory role assignments; profile
  operators cannot assign privileges.
  Exact model assignments and profile contents remain open. Cross-provider
  fallback is not silent; an unavailable provider fails explicitly unless an
  approved profile selects another provider.
- Separate evidence-artifact and audit-record retention policies are
  confirmed. PostgreSQL and object storage are encrypted and backed up; tenant
  access is scoped in APIs and storage object keys. Schemas, exact storage
  providers, retention periods, key management, backup schedules and recovery
  objectives, deployment topology, retry classifications and budgets,
  inference routing beyond profile resolution, data-handling policy, and
  detailed execution-isolation policy remain open.
- The original CF-P08, CF-P11, CF-P16, CF-P17, and CF-P19 proposals retain
  their source statuses; the runtime selection does not resolve them wholesale.
- CF-P11 and CF-P16 each contain a narrowly scoped autonomous-policy
  sub-entry recorded as **ACCEPTED / ACTIVE**. Their parent proposals remain
  open; this is not approval of their broader runtime or gateway designs.
- Detailed runtime security policy and retry limits are not selected here.

Associated ADRs (derived design context only):
[0004](../../ADR/0004-workflow-runtime.md),
[0005](../../ADR/0005-workflow-and-evidence-storage.md),
[0006](../../ADR/0006-isolated-execution-attempts.md),
[0007](../../ADR/0007-inference-profiles-and-run-pinning.md),
[0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md), and
[0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md). These
links preserve the source statuses above and do not approve implementation.

## Workflow

Matching Preflight acceptance → execute within the authorized work scope →
record patch and actual check results → reconcile interrupted activity →
retry only an eligible infrastructure/activity failure within its budget, or
route application-level outcomes to rework or blocking.

## Open questions

Which runtime policies and recovery guarantees are required to enforce attempt
isolation and define retry versus rework boundaries?
