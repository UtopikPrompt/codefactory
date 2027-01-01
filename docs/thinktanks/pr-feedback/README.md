# PR Feedback

## Summary

Explore publication of a Quality-validated patch and the return path from human
review comments. Comments are feedback, not automatic authority to expand scope;
merge authority remains separate from Factory execution.

## Decision log

- CF-D03 and CF-D04 are recorded as **DESIGN DECISION RESOLVED / NOT
  IMPLEMENTED**: Quality precedes publication, and human comments return for
  adjustment.
- CF-P04 and CF-P12 remain open for feedback disposition, repository/PR
  contracts, publication protocol details, concurrency, and detailed closure
  rules.
- V1 uses a provider-neutral repository/PR adapter; GitHub is the preferred
  first adapter for GitHub-hosted targets. The target binding remains open.
- Only an integrated Quality pass permits publication. Humans retain merge
  and issue-closure authority; neither action is automated in V1.

Associated ADRs (derived design context only):
[0003](../../ADR/0003-gate-sequencing.md) and
[0009](../../ADR/0009-repository-publication-and-human-review.md). These links
do not resolve the open feedback, provider, protocol, concurrency, or closure
details.

## Workflow

Integrated Quality pass → publish or update the PR → associate each comment
with the reviewed revision → classify it as answer, in-scope repair, or scope
change → perform authorized rework and Quality validation before republishing.

## Open questions

What may a comment authorize, and which human authority decides when requested
changes exceed the accepted plan?
