# ADR-0005: Workflow and Evidence Storage

## Status

The V1 storage direction is confirmed. Schemas, exact providers, and
operational details remain open. Code Factory is **NOT IMPLEMENTED**; this
record is not implementation approval.

## Context

Workflow records and evidence need durable, revision-linked traceability.
Large evidence artifacts have different storage needs from structured state
and metadata, and their retention must be distinguishable from audit-record
retention.

## Decision

- Use PostgreSQL for structured workflow state and evidence metadata.
- Use S3-compatible object storage for large evidence artifacts; link artifacts
  from structured records using stable references and hashes.
- Keep evidence-artifact and audit-record retention policies separate.
- Encrypt and back up PostgreSQL and object storage, and scope tenant access in
  APIs and object keys.

## Consequences

Structured state and artifact bytes have distinct storage responsibilities,
with references and hashes connecting them. Retention and tenant scoping must
be addressed in both the records and object-storage access path.

## Alternatives and limitations

- Exact schemas, serialization, provider implementations, and record ownership
  remain open.
- Retention periods, key management, backup schedules, recovery objectives,
  and access-control details remain open.
- No deployment topology, storage service boundary, or object-key format is
  selected here.
- Digest-bound evidence provenance is a separate proposed requirement in the
  Prior Feature Assessment, not a settled extension of this storage direction.

## Sources

- [Execution and Recovery thinktank](../thinktanks/execution-and-recovery/README.md)
  — confirmed storage direction and unresolved schema/provider/operations
  details.
- [Platform Contracts and Traceability thinktank](../thinktanks/platform-contracts-and-traceability/README.md)
  — unresolved authoritative-record ownership and module/API boundaries.
- [Prior Feature Assessment](../thinktanks/prior-feature-assessment/README.md)
  — proposed digest-bound provenance requirements with exploring status.
