# ADR-0008: Provider-Neutral Identity and V1 Roles

## Status

Provider-neutral identity, GitHub OAuth as the V1 sign-in adapter, and
Code-Factory-owned RBAC are recorded V1 choices. Role boundaries are partly
confirmed; the role matrix, identity mapping, and bootstrap procedure remain
open. Code Factory is **NOT IMPLEMENTED**; this is not implementation
approval.

## Context

Authentication by an external identity provider must remain separate from
authorization inside Code Factory. Privileged role and model-profile actions
need explicit internal authority and an audit trail.

## Decision

- Keep the identity boundary provider-neutral and use GitHub OAuth as the V1
  sign-in adapter. Authentication alone grants no Code Factory permissions.
- Make role definitions, assignments, and API-enforced authorization owned by
  Code Factory; do not derive permissions from GitHub roles or team claims.
- Have a Platform Administrator grant and revoke internal Code Factory roles
  through authorized Code Factory APIs/Management Portal, with changes
  audited. Bootstrap the first Platform Administrator once by an out-of-band
  assignment to an internal principal and record it.
- Define a separate Model Profile Operator role that may create, test,
  activate, and roll back profiles, but may not access provider secrets,
  administer RBAC, grant privileges, or control the cluster.

## Consequences

The provider authenticates users but does not decide their Code Factory
permissions. Role changes and profile operations must be authorized and
audited by Code Factory APIs, not trusted solely to portal controls.

## Alternatives and limitations

- The complete role/permission matrix, mapping from authenticated identities
  to internal principals, and broader Platform Administrator permissions are
  open.
- The one-time bootstrap provisioning procedure remains open.
- Developer / Project Manager permissions and other identity/API contracts
  are not settled here.
- This provider-neutral boundary is not approval of additional sign-in
  providers or provider-specific authorization claims.

## Sources

- [Operator Access and Operations thinktank](../thinktanks/operator-access-and-operations/README.md)
  — selected identity adapter, internal RBAC, role boundaries, and bootstrap.
- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — profile operator boundary and profile-activation authority.
