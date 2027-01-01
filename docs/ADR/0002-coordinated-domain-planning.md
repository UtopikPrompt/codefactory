# ADR-0002: Coordinated Domain Planning

## Status

Orchestrator-coordinated specialist planning is a recorded, resolved design
concept. The V1 taxonomy and stable ownership model are partial decisions;
bounded Phase 2 assignment, backup, delegation, conflict, and escalation details
are accepted separately in
[ADR-0011](./0011-phase-2-intake-and-planning-contract.md). Code Factory is
**NOT IMPLEMENTED**; these records are not implementation approval.

## Context

A task can span domains and require explicit ownership, dependencies, and
shared contracts. Planning must produce one coherent plan set for Preflight,
without giving its coordinator gate authority.

## Decision

Have a workflow orchestrator coordinate domain-specialist planning. Specialists
produce owned domain plans with dependencies and shared contracts; the
orchestrator assembles a coherent plan set for Preflight. Planning coordination
does not confer gate authority.

## Consequences

Cross-domain work, ownership, dependencies, and conflicts must be visible
before execution. Only a coherent plan proceeds to Preflight; unresolved
planning conflicts are not implicitly accepted.

## Alternatives and limitations

- The bounded V1 domain taxonomy usage, single-owner assignment, declared
  backups, delegation, conflicts, and escalation are accepted in ADR-0011.
- The wider work-decomposition and coordination proposal remains open.
- This ADR does not define a module/API boundary, specialist implementation,
  or permission to execute work before matching Preflight acceptance.

## Sources

- [Domain Planning thinktank](../thinktanks/domain-planning/README.md) —
  recorded coordination concept and partial taxonomy/ownership status.
- [Gates and Evidence thinktank](../thinktanks/gates-and-evidence/README.md)
  — the separate Preflight authority that follows planning.
