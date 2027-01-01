# Operator Access and Operations

## Summary

Explore the human roles and operational surfaces around Code Factory, including
the Management Portal, authorization, audit access, observability, and initial
tenancy boundaries. Status visibility must remain distinct from privileged
control.

## Decision log

- CF-P09, CF-P10, and CF-P20 through CF-P22 remain open.
- **Starting point confirmed:** use the V1 operator-portal mockup as the
  baseline for iterative refinement. This does not approve a live
  implementation or settle its architecture.
- **Portal issue hierarchy confirmed for the mockup:** the Issue is the parent;
  iterations/plans contain work items, which contain attempts and evidence.
  Quality, PR, and revision-bound review feedback appear beneath the Issue.
  This is a presentation hierarchy, not a settled record-ownership or API
  contract.
- **Dashboard intent confirmed:** provide a global operator view of what is
  happening across Code Factory, not only issue-stage counts. Exact dashboard
  coverage, telemetry signals, and data sources remain open. This checkout
  contains documentation and a static mockup, not a live system; all mockup
  values remain illustrative.
- **Dashboard structure confirmed:** separate Workflow activity from Platform
  health. Specific panels, indicators, and data sources remain open.
- **Agents and models direction confirmed for the mockup:** make agent-run
  activity and model profiles first-class dashboard concerns alongside issue
  workflow and platform health. Run and profile summaries remain illustrative;
  runtime status is unknown until live telemetry is connected.
- **Dedicated Agents page confirmed for the mockup:** manage LangGraph agent
  definitions separately from model-profile configuration and run evidence.
- **Agent-definition boundary approved:** version the graph configuration
  (nodes and edges, instructions, tool bindings, and input/output contracts);
  keep model and endpoint assignments on Model Profiles. The definition
  lifecycle, authorization, and service contract remain open. Editor controls
  are preview-only and do not persist changes.
- **Model Profile management requested for the mockup:** expose create, test,
  activate, and rollback actions in Model Profiles, matching the documented
  Model Profile Operator boundary. Controls remain preview-only; no profile
  API or inference service is connected.
- **PR Feedback scope confirmed for the mockup:** keep it as an inbox for
  revision-bound comments requiring human triage. Answer-only and resolved
  feedback stays in issue history, not the active queue.
- **Sidebar order confirmed for the mockup:** group Dashboard, Work Queue,
  Runs & Evidence, and PR Feedback under Operations; group Agents, Model
  Profiles, and Roles & Access under Configuration. On narrow screens, hide
  the group labels while keeping all navigation buttons in one scrollable row.
- **Sidebar counts removed from the mockup:** navigation buttons use labels
  only, without numeric badges.
- **Dashboard hierarchy approved for the mockup:** Workflow activity is
  primary and Platform health secondary. Health cards show candidate signals
  from the thinktank, not live telemetry; status remains Unknown until
  connected. Exact metrics, SLOs, alert thresholds, ownership, and data
  contracts remain open.
- **Dashboard direction confirmed for the mockup:** make it a global workflow
  overview rather than a second issue list. Its primary overview aggregates
  issue counts across Plan / Preflight, Execution, Quality, and PR review.
  Replace the Dashboard's issue-state indicators with these four stage counts,
  in that order and without explanatory text beneath them. The stage counts
  are read-only; issue filtering and drill-down stay in Work Queue. Count each
  non-closed issue once in its current stage; a blocked issue stays counted in
  the stage where it is blocked. Counts and issue data remain illustrative.
- **Dashboard attention panel confirmed for the mockup:** supplement the stage
  counts with a compact summary of exceptions, such as blocked issues and PR
  feedback awaiting action. Each entry links to its issue hierarchy; the panel
  summarizes exceptions without duplicating the full Work Queue.
- **Dashboard active execution summary confirmed for the mockup:** show the
  active CF-1837 attempt, its running state, and pending required checks under
  Agent runs, with a link to its issue hierarchy.
- **Dashboard awaiting-plan item confirmed for the mockup:** show CF-1842,
  which has no plan or work items yet, separately from blocked and PR-feedback
  exceptions; link it to its issue hierarchy.
- **Work Queue confirmed as the full issue-flow view for the mockup:** keep all
  non-closed issues with the same four indicators, sorting, search, workflow
  details, and issue links. Indicator filters group Needs attention
  (Blocked/In review), Awaiting plan (Ready), and Execution active (In
  progress). Selecting an issue opens its hierarchy.
- **Issue-flow workflow indicators confirmed for the mockup:** show Plan /
  Preflight, Execution, Quality, and PR review states for each sample issue,
  including its current or blocked stage. Use explicit labels rather than
  percentage completion; the indicators remain illustrative, not live status.
- **Issue-title navigation confirmed for the mockup:** dashboard and Work
  Queue issue titles open a dedicated detail page with the issue's iterations,
  plans, work items, attempts/evidence, Quality, PR, and feedback. Issue titles
  do not open summary popups; unrelated secondary actions remain separate.
- **Issue-detail layout confirmed for the mockup:** remove the Current position
  and Authority panels; keep the issue hierarchy as the detail page's content.
- Developer / Project Manager role boundaries remain open. V1 assigns the
  Platform Administrator authority to grant and revoke internal Code Factory
  roles through the Management Portal/API; each change is audited. Its broader
  platform permissions remain open. The V1 Management Portal/API is the
  approved surface for authenticated, authorized operators to activate
  model-profile versions; each activation is audited, and agents cannot change
  profiles.
- Bootstrap the first Platform Administrator through a one-time out-of-band
  assignment to an internal Code Factory principal; record the assignment.
  Subsequent role changes use the authorized Portal/API. The exact bootstrap
  procedure remains open.
- Identity integration must be provider-neutral; GitHub OAuth is the selected
  V1 sign-in adapter. Authentication does not grant Code Factory permissions,
  and authorization must not rely on GitHub-specific roles or team claims.
  Code Factory owns V1 RBAC, including role definitions, assignments, and
  API-enforced authorization. The role/permission matrix and identity mapping
  remain open; role grants and revocations use the authorized Portal/API and
  are audited.
- **Model Profile Operator** is a confirmed V1 role for profile changes,
  separate from broader platform administration. It may create, test, activate,
  and roll back profiles, but cannot access provider secrets, administer RBAC,
  or control the cluster. The Platform Administrator grants or revokes this
  role; profile operators cannot assign privileges.
- Tenant scope is enforced in APIs and storage object keys. Numeric SLOs,
  quotas, broader tenant policy, and the complete role/permission matrix
  remain open.

Associated ADRs (derived design context only):
[0007](../../ADR/0007-inference-profiles-and-run-pinning.md),
[0008](../../ADR/0008-provider-neutral-identity-and-v1-roles.md), and
[0010](../../ADR/0010-agent-definition-and-model-profile-boundary.md).
Mockup presentation choices without an associated decision remain exploratory,
and these links do not approve a live implementation.

## Workflow

An authorized operator reads status through Code Factory APIs and projections;
profile-version updates and role grants/revocations are submitted through the
Management Portal and authorized Code Factory APIs. Privileged operations are
separately authorized, recorded, and enforced by those APIs. The portal does
not bypass gates or control an underlying runtime console.

## Open questions

Which operational actions should each role be allowed to perform, and what
authorization and audit guarantees must enforce that boundary?
