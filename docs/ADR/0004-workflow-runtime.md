# ADR-0004: Workflow Runtime

## Status

The V1 runtime choice is confirmed: LangGraph for agent/graph execution and
Temporal on Kubernetes for durable workflow control. Deployment and recovery
details remain open. Code Factory is **NOT IMPLEMENTED**; confirmation of the
choice is not implementation approval.

## Context

The workflow needs durable control and recovery, while agent graph execution
has its own runtime responsibility. The recorded choice separates those
responsibilities rather than treating the control plane as the graph executor.

## Decision

- Use LangGraph to execute agents and graphs.
- Use Temporal on Kubernetes as the durable workflow control plane.
- Temporal dispatches bounded LangGraph activities. It does not execute graph
  nodes or route individual agents.

## Consequences

Agent and graph work is dispatched under durable workflow control. Selecting
these technologies does not by itself define the runtime's security, retry,
or recovery policy.

## Alternatives and limitations

- Deployment topology, service boundaries, runtime configuration, and detailed
  recovery guarantees remain open.
- Retry classification, numeric limits, and detailed runtime security policy
  remain open.
- The thinktank does not resolve its broader runtime proposals wholesale.

## Sources

- **Proposed forward-reference (unapproved):** The
  [versioned deterministic orchestration regression corpus](../thinktanks/prior-feature-assessment/README.md#2-versioned-deterministic-orchestration-regression-corpus)
  remains unapproved and is not accepted architecture.
- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — confirmed runtime choice and open operational details.
