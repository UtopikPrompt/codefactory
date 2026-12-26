# Durable Issue Workflow Plan

**Status:** **CURRENT source, dirty/unreleasable:** the GitHub issue workflow and
task-capability v2 path are source-visible. **TARGET/UNKNOWN:** the
provider-neutral bidirectional event adapter and PR callback are planned and
unimplemented.

This plan records source-backed current behavior and target scope from
[durable-issue-workflow.md](durable-issue-workflow.md). It does not claim a
live runtime run or tests executed during this documentation update.

## Capability Disposition

| Capability | Disposition | Evidence/status |
| --- | --- | --- |
| GitHub Actions issue intake using OIDC | Implemented | `.github/workflows/drain.yaml` submits issue identity to the task API for `opened`, `reopened`, and `assigned`, except PRs and issues with exact lowercase `done` label. |
| Issue role selection | Implemented | `orchestrator/gateway/security.py` assigns `doc` for case-insensitive `Documentation`, otherwise `coder`; caller cannot choose the role. |
| Durable task execution | Implemented | Gateway task records and the resident supervisor/LangGraph source define task authority and execution. Checkpoints support resume; DB owns results and lifecycle. |
| GitHub branch/PR publication and reviewer request | Implemented | `orchestrator/supervisor/candidate_workflow.py` publishes through CodeHost GitHub APIs and requests configured reviewers; there is no merge operation. |
| GitHub label/comment synchronization | Not implemented | Gateway-owned v2 terminal state is `completed`/`failed`; it does not synchronize labels or comments. |
| Provider-neutral inbound event adapter | Target; not implemented | Must accept configured EventProvider events, authenticate/filter and normalize them, and enqueue through the durable task path. |
| Provider-neutral PR-comment/review callbacks | Target; not implemented | Must return accepted CodeHost events through the adapter into workflow processing. |
| Provider-neutral `github-service` | Target/unknown | Name for a future adapter boundary; implementation and routes are not selected by this plan. |
| Separation of EventProvider and CodeHost | Target architecture | Distinct responsibilities/interfaces; one product such as GitHub may fill both roles. |
| Additional providers | Future target | Not implemented or selected. |
| GitHub Project `Ready`, reconciliation, status projection, parent rollup | Out of target | Prior proposal is not part of this event workflow and requires a separate request. |

References to current implementation: [GitHub Actions workflow](../../.github/workflows/drain.yaml),
[gateway role validation](../../orchestrator/gateway/security.py),
[task lifecycle](../../orchestrator/gateway/task_store.py),
[task API](../../orchestrator/gateway/task_api.py), and
[PR publication](../../orchestrator/supervisor/candidate_workflow.py).

## Target Flow And Boundaries

1. An **EventProvider** delivers an issue or other explicitly accepted event.
   Its adapter authenticates and normalizes the provider payload.
2. The adapter records/enqueues a durable task using the yet-to-be-defined
   event and task identity rules.
3. The task database remains authoritative for durable execution status and
   results; LangGraph runs CodeFactory code work.
4. A separate **CodeHost** role creates/updates the branch and pull request.
5. PR comment/review events from the CodeHost return through the adapter and
   re-enter workflow processing as normalized events.

EventProvider and CodeHost may be the same product, including GitHub, but their
interfaces, credentials, and responsibilities remain distinct. The target
does not assume one provider or host per installation. The current GitHub
Actions OIDC issue intake is not the target adapter and remains in place until
a separately designed, safe retirement. The eventual target excludes legacy,
compatibility, and mock-mode implementations; none of that target constraint
means a provider-neutral implementation already exists.
The future PR callback route must remain separate from task worker broker/result
and supervisor control-plane routes; its exact path is **UNKNOWN**.

## Decisions Required Before Implementation

These are deliberately unresolved; this plan does not select or infer their
answers:

- **Event allowlist:** accepted inbound issue/event types and outbound PR
  comment/review event types; filtering and label interaction.
- **Authentication and credentials:** signature/identity verification,
  authorization, scopes, storage, rotation, and EventProvider-versus-CodeHost
  credential separation.
- **Canonical contract and identity:** normalized event envelope, provider
  identity mapping, task/thread identity, event identity, and PR identity.
- **Delivery semantics:** deduplication, ordering, replay, retry, failure
  acknowledgment, reconciliation, and behavior after partial failure.
- **Provider/CodeHost mapping:** cardinality, configuration ownership, and how
  inbound provider events select a repository host.
- **Comment/review/merge authority:** which actors/events can affect workflow,
  what transitions they authorize, and whether merge is ever in scope. Current
  implementation does not merge.
- **PR uniqueness:** stable PR key and guarantees across duplicate events,
  retries, task attempts, and host API failures.
- **Actions intake retirement:** cutover, in-flight task handling, rollback,
  and safeguards against missed or duplicate intake.
- **Label role policy:** continued or changed meaning of `Documentation`,
  `done`, and any future labels. Current behavior is case-insensitive
  `Documentation` → `doc`; other issues → `coder`; exact lowercase `done`
  skips Actions intake.

The previous plan for GitHub Project `Ready`, reconciliation, `In Progress`
projection, multi-step Project coordination, and parent rollup is
**out-of-target unless separately requested**. It is not a prerequisite or
phase of this provider-neutral event flow.

## Scope And Validation Record

This approved documentation change is limited to:

- `docs/design/durable-issue-workflow.md`
- `docs/design/durable-issue-workflow-plan.md`
- `docs/operations/new-repo-setup.md`

No source, tests, schemas, infrastructure, deployments, or cluster resources
are changed by this plan. Source references establish implementation shape
only; they do not establish a live runtime run. No tests or deployment checks
were performed as part of this documentation update. Repository test files
provide local test patterns, but their presence is not evidence that tests ran
for this change.
