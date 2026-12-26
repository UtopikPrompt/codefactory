# Repository Authentication And Credential Separation

## Status terms

- **CURRENT:** behavior visible in the dirty task-authority v2 source.
- **TARGET:** approved architectural direction not present in source.
- **UNKNOWN:** live deployment, image, credential, or cross-service behavior not
  established by local source.

The capability flow described below is **CURRENT source, dirty/unreleasable**;
it is not evidence that a deployment or released image contains it.

GitHub App installation tokens are the only supported repository credentials.
GitHub Actions submits work using OIDC; interactive submissions require a GitHub
App user access token verified by the gateway, in addition to management login
and its distinct service token. There is no auth-mode
switch, source PAT intake, shared workflow gateway token, or credential fallback.

This is a local implementation change, not a deployment or credential rotation.
Treat any previously exposed PAT as compromised: its owner must revoke/replace it
and audit consumers through a separately authorized process.

## Operator Setup

Before a separately authorized rollout:

1. Create a GitHub App with Contents and Pull requests read/write, Issues read,
   and implicit Metadata read. Both **Only select repositories** and **All
   repositories** installations are supported; prefer selected repositories for
   least privilege. All repositories broadens App installation access, including
   dynamic eligibility when no repository allowlist is configured, but probe and
   execution tokens remain scoped to one repository. Suspended installations and
   missing or unknown repository-selection modes are rejected.
   Organization approvals, branch rules, and human PR review still apply.
2. Provision its PEM in an externally managed Kubernetes Secret in the
   orchestrator namespace. Helm accepts only the Secret name/key; only the
   gateway mounts it. Management, supervisor, workers, task records, and catalogs
   must never receive the PEM. Restrict Secret/RBAC access and backups, namespace
   workload creation, and enable encryption at rest.
3. Set the App ID and Actions audience. Configure `githubAuth.workflowPolicy`
   with the protected branch, workflow path, and allowed events. Empty or omitted
   `githubAuth.repositories` enables dynamic access through verified App
   installations. An optional nonempty list remains an additional restriction,
   including its immutable repository/owner/installation IDs and exact bindings.
   A restriction denial never falls back to dynamic access. Protect the configured
   branch and workflow files in every installed repository.
4. If management is enabled, provision a separate random service-token Secret,
   at least 32 characters without whitespace.
   Only gateway and management reference it. Preserve human Basic/OIDC login;
   neither login method proves GitHub repository access. Enable GitHub App user
   authorization as described below before using interactive submissions.
5. In each source repository install the canonical
   [drain workflow](../../.github/workflows/drain.yaml) through a separately
   authorized remote change. It sets the public gateway URL
   `https://codefactory.utopiklab.com` and audience
   `https://codefactory.utopiklab.com/tasks` directly in its step environment;
   no Actions URL secret or audience variable is required. Verify the audience
   matches `githubAuth.audience`. It always requests OIDC with `id-token: write`.

Use the single [orchestrator example](../../helm/orchestrator/example.values.yaml),
replacing its illustrative App ID and audience. Secret names/keys are chart defaults;
override them in the ignored `helm/orchestrator/local.values.yaml` only when needed.
Provision every referenced Secret out of band. App-key and supervisor-token refs
are always required; management refs are required when management or its OAuth
integration is enabled. Image-pull Secrets are required in both namespaces.
The deploy script checks each rendered Secret name, type, and required data key
before either chart upgrade begins. It never creates Secrets or receives their
contents.

## Dynamic Authorization

Interactive submission and retry require a GitHub App user token. The gateway
calls `/user`, verifies a real GitHub user, verifies that the user's App
installations include this App's repository installation, and requires live
repository `permissions.push`. Client-supplied login, IDs, or permissions are
not accepted. The App must independently have access to the repository.
GitHub API failures, revocation, forks, archived repositories, and suspended or
all-repository installations fail closed. Installation discovery uses the
App-authenticated repository installation endpoint; repository and owner IDs
come from GitHub, not request bodies.

Actions identity is **not human authorization**. The gateway verifies GitHub's
issuer, audience, signature and token times, exact workflow/ref/subject/event,
repository and owner IDs, and App access. Shared policy permits only `issues`
and `workflow_dispatch`; pull requests, `pull_request_target`, arbitrary workflow
paths, and forks are denied. Treat the configured workflow and protected branch
as trusted automation: the canonical issue workflow can process issues opened
by outside contributors. OIDC does not prove the issue author's write access.

```yaml
githubAuth:
   # Keep your verified appId and your dedicated Actions audience.
   workflowPolicy:
      ref: refs/heads/main
      workflow: .github/workflows/drain.yaml
      events: [issues, workflow_dispatch]
   repositories: []
```

Execution still uses fresh, short-lived installation tokens with exactly one
repository ID and explicit read or write permissions. Installation and repository
access are revalidated during credential renewal. User tokens are never stored
in task records, sent to workers, or used as execution credentials. User access
is rechecked at submission/retry, not continuously after acceptance.

## Interactive GitHub Login

In the **same GitHub App**, enable user authorization and expiring user access
tokens. Register the exact callback
`<management.publicOrigin>/auth` and provision its
OAuth client secret out of band in an external Kubernetes Secret. Set:

```yaml
management:
   github:
      clientId: "" # Set the App's OAuth client ID, not its numeric App ID.

secretRefs:
   managementGithubClientSecret:
      name: <pre-provisioned-secret-name>
      key: client-secret
```

The client secret is referenced only by management, never by gateway or workers.
Do not place its contents in tracked values. Management can still show status
without OAuth setup, but interactive submissions fail closed until configured
and connected. Use **Connect GitHub** in the task dialog; a dynamic configuration
accepts an owner/repository name and authorizes it at the gateway.

The server exchanges the one-use authorization code with state, a browser-bound
cookie, PKCE, and the authenticated management subject. The browser receives
only an opaque Secure/HttpOnly/SameSite session cookie, never an access or refresh
token. Sessions last at most one hour (or the grant's shorter lifetime); refresh
tokens are not retained. Disconnect removes the local session, not the GitHub
App authorization. Revoke that separately in GitHub if necessary.

Sessions and pending login state are process-local and bounded. Keep one
management process/replica; restarts require reconnection. Shared durable session
storage is not implemented. HTTPS is required. A generic OIDC proxy must preserve
the same verified subject across login start and callback. Management OIDC's
audience is independent of `githubAuth.audience`, which remains required for
Actions. Configure the real audience in local values; empty repositories no
longer require fabricated repository IDs, but an empty audience is still invalid.
Ensure ingress/proxy logs redact callback queries; the management container
already disables access logs. No live GitHub App, Secret, or deployment setup
is performed by this change.

## Breaking Rollout

Rebuild and explicitly select compatible **gateway, supervisor, worker, and
management** images together before an authorized rollout. Existing image pins
are intentionally untouched. Install the updated source workflow and policy
bindings together; an old client will not authenticate to the new gateway.

The chart API is reference-only. Raw PEMs, PATs, passwords, API keys, and
`registry.create` values are rejected by strict schemas. Secret names and keys
come from chart defaults; change references only in
`helm/orchestrator/local.values.yaml` when needed. Provision fresh Secrets before
rollout; do not point at Secrets owned by
the old release, since the clean-break chart removes Helm-managed Secret objects.
The preflight checks rendered Secret names, types, and required data keys before
either chart is upgraded.

**Drain or separately reconcile queued/running PAT-backed tasks before upgrading.**
Old task credential artifacts are unsupported, cannot execute or retry as App
tasks, and are not silently converted. Restoring an old worker template or Secret
does not restore PAT support. Review task results and existing branch/PR artifacts
before separately authorizing migration or new work. Secret contents remain an
out-of-band operator responsibility.

## Independent Credentials

| Purpose | Configuration | Consumers |
|---|---|---|
| Repository access | `githubAuth` shared policy and `secretRefs.githubAppKey` | Gateway mounts the externally provisioned App PEM and mints repository-scoped installation tokens |
| Task capability signing | `secretRefs.taskCapability` | Supervisor mounts the external 3072-bit RSA private key; gateway mounts only the public key |
| Interactive GitHub identity | `management.github` OAuth client and external client-secret reference | Management keeps user tokens server-side; gateway verifies live access |
| Actions submission | Runner-issued OIDC JWT | Gateway verifies identity and repository binding |
| Management submission/status | `secretRefs.managementServiceToken` | Management and gateway only |
| GHCR image pulls | `imagePullSecrets` in each namespace | Kubelet only; pull Secret is externally provisioned |
| Models | Optional `secretRefs.openaiApiKey` and `secretRefs.coderApiKey` | Respective model clients |
| Human management login | `secretRefs.managementAdminPassword` or `management.oidc` | Management only |

The charts never create credential Secrets. Model refs may be empty only when the
configured endpoint is unauthenticated. Management admin password policy is
validated by the management service at startup; the chart validates its reference.
Human OIDC still requires the configured issuer/audience/JWKS and allowed subjects;
invalid OIDC never falls back to Basic. Browser storage does not hold credentials.

## Values Layout

Orchestrator configuration has chart defaults, one tracked starting example at
`helm/orchestrator/example.values.yaml`, and one operator-local override at
`helm/orchestrator/local.values.yaml`. The example omits `secretRefs`, so the
reference-only chart defaults remain authoritative unless the local override
intentionally changes a Secret name or key. The deploy script applies chart
defaults plus the local override; copy desired nonsecret example settings into
that local file before deployment. Inference normally uses its chart defaults.

Secret references are names and data-key identifiers, never secret material.
Keep credential values out of all Helm values. The local override is ignored by
Git; restrict its permissions to the operator (`chmod 600`). Avoid a second
override or refs file, since later Helm values silently replace earlier values.
Never copy illustrative App IDs or repository policy into a real deployment.
Missing audience and App identity must be filled with verified inputs; optional
repository restrictions need verified IDs and bindings.

Local checks: `python3 -m unittest discover -s helm -p 'test_*.py' -v` tests the
charts and default/example/local layering. Run `helm lint helm/inference` and
`helm lint helm/orchestrator --values helm/orchestrator/example.values.yaml
--values helm/orchestrator/local.values.yaml` for chart validation. The deploy
preflight checks live Secret names, data keys, and types without printing Secret
data.

Helm release records still contain nonsecret names and settings, but no credential
values or rendered credential Secrets. Restrict release/Secret RBAC and backups.
Never dump rendered manifests, run `helm get values`, enable `--debug` or shell
tracing, or send secrets in command arguments. No secret-manager integration is
installed by this repository.

## Secret Provisioning

The chart only references pre-provisioned Kubernetes Secrets. It never creates
credential Secrets or accepts credential values. This application repository
does not contain a canonical dotenv bundle or deployment command. Secret creation,
rotation, and deployment selection belong to the separately authorized
[Infra operations repository](https://github.com/UtopikLab/infra-codefactory);
their current live procedure is **UNKNOWN** in this source workspace.

| Secret | Namespace | Required data key | Purpose |
|---|---|---|---|
| `codefactory-ghcr-pull` | `inference`, `orchestrator` | `.dockerconfigjson` | GHCR image pulls; type `kubernetes.io/dockerconfigjson` |
| `codefactory-github-app-key` | `orchestrator` | `private-key.pem` | GitHub App PEM; mounted only by gateway |
| `codefactory-task-capability` | `orchestrator` | `private-key.pem`, `public-key.pem` | External 3072-bit RSA task-capability key pair; private key to supervisor only, public key to gateway only |
| `codefactory-management-service` | `orchestrator` | `token` | Management/gateway service token when management is enabled |
| `codefactory-management-admin-password` | `orchestrator` | `password` | Human admin login when admin auth is enabled |
| configured model-key Secret | `orchestrator` | `api-key` | Optional OpenAI/coder endpoint credentials |
| configured OAuth client Secret | `orchestrator` | `client-secret` | Optional management GitHub OAuth |

Secret names and key identifiers live in chart defaults. Operator-local
nonsecret overrides must not contain credential material. Do not put credentials
in command arguments, shell history, tracked files, or logs. Use a
read-packages-only GHCR token, the intended GitHub App PEM, the external
task-capability key pair, a valid management service credential, and a valid
management admin password. Optional model/OAuth values remain separate and may
be omitted only when their integrations are disabled.

An authorized Infra procedure must verify each rendered Secret name, type, and
required data key without reading or printing Secret values. It must provision
the 3072-bit task-capability private/public pair so only the supervisor receives
the private key and only the gateway receives the public key. Rotation remains a
separate authorization; deleting local files or old Helm revisions is not
credential rotation.

Use a random management token. Restrict Secret read/write RBAC, encrypt etcd and
backups, use read-only mounts for file
credentials, and avoid placing values in shell arguments or logs. Kubernetes
Secret data is base64-encoded, not encrypted by that encoding.

## Identity And Broker Contract

The gateway verifies RS256 JWTs with PyJWT/cryptography, fixed GitHub issuer and
JWKS endpoints, a five-minute key cache, and no redirects or token-selected keys.
Audience, integer time claims, maximum ten-minute lifetime, immutable repository
and owner IDs, and exact workflow/ref/subject/event tuples must match. Fork/PR
and environment subjects are not accepted by branch-only policies. A trusted
workflow caller is authorized only for its configured repository, including retry.

Branch-only bindings accept both GitHub default subject encodings:
`repo:OWNER/REPO:ref:REF` and
`repo:OWNER@OWNER_ID/REPO@REPOSITORY_ID:ref:REF`. Names, canonical positive
decimal IDs, and the full ref suffix must match exactly; custom subjects are
not supported. Immutable IDs must match the signed claims and independently
configured repository policy IDs or live App-authenticated GitHub metadata.
Explicit policy `sub` values remain in the canonical name-only form; the
immutable form represents the same binding, not an additional permission.
Combined workflow/repository policies must satisfy both sets of restrictions.

Management sends identities, never user-supplied repository credentials. Its
service token is an intentionally trusted operator-service credential with broad
task status access; repository submission is still bounded by App policy. This
is not multi-tenant isolation. Separate gateways/namespaces for distinct trust domains.

**CURRENT:** the gateway owns task-state SQLite v2 and creates no task-specific
Secret object. The
supervisor signs short-lived RS256 `supervisor-broker` JWTs for its control-plane
requests and a task/attempt-bound RS256 `task-capability` JWT after claiming a
task. The gateway verifies and seals that capability; the worker receives it as
`TASK_CAPABILITY` and sends it as an ordinary Bearer authorization value.

Routes are deliberately separate:

- supervisor control plane: `/api/v1/supervisor/tasks/*`, authenticated with a
  `supervisor-broker` signature;
- worker credential renewal: `/api/v1/tasks/{task_id}/broker`;
- worker candidate result: `/api/v1/tasks/{task_id}`;
- supervisor terminal result: `/api/v1/supervisor/tasks/{task_id}`.

The worker broker checks the sealed capability and active task/attempt binding,
then returns a short-lived, repository-scoped GitHub App installation token.
The supervisor separately obtains a write-scoped installation token through its
signed control-plane route. Workers remain read-only and cannot request the
supervisor grant. The gateway does not create, bind, or clean up per-task
Kubernetes Secrets.

No credentials belong in issue text, URLs, model context, patches, task payloads,
policies, or logs. Redaction is not universal secret detection. Installation
tokens already issued by GitHub remain valid until GitHub expiry; deleting local
state does not remotely revoke them.

## Transport And Isolation

Use verified HTTPS from workflows, workers, supervisor, and management to the
gateway and from credential clients to GitHub. All credential-bearing clients
reject redirects. `gateway.transportMode: edge-tls` means infrastructure enforces
TLS; forwarded headers do not authenticate callers or prove secure transport.
Restrict direct port 8000/Service/NodePort access with enforced network policy or
firewalls. The chart does not install or verify that isolation.

`gateway.ingress.tlsTermination: internal` uses Traefik `websecure` and requires
the configured certificate Secret. `external` uses `web` behind an external TLS
proxy and no in-cluster TLS reference. Set `gateway.ingress.host` to the forwarded
Host, independently of the public HTTPS `supervisor.config.acceptor-url`. Keep
`web` free of global redirects for this route. Verify DNS, certificates, worker
reachability, edge-to-ingress restrictions, and denied backend bypasses separately.
The nonsecret example includes an external route, not complete security isolation.

For `k8s-node01` behind UtopikLab's existing wildcard-certificate reverse proxy,
the organization profile selects `external`: public clients use verified HTTPS
and the proxy uses HTTP to ingress. No certificate belongs on the node. Preserve
`edge-tls`; there is no trusted-proxy CIDR setting in the gateway and forwarded
headers grant no authority. Restrict backend access to the actual proxy sources
with infrastructure controls. The exact public origin and forwarded Host must be
confirmed before replacing defaults; a wildcard certificate does not select a
service hostname. This requires an organization-value override, not a new chart
transport mode or a TLS Secret exception in deployment preflight.

Runtime `local-http` is loopback-only development and is disallowed by the chart.
Missing/unknown transport modes fail startup. Worker local tests have their own
explicit local-HTTP opt-in; production broker access still requires HTTPS.

## Task Lifecycle

HTTP 202 acknowledges a durable queued task, not completion. Catalog/runtime
pinning and immutable hashed catalogs are unchanged. Duplicate submission
revalidates repository access but cannot replace the task. Worker candidates
require the sealed task capability and matching task/repository/issue/attempt;
only the separately signed supervisor can report terminal completion with a
human-review PR. The gateway owns task registration and state, not worker
dispatch or GitHub publication.

Task status is `queued`, `running`, `completed`, or `failed`. The gateway DB is
schema version 2 and fails closed rather than adopting or migrating an older
database in place. There is no post-task cleanup state, reconciler, or `/sync`
route.

For a failed task, resolve its cause before intentionally running the source
workflow with `retry_task_id`. OIDC is bound to the stored repository and the
workflow run ID is the retry key. Retry creates one new child task while
preserving history. Running/completed tasks cannot restart; old PAT tasks and
pre-v2 databases require separate operator reconciliation.

`gateway.taskJobTtlSecondsAfterFinished` controls supervisor-created Job retention
(default 86400, range 1-604800). The suspended seed has no TTL. Finished-Job GC can remove Pods/logs but not gateway DB records.
No historical Jobs, image pins, catalog hashes, or credentials are migrated here.

## Verification Boundary

Local signed-JWT, mocked App/broker, orchestrator, and Helm checks do not prove
live App installation grants, TLS/network reachability, namespace isolation,
sandbox support, PVC durability, model behavior, or end-to-end PR publication.
Those are separately authorized deployment acceptance checks. This change does
not create Apps/Secrets, rotate credentials, restart workloads, or submit work.
