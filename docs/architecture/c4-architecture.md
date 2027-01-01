# Code Factory C4 Architecture

**Status: DRAFT / PROPOSED / NOT IMPLEMENTED.** These diagrams are a planning
view derived from the accepted-architecture scope in the
[ADRs](../ADR/README.md). The [thinktanks](../thinktanks/README.md) are the
authoritative inputs for ADR derivation, including open and proposed material.
This document is not architectural evidence and does not settle a deployment
topology or describe verified running code. CF-P proposals remain open unless an
ADR explicitly accepts the stated scope.

The diagrams use C4 context, container, and component views. A code-level view
is intentionally omitted because no implementation design is accepted. The
Model Gateway's V1 inference backends are locally hosted
llama.cpp API endpoints;
additional external providers are not selected for V1. The user has also
selected PostgreSQL for structured workflow records and S3-compatible object
storage for large evidence artifacts, plus ephemeral Kubernetes Jobs using
Kata Containers for accepted execution attempts. Evidence and audit retention
are separate; both stores are encrypted and backed up, with tenant scope in
APIs and object keys. Workers use a non-root, default-deny baseline. The
repository/PR adapter is provider-neutral, with GitHub preferred for
GitHub-hosted targets. Exact schemas, target bindings, runtime enforcement, and
operational policy details remain open.

## C1 — System context

This view shows Code Factory's proposed boundary and its external actors and
systems. GitHub Projects and Issues are the recorded V1 intake source.
Repository/PR publication is shown separately because the target repository
binding and adapter contract remain open under CF-P12.

```mermaid
C4Context
    title Proposed Code Factory - System Context

    Person(issue_user, "Issue / PR participant", "Provides task context or reviews a published PR; exact role permissions are not settled.")
    System_Boundary(factory_boundary, "Code Factory (proposed)") {
        System(factory, "Code Factory", "Coordinates planning, gates, execution, validation, and feedback.")
    }
    System_Ext(projects, "GitHub Projects and Issues", "Recorded V1 source for Ready eligibility and issue context.")
    System_Ext(code_host, "Repository and PR review surface", "Target repository and publication binding remain open.")
    System_Ext(identity_provider, "Identity provider", "V1 adapter: GitHub OAuth; Code Factory identity boundary remains provider-neutral.")
    System_Ext(llama_cpp, "Local llama.cpp API endpoint(s)", "Selected V1 inference backend; configured deployment targets may differ by agent profile.")

    Rel(issue_user, projects, "Creates or updates issue and Ready status; actor authorization details remain open")
    Rel(projects, factory, "Supplies eligible issue state and changes")
    Rel(factory, identity_provider, "Authenticates portal/API users through a replaceable identity-provider boundary")
    Rel(factory, code_host, "Publishes a Quality-validated patch")
    Rel(code_host, issue_user, "Presents the PR for human review")
    Rel(code_host, factory, "Returns PR review comments")
    Rel(factory, llama_cpp, "Requests inference through the Model Gateway")
```

## C2 — Logical containers

The three core modules are proposed logical boundaries, not a decision to
deploy three services. The source leaves shared versus separate runtime
deployment open. The source's earlier V1 record deferred Temporal, but the
current V1 scope direction includes all thinktank feature areas. Durable
workflow capability is in scope, and the user has selected Temporal on
Kubernetes as its control plane with LangGraph for agent execution. Deployment
topology and storage implementation details remain open. The Model Gateway
connects to locally hosted llama.cpp API endpoint(s) for V1 inference. Each
agent type can use a versioned profile targeting a configured endpoint and
model, allowing CPU/GPU placement to vary for testing. External providers are
not selected for V1.

```mermaid
C4Container
    title Proposed Code Factory - Logical Containers

    Person(issue_user, "Issue / PR participant", "Supplies task context and reviews PRs.")
    System_Boundary(factory_boundary, "Code Factory (proposed)") {
        Container(issue_gateway, "Issue Gateway", "Logical module / IssueGateway API", "Normalizes issue-provider facts and eligibility events.")
        Container(agents, "Agents", "Logical module / AgentWorkflow API; LangGraph selected for V1", "Coordinates plans, execution, gate handoffs, workflow state, and evidence.")
        ContainerDb(workflow_store, "Workflow state and evidence metadata", "PostgreSQL (selected)", "Stores structured task state, revisions, verdicts, and evidence metadata.")
        ContainerDb(evidence_store, "Evidence artifacts", "S3-compatible object storage (selected)", "Stores large artifacts linked from PostgreSQL by stable references and hashes.")
        Container(model_gateway, "Model Gateway", "Logical module / ModelGateway API; local llama.cpp API endpoints selected for V1", "Resolves each agent type's versioned profile to a configured endpoint and model; does not own workflow, gate, or publication authority.")
        Container(temporal, "Temporal", "Temporal on Kubernetes", "Selected V1 durable control plane; dispatches bounded LangGraph activities.")
    }
    System_Ext(projects, "GitHub Projects and Issues", "Recorded V1 intake source.")
    System_Ext(repository, "Target repository and code-host surface", "Provider-neutral adapter; GitHub preferred for GitHub-hosted targets; target binding remains open.")
    System_Ext(llama_cpp, "Local llama.cpp API endpoint(s)", "Selected V1 inference backend; targets may differ by agent profile.")

    Rel(projects, issue_gateway, "Provides Ready issue snapshots and changes")
    Rel(issue_gateway, agents, "Supplies normalized tickets and ticket events")
    Rel(agents, workflow_store, "Persists structured workflow state and evidence metadata")
    Rel(agents, evidence_store, "Stores large artifacts and records stable references and hashes")
    Rel(agents, model_gateway, "Submits inference requests")
    Rel(model_gateway, llama_cpp, "Sends V1 inference requests")
    Rel(agents, repository, "Uses workspace and publication interfaces; publishes only after integrated Quality passes")
    Rel(temporal, agents, "Dispatches bounded LangGraph activities; does not execute graph nodes")
```

## C3 — Agents components

The source gives the Agents module the workflow-coordination responsibility,
but keeps gate verdicts and external publication authority separate. The
component relationships below are proposed contracts, not implementation
evidence.

```mermaid
C4Component
    title Proposed Agents Module - Components

    Container_Boundary(agents_boundary, "Agents module (proposed)") {
        Component(workflow, "AgentWorkflow / workflow orchestrator", "LangGraph selected for V1", "Coordinates task state and bounded planning, execution, and feedback.")
        Component(planners, "Domain planners", "Specialist agents", "Produce domain plans, dependencies, and acceptance criteria.")
        Component(preflight, "Preflight evaluator", "GateProvider contract proposed", "Returns a verdict for the exact coherent plan revision.")
        Component(executors, "Execution agents", "Ephemeral Kubernetes Jobs + Kata Containers (selected)", "Execute only accepted bounded work in an attempt-scoped sandbox.")
        Component(quality, "Quality evaluator", "GateProvider contract proposed", "Validates the exact patch and evidence; does not publish.")
        Component(workspace_port, "RepositoryWorkspacePort", "Logical interface", "Provides scoped workspace and integration operations.")
        Component(repository_adapter, "RepositoryAdapter", "Logical interface", "Publishes and reads PR feedback; provider binding is open.")
        Component(trace, "Workflow state and trace", "Logical responsibility", "Links task, plan, verdict, patch, evidence, PR, and feedback revisions.")
    }
    Container_Ext(issue_gateway, "Issue Gateway", "Logical module", "Normalizes source issue state and changes.")
    Container_Ext(model_gateway, "Model Gateway", "Logical module", "Resolves versioned agent-type profiles to configured llama.cpp endpoints and models.")
    System_Ext(repository, "Target repository and PR surface", "External repository/workspace and review surface.")

    Rel(workflow, issue_gateway, "Reads normalized task context")
    Rel(workflow, planners, "Assigns bounded planning work")
    Rel(planners, workflow, "Returns domain plans and criteria")
    Rel(workflow, preflight, "Submits coherent plan revision")
    Rel(preflight, workflow, "Returns revision-bound verdict")
    Rel(workflow, executors, "Dispatches only after matching ACCEPT")
    Rel(executors, model_gateway, "Requests inference through its configured, versioned profile")
    Rel(executors, workspace_port, "Uses authorized scoped workspace")
    Rel(executors, quality, "Submits patch and actual check evidence")
    Rel(quality, workflow, "Returns patch-bound verdict")
    Rel(workflow, trace, "Records transitions, references, and budget use")
    Rel(workflow, repository_adapter, "Requests publication only after integrated Quality PASS")
    Rel(workspace_port, repository, "Resolves base and integrates scoped work")
    Rel(repository_adapter, repository, "Creates or updates PR and reads feedback")
```

## Boundaries and source status

- The Issue Gateway, Agents, and Model Gateway are **proposed core modules**
  (CF-P05 through CF-P07 and CF-P16). Their APIs, topology, and authorization
  are not fully decided. The V1 storage direction is selected: PostgreSQL for
  structured records and S3-compatible object storage for artifacts. Evidence
  and audit retention are separate; both stores are encrypted and backed up.
  Tenant scope is enforced in APIs and object keys. Schemas, exact storage
  providers, retention periods, key management, and recovery details remain
  open.
- The Model Gateway connects to locally hosted llama.cpp API endpoints for V1
  inference. Agent types bind to named, versioned profiles that resolve to
  configured endpoints/deployments and approved models. Profile remapping for
  testing without agent-code changes (including CPU/GPU targets) is required in
  V1; exact profile contents and assignments, external provider adapters,
  capability mapping, and data-handling policy remain open. Do not silently
  fall back across inference providers; return explicit failure unless an
  approved profile selects another provider. Each workflow run
  pins its profile-version mapping at start; changes apply only to new runs,
  while retries and resumes retain the pinned mapping. Only an authenticated,
  authorized operator may activate an audited profile version; agents cannot
  change profiles. Profile changes use the Management Portal through
  authorized Code Factory APIs. Identity integration is provider-neutral, with
  GitHub OAuth selected as the V1 adapter. Authorization belongs to Code
  Factory: V1 role definitions, assignments, and API enforcement are internal,
  not sourced from GitHub-specific roles or team claims. Exact role/permission
  matrix, identity-to-principal mapping, and Platform Administrator
  permissions beyond RBAC remain open. Role assignments are managed through
  the Management Portal and authorized Code Factory APIs, with every change
  audited. Bootstrap the first Platform Administrator out of band once and
  record the assignment; the exact procedure remains open. V1 includes a
  dedicated Model Profile Operator role for profile
  changes, separate from broader platform administration. It may create, test,
  activate, and roll back profiles, but cannot access provider secrets,
  administer RBAC, or control the cluster. The Platform Administrator grants
  or revokes Code Factory role assignments through the Management Portal/API;
  each change is audited. Broader platform permissions remain open.
- Ephemeral Kubernetes Jobs using Kata Containers are the selected V1 execution
  unit. Workers are non-root and unprivileged, have no host mounts or
  credentials, deny network egress by default, use attempt-scoped workspaces
  and bounded resources, and are cleaned up. RuntimeClass availability,
  allowlists, enforcement, numeric limits, and incident handling remain open.
- Preflight evaluates a plan; Quality evaluates executed work before
  publication. The workflow orchestrator coordinates but does not issue either
  gate verdict (CF-D02, CF-D03, CF-P02, CF-P15).
- Human PR review returns feedback to the Factory; feedback does not by itself
  authorize scope expansion (CF-D04, CF-P04). Merge remains human-controlled
  and issue closure remains human-authorized; neither is automated in V1.
- The repository/PR adapter is provider-neutral. GitHub is the preferred first
  adapter for GitHub-hosted targets; actual repository/provider binding remains
  open.
- Evidence-artifact and audit-record retention policies remain separate;
  PostgreSQL and object storage are encrypted and backed up. Tenant scope is
  enforced in APIs and storage object keys. Retention periods, recovery
  objectives, numeric SLOs, and quota targets remain open.
- GitHub Projects `Ready` and GraphQL polling are recorded V1 choices, while
  CF-P13 remains open for details such as snapshots and transition evidence.
  This draft preserves that distinction rather than resolving it.
- The source's original V1 record deferred Temporal. The user has since
  selected LangGraph plus Temporal on Kubernetes for V1. Runtime enforcement,
  storage implementation, and deployment details remain open; this does not
  make the architecture implemented. PostgreSQL and S3-compatible object
  storage are selected for structured records and large evidence artifacts,
  respectively. Ephemeral Kubernetes Jobs using Kata Containers are selected
  for bounded execution attempts; detailed sandbox policy remains open.

## Open questions

- Reconcile the recorded V1 intake choices with the remaining CF-P13 details.
- Settle module/API, record-ownership, and repository/PR-provider contracts
  (CF-P03, CF-P05, CF-P07, CF-P12).
- Decide which durability, recovery, and security guarantees justify optional
  runtime components (CF-P08, CF-P11, CF-P17, CF-P19).

## Validation

Mermaid C4 source was reviewed for structure. Rendering is unverified because
the Mermaid CLI (`mmdc`) is not installed; no renderer or dependency was
installed.
