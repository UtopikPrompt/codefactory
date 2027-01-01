# ADR-0009: Repository Publication and Human Review

## Status

Provider-neutral publication, Quality-gated PR publication, and human
merge/issue-closure authority are recorded V1 directions. Repository binding,
adapter protocol, and concurrency details remain open. Code Factory is **NOT
IMPLEMENTED**; this ADR does not approve implementation.

## Context

Publication is separate from issue intake and must only expose an integrated,
Quality-validated patch for human review. Review comments must be associated
with the revision seen, while publication protocol and concurrency details
remain open.

## Decision

- Use a provider-neutral repository/PR adapter. GitHub is the preferred first
  adapter for GitHub-hosted targets; the actual target binding remains open.
- Create or update a PR only after integrated Quality passes.
- Return review feedback tied to the PR and reviewed patch revision for
  triage.
- Keep merge and issue closure human-authorized; neither is automated in V1.

## Consequences

Publication does not imply merge or issue closure. Feedback is not itself
authority to broaden scope. Provider-write, concurrency, and feedback
disposition details remain unresolved.

## Alternatives and limitations

- The configured repository/provider binding and adapter/API contract remain
  open.
- Publication protocol and concurrency details remain open.
- Feedback disposition and the human authority for deciding whether requested
  changes exceed the accepted plan remain open.
- Detailed closure rules remain open; this ADR does not authorize automated
  merge or closure.

## Sources

- [PR Feedback thinktank](../thinktanks/pr-feedback/README.md) — provider
  neutrality, preferred adapter, Quality gate, human authority, and open
  binding/protocol details.
- [Platform Contracts and Traceability thinktank](../thinktanks/platform-contracts-and-traceability/README.md)
  — proposed adapter boundary and explicitly open provider binding/contracts.
