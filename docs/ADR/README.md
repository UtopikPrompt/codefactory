# Code Factory Architecture Decision Records

[`docs/thinktanks`](../thinktanks/README.md) is the authoritative input set for
ADR derivation. Thinktanks include accepted directions as well as open and
proposed material; ADRs record only the architecture accepted from that input.
The ADRs in this directory are therefore the authoritative accepted-architecture
source for [`docs/plan`](../plan/v1/README.md). A thinktank proposal or open
question remains proposed or open unless an ADR explicitly accepts its stated
scope.

A source status such as **recorded**, **confirmed**, **resolved**, or
**approved** describes only the stated design scope, not implementation: Code
Factory is **NOT IMPLEMENTED**, and these records do not approve implementation.

## Decisions

| ADR | Decision |
| --- | --- |
| [0001 — Ready intake and revocation](./0001-ready-intake-and-revocation.md) | GitHub Projects `Ready`, GraphQL reconciliation, and revocation behavior |
| [0002 — Coordinated domain planning](./0002-coordinated-domain-planning.md) | Orchestrator-coordinated domain-specialist planning without gate authority |
| [0003 — Gate sequencing](./0003-gate-sequencing.md) | Preflight before execution and Quality before publication |
| [0004 — Workflow runtime](./0004-workflow-runtime.md) | LangGraph execution with Temporal on Kubernetes as durable control plane |
| [0005 — Workflow and evidence storage](./0005-workflow-and-evidence-storage.md) | PostgreSQL structured records and S3-compatible artifacts |
| [0006 — Isolated execution attempts](./0006-isolated-execution-attempts.md) | Ephemeral Kubernetes Jobs using Kata Containers |
| [0007 — Inference profiles and run pinning](./0007-inference-profiles-and-run-pinning.md) | Local llama.cpp V1 inference and version-pinned profiles |
| [0008 — Provider-neutral identity and V1 roles](./0008-provider-neutral-identity-and-v1-roles.md) | GitHub OAuth behind a provider-neutral identity boundary; Code Factory RBAC |
| [0009 — Repository publication and human review](./0009-repository-publication-and-human-review.md) | Quality-gated publication with human merge and closure authority |
| [0010 — Agent definition and model profile boundary](./0010-agent-definition-and-model-profile-boundary.md) | Separate versioned agent-graph configuration from model profiles |
| [0011 — Phase 2 intake and planning contract](./0011-phase-2-intake-and-planning-contract.md) | Structured intake reconciliation, domain responsibility, and source-change handling |

## Source coverage and limits

- The [Prior Feature Assessment](../thinktanks/prior-feature-assessment/README.md)
  remains **PROPOSED / EXPLORING / NOT IMPLEMENTED**. Its four `Adopt now`
  items are current design-and-validation proposals, not accepted
  architecture:
  - the validation/implementation-gate register;
  - the versioned deterministic orchestration regression corpus;
  - output-specific evidence templates and criterion-specific Quality
    judging; and
  - digest-bound provenance for agent definitions, tool bundles, and activated
    model profiles.
- Its `Consider later` items remain deferred and its `Reject for V1` items are
  outside accepted V1 architecture. In particular, they do not acquire
  decision status through ADR-0002, ADR-0007, or any other record.
- Mockup-specific presentation choices in
  [Operator Access and Operations](../thinktanks/operator-access-and-operations/README.md)
  are intentionally not promoted into separate architecture decisions. They
  remain directions for an illustrative, non-live mockup unless a source
  explicitly assigns broader architectural scope.
- Provider, module, API, topology, schema, and operational details identified
  as open in the thinktanks remain open even when a narrower V1 direction is
  recorded in an ADR.
- The plan may translate accepted ADR scope into derived implementation detail,
  but it must not cite itself or another plan artifact as architectural evidence.
  Open or proposed dependencies must remain visibly labeled and block dependent
  implementation until accepted through the thinktank-to-ADR chain.
