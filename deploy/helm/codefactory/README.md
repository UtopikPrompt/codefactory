# Code Factory chart

This chart is a deployment scaffold for the full V1 microservice topology. It
contains no provider endpoint, model endpoint, database URL, secret, image
registry, ingress, or production scaling policy.

Services and their independent image versions are listed in `values.yaml`.
Each Deployment uses only its own service image. Add concrete configuration and
dependencies only in the implementation task that requires them.

Render without deploying:

```bash
helm template codefactory .
```

The chart defaults to one replica per service and an internal-only
`ClusterIP`. Network egress is restricted to sibling Code Factory pods and DNS
until an accepted integration requires an explicit allowlist.
