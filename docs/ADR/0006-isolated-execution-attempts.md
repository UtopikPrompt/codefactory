# ADR-0006: Isolated Execution Attempts

## Status

The V1 execution isolation direction is confirmed. Runtime enforcement,
resource limits, and operational policy remain open. Code Factory is **NOT
IMPLEMENTED**; this is not implementation approval.

## Context

Accepted work needs a bounded execution environment that does not inherit
host access or credentials. Isolation is per attempt, with an attempt-scoped
workspace and cleanup.

## Decision

Run each accepted execution attempt in an ephemeral Kubernetes Job using Kata
Containers. The documented baseline is:

- run workers as non-root, without host mounts;
- provide no credentials to the worker and deny network egress by default;
- use an attempt-scoped workspace;
- bound resources and clean up the attempt.

## Consequences

Attempts have separate execution environments and workspaces. Workers have no
credentials. Exact enforcement policy remains to be selected.

## Alternatives and limitations

- Exact RuntimeClass and cluster configuration, policy enforcement, egress
  allowlists, and enforcement verification remain open.
- Numeric resource limits, incident handling, and detailed execution-isolation
  policy remain open.
- This choice does not authorize broader credentials or network access.

## Sources

- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — confirmed isolation direction and open RuntimeClass/enforcement/limits.
