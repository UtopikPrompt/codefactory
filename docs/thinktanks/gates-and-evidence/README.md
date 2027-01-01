# Gates and Evidence

## Summary

Explore the separate purposes and contracts of Preflight and Quality, including
which exact plan, patch, criteria, and evidence each verdict covers. A gate
verdict is not an execution result or publication action.

## Decision log

- CF-D02 and CF-D03 are recorded as **DESIGN DECISION RESOLVED / NOT
  IMPLEMENTED**: Preflight precedes execution, and Quality validation precedes
  PR publication.
- CF-P02 and CF-P15 remain open for verdict inputs, evaluators, evidence,
  failure semantics, and exception authority.
- CF-P18 remains open for evidence and audit retention. Its narrowly scoped
  autonomous-policy sub-entry is recorded separately as **ACCEPTED / ACTIVE**;
  that does not resolve CF-P18 as a whole. Evidence-artifact and audit-record
  retention policies are separate; PostgreSQL and object storage are encrypted
  and backed up. Exact retention periods and recovery details remain open.

Associated ADRs (derived design context only):
[0003](../../ADR/0003-gate-sequencing.md) and
[0005](../../ADR/0005-workflow-and-evidence-storage.md). These links do not
resolve the open evaluator, evidence, exception, or retention details.

## Workflow

Coherent plan revision → Preflight verdict → accepted work executes → collect
patch and check evidence → Quality verdict for the exact work-item or integrated
patch → only a passing integrated result may proceed to publication.

## Open questions

What minimum revision-bound inputs and evidence must each gate evaluate, and
how should evaluator failures and exceptions be handled?
