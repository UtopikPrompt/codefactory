# codefactory

See the [documentation index](./docs/README.md) for the V1 delivery plan, business
needs, proposed C4 views, and thinktanks.

The [V1 logical contracts](./contracts/v1/README.md) are the implementation
artifacts for CFV1-007 and the CFV1-012 Phase 2 decision contract. They remain
bounded by the authoritative ADRs and explicitly identify unresolved fields.

This repository is a Kubernetes microservice monorepo scaffold. Each accepted
V1 boundary owns an independent directory, build context, image, process, and
release version under `services/`:

- `issue-gateway`
- `planning`
- `gate-provider`
- `workflow-runtime`
- `workspace`
- `model-gateway`
- `publication`
- `identity-management`
- `evidence`
- `management-api`

Every service currently exposes only operational health/readiness routes.
Provider clients,
credentials, databases, external endpoints, Temporal/LangGraph wiring, and
product APIs remain unimplemented until their specific plan task requires them.

Build a service independently:

```bash
docker build -t codefactory/issue-gateway:0.1.0 services/issue-gateway
```

The chart in `deploy/helm/codefactory` creates all services:

```bash
helm template codefactory deploy/helm/codefactory \
  --set services[0].image.repository=codefactory/issue-gateway \
  --set services[0].image.tag=0.1.0
```

The scaffold does not deploy or publish anything. Kubernetes workloads use a
non-root user, read-only root filesystem, dropped capabilities, ServiceAccounts
without token automount, probes, and a default-deny NetworkPolicy baseline.
