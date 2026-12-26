# Durable Issue Workflow

**Status:** **CURRENT source, dirty/unreleasable:** GitHub Actions issue intake,
gateway-owned SQLite v2, and supervisor-signed RS256 task capabilities are
source-visible. They are not evidence of a live or released deployment.
**TARGET/UNKNOWN:** the provider-neutral bidirectional event adapter and PR
callback service described below are not implemented.

This document distinguishes source-verified behavior from the target event
architecture. It does not claim live runtime acceptance. The implementation
update plan and open decisions are in
[durable-issue-workflow-plan.md](durable-issue-workflow-plan.md).

## Current Implemented GitHub Workflow

The current path is **GitHub Actions OIDC issue intake → task database →
resident LangGraph execution → GitHub branch/PR and configured reviewer
request**:

1. [The drain workflow](../../.github/workflows/drain.yaml) runs for issue
   `opened`, `reopened`, and `assigned` events and excludes pull requests. It
   skips issue intake only when an issue has a label whose name is exactly
   lowercase `done`. It obtains a GitHub Actions OIDC identity and submits
   issue/repository identity to the task API; this is not a provider-neutral
   event interface.
2. Gateway validation reads the issue from GitHub and assigns role `doc` when
   a label is `Documentation` (case-insensitive), otherwise `coder`. Callers
   cannot choose the role. This label-derived role is distinct from the exact
   `done` intake skip.
3. The gateway records task identity, status, results, and operational events
   in its task database. The resident supervisor claims tasks and runs the
   durable LangGraph workflow. The graph/checkpoint supports execution resume;
   task records remain authoritative for lifecycle and results.
4. Successful code work is published to a deterministic branch and pull
   request, and reviewers are requested according to configured reviewer
   policy. CodeFactory does not merge the pull request.
5. Gateway-owned v2 terminal state is `completed` or `failed`. There is no
   per-task credential lifecycle, cleanup operation, or label/comment
   synchronization. The `Documentation` and `done` labels currently have only
   the intake/role meanings above; there is no PR-comment or review-event
   callback into the workflow.

Relevant current-source references: [drain workflow](../../.github/workflows/drain.yaml),
[role validation](../../orchestrator/gateway/security.py),
[task lifecycle](../../orchestrator/gateway/task_store.py),
[task API](../../orchestrator/gateway/task_api.py), and
[PR publication](../../orchestrator/supervisor/candidate_workflow.py). Setup
and deployment constraints are in [new-repository setup](../operations/new-repo-setup.md).

## Target Provider-Neutral Bidirectional Event Flow

The target separates the source of events from the system that hosts code:

- **EventProvider** is responsible for delivering inbound issue/events and
  forwarding CodeHost-originated PR-comment/review events back to CodeFactory.
  A provider adapter verifies and normalizes provider-specific input into a
  canonical event contract.
- **`github-service`** is a **TARGET/UNKNOWN** provider-neutral name for the
  adapter boundary, not an implemented component or route.
- **CodeHost** is responsible for repository operations such as branch and PR
  creation. It may be the same product as EventProvider (for example, GitHub),
  but these are separate roles and must not be assumed to share an interface,
  identity, credential, or lifecycle.
- The task database remains the durable execution record, and LangGraph
  performs CodeFactory code work. Results and later provider events enter the
  workflow through the adapter rather than provider-specific workflow logic.

The target sequence is: **EventProvider issue/event → provider adapter
(verification and normalization) → task database → LangGraph code work →
CodeHost branch/PR → PR-comment/review event → provider adapter →
workflow**.

Inbound intake and outbound PR-comment/review callbacks through a
provider-neutral adapter are **not implemented**. The current GitHub Actions
OIDC workflow remains the implemented intake path; the target does not silently
replace it. Additional providers are a future extension. The eventual target
must not retain legacy/compatibility paths or mock-mode implementations, but
that is a target constraint, not a claim about current code.
The PR callback route is separate from Actions intake, worker broker/result
routes, and supervisor control-plane routes; its name and contract are **UNKNOWN**.

## Explicitly Open Decisions

No choices are made here for the following items; they are required before
implementing the provider-neutral adapter or retiring the current intake:

- Which inbound and outbound event types are allowlisted, and how event
  filtering relates to issue labels.
- Authentication, signature verification, credential scope, rotation, and
  separation of EventProvider and CodeHost credentials.
- Canonical event envelope, provider-specific identity mapping, and stable
  task/thread/PR identity.
- Deduplication, replay, ordering, retry, failure acknowledgment, and any
  reconciliation behavior.
- Provider-to-CodeHost mapping, including whether one EventProvider may map to
  multiple CodeHosts or vice versa.
- Which comments/reviews are actionable, who may issue them, what authority
  they grant, and whether/when merge actions are permitted. Current behavior
  does not merge PRs.
- PR identity and uniqueness rules across retries, provider events, and
  CodeHost operations.
- Safe retirement of GitHub Actions issue intake, including the cutover and
  prevention of duplicate or missed tasks.
- Label policy for role selection, filtering, and lifecycle semantics. Current
  behavior is limited to the `Documentation` role and exact lowercase `done`
  intake skip described above.

The previous GitHub Project `Ready` intake, Project reconciliation, `In
Progress` projection, and parent rollup proposal is out of this target scope.
It is not implemented or part of the provider-neutral event flow; pursue it
only if separately requested.

This document records workflow scope only. Editing it does not change source,
GitHub configuration, deployment, or runtime behavior.
