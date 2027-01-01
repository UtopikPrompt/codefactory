#!/usr/bin/env python3
import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from jsonschema import Draft202012Validator, FormatChecker


CONTRACT_DIRECTORY = Path(__file__).resolve().parent
REPOSITORY_ROOT = CONTRACT_DIRECTORY.parents[1]
SCHEMA_PATH = CONTRACT_DIRECTORY / "codefactory-logical-contract.schema.json"
MANIFEST_PATH = CONTRACT_DIRECTORY / "contract-manifest.json"
EXPECTATIONS_PATH = CONTRACT_DIRECTORY / "fixture-expectations.json"
FIXTURE_DIRECTORIES = (
    CONTRACT_DIRECTORY / "fixtures" / "canonical",
    CONTRACT_DIRECTORY / "fixtures" / "adversarial",
)
DOCUMENTATION_PATHS = (
    CONTRACT_DIRECTORY / "README.md",
    REPOSITORY_ROOT / "docs" / "progress" / "implementation-progress.md",
)
FORBIDDEN_KEYS = {"credential", "credentials", "password", "secret", "secrets", "token", "tokens"}
ROUTING_KEY_PARTS = {"provider", "endpoint", "deployment", "model", "backend", "route", "routing"}
FAIL_CLOSED_STATUSES = {
    "ERROR",
    "FAIL",
    "FAIL/STALE_REVISION",
    "DENY",
    "UNKNOWN",
    "NOT_RUN",
    "OPEN",
}
OVERALL_STATUSES = {"PASS", "FAIL", "NOT_RUN", "ERROR"}
RAW_FINDING_STATUSES = FAIL_CLOSED_STATUSES | {"PASS"}


def load_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read JSON from {path}: {error}") from error


def validate_fixture_expectations(data: Any) -> dict[str, Any]:
    expectations = data
    if not isinstance(expectations, dict):
        raise ValueError("fixture expectations must be a JSON object")
    if set(expectations) != {"expectationVersion", "fixtures", "catalogs"}:
        raise ValueError("fixture expectations has unexpected or missing top-level fields")
    if expectations["expectationVersion"] != "codefactory-fixture-expectations/v1":
        raise ValueError("fixture expectations has an unsupported version")
    fixtures = expectations["fixtures"]
    catalogs = expectations["catalogs"]
    if not isinstance(fixtures, dict) or not isinstance(catalogs, dict):
        raise ValueError("fixture expectations fixtures and catalogs must be objects")
    if set(catalogs) != {"canonical", "adversarialContext"}:
        raise ValueError("fixture expectations catalogs are incomplete or unexpected")
    for path, expected in fixtures.items():
        if not isinstance(path, str) or Path(path).is_absolute() or not path.startswith(
            "contracts/v1/fixtures/"
        ):
            raise ValueError("fixture expectation paths must be repository-relative fixture paths")
        if not isinstance(expected, dict) or set(expected) != {
            "directStatuses",
            "contextStatuses",
        }:
            raise ValueError(f"malformed fixture expectation for {path}")
        for field in ("directStatuses", "contextStatuses"):
            statuses = expected[field]
            if not isinstance(statuses, list) or any(
                not isinstance(status, str) or status not in RAW_FINDING_STATUSES
                for status in statuses
            ):
                raise ValueError(f"malformed {field} in fixture expectation for {path}")
    for name, statuses in catalogs.items():
        if not isinstance(statuses, list) or any(
            not isinstance(status, str) or status not in RAW_FINDING_STATUSES
            for status in statuses
        ):
            raise ValueError(f"malformed catalog expectation for {name}")
    return expectations


def load_fixture_expectations() -> dict[str, Any]:
    return validate_fixture_expectations(load_json(EXPECTATIONS_PATH))


def check_forbidden_keys(value: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key.casefold() in FORBIDDEN_KEYS:
                errors.append(f"{child_path}: secrets and credentials are not contract data")
            errors.extend(check_forbidden_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(check_forbidden_keys(child, f"{path}[{index}]"))
    return errors


def check_gateway_routing_overrides(record: Any) -> list[str]:
    if not isinstance(record, dict) or record.get("kind") != "ModelGatewayRequest":
        return []
    spec = record.get("spec")
    if not isinstance(spec, dict):
        return []
    errors: list[str] = []
    for key in spec:
        normalized = "".join(character for character in key.casefold() if character.isalnum())
        if any(part in normalized for part in ROUTING_KEY_PARTS):
            errors.append(
                f"$.spec.{key}: agent-supplied provider/endpoint/deployment/model routing is forbidden"
            )
    return errors


def check_semantics(record: dict[str, Any]) -> list[str]:
    spec = record["spec"]
    errors: list[str] = []

    def require_reference_kind(reference: dict[str, Any], path: str, kind: str) -> None:
        if reference["kind"] != kind:
            errors.append(f"{path}.kind: expected {kind}, found {reference['kind']}")

    if record["kind"] == "Task":
        require_reference_kind(spec["source"], "$.spec.source", "SourceSnapshot")

    if record["kind"] == "SourceSnapshot":
        if (
            spec["eligibility"] == "Ready"
            and spec["status"]["value"] != "Ready"
        ):
            errors.append(
                "$.spec.status.value: Ready eligibility requires the exact "
                "observed Ready status value"
            )
        if "supersedes" in spec:
            require_reference_kind(
                spec["supersedes"],
                "$.spec.supersedes",
                "SourceSnapshot",
            )

    if record["kind"] == "CoherentPlan":
        require_reference_kind(spec["task"], "$.spec.task", "Task")
        require_reference_kind(spec["source"], "$.spec.source", "SourceSnapshot")
        domains = [plan["domain"] for plan in spec["domainPlans"]]
        if len(domains) != len(set(domains)):
            errors.append(
                "$.spec.domainPlans: a domain must have exactly one responsibility plan"
            )

    if record["kind"] in {"PreflightVerdict", "QualityVerdict"}:
        require_reference_kind(spec["plan"], "$.spec.plan", "CoherentPlan")
    if record["kind"] == "QualityVerdict":
        if "patch" not in spec:
            errors.append("$.spec.patch: Quality requires an exact patch reference")
        if not spec.get("evidence"):
            errors.append("$.spec.evidence: Quality requires at least one exact evidence reference")

    if record["kind"] == "ExecutionAttempt":
        require_reference_kind(spec["plan"], "$.spec.plan", "CoherentPlan")
        require_reference_kind(spec["preflight"], "$.spec.preflight", "PreflightVerdict")
        for index, pin in enumerate(spec["profilePins"]):
            require_reference_kind(
                pin["profile"],
                f"$.spec.profilePins[{index}].profile",
                "ModelProfile",
            )

    if record["kind"] == "ModelProfile":
        expected = canonical_model_profile_digest(record)
        if spec["canonicalDigest"] != {"algorithm": "sha256", "value": expected}:
            errors.append(
                "$.spec.canonicalDigest: value must be the lowercase SHA-256 "
                "of canonical UTF-8 ModelProfile JSON excluding spec.canonicalDigest"
            )

    if record["kind"] == "ModelGatewayRequest":
        require_reference_kind(spec["profile"], "$.spec.profile", "ModelProfile")

    if record["kind"] == "Publication":
        quality = spec["quality"]
        require_reference_kind(spec["plan"], "$.spec.plan", "CoherentPlan")
        require_reference_kind(
            quality["reference"],
            "$.spec.quality.reference",
            "QualityVerdict",
        )
        if spec["plan"] != quality["plan"]:
            errors.append("$.spec.quality.plan: publication and Quality plan references must match exactly")
        if spec["patch"] != quality["patch"]:
            errors.append("$.spec.quality.patch: publication and Quality patch references must match exactly")

    if record["kind"] == "ModelGatewayResult":
        require_reference_kind(spec["request"], "$.spec.request", "ModelGatewayRequest")
        require_reference_kind(spec["profile"], "$.spec.profile", "ModelProfile")

    if record["kind"] == "ProfileChange":
        require_reference_kind(spec["profile"], "$.spec.profile", "ModelProfile")

    if record["kind"] == "CommandOperation":
        require_reference_kind(
            spec["authoritativeOperation"],
            "$.spec.authoritativeOperation",
            "CommandOperation",
        )
        command_kind = spec["command"]["kind"]
        require_reference_kind(
            spec["authoritativeResult"],
            "$.spec.authoritativeResult",
            command_kind,
        )
        expected = canonical_command_fingerprint(spec["command"])
        if spec["commandFingerprint"] != {
            "algorithm": "sha256",
            "value": expected,
        }:
            errors.append(
                "$.spec.commandFingerprint: value must be the lowercase SHA-256 "
                "of canonical UTF-8 command JSON"
            )
        command_errors = check_semantics(
            {
                "kind": command_kind,
                "spec": spec["command"]["spec"],
            }
        )
        errors.extend(
            f"$.spec.command{error.removeprefix('$.spec')}"
            for error in command_errors
        )

    if record["kind"] == "Feedback":
        require_reference_kind(spec["publication"], "$.spec.publication", "Publication")
        require_reference_kind(spec["reviewedPatch"], "$.spec.reviewedPatch", "Patch")

    return errors


def canonical_command_fingerprint(command: Any) -> str:
    canonical = json.dumps(
        command,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def canonical_model_profile_digest(profile: Any) -> str:
    canonical_profile = copy.deepcopy(profile)
    spec = canonical_profile["spec"]
    del spec["canonicalDigest"]
    canonical = json.dumps(
        canonical_profile,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def record_identity(record: dict[str, Any]) -> tuple[str, str, str]:
    return tuple(
        value if isinstance(value, str) else repr(value)
        for value in (
            record.get("tenantId", ""),
            record.get("kind", ""),
            record.get("recordId", ""),
        )
    )


def references(value: Any, path: str = "$"):
    if isinstance(value, dict):
        if path != "$" and {"kind", "recordId", "revision"} <= value.keys():
            yield path, value
            return
        for key, child in value.items():
            yield from references(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from references(child, f"{path}[{index}]")


def immutable_reference_identity(value: Any) -> tuple[str, str] | None:
    if not isinstance(value, dict):
        return None
    if (
        set(value) != {"kind", "recordId", "revision"}
        or not isinstance(value.get("kind"), str)
        or not value["kind"]
        or not isinstance(value.get("recordId"), str)
        or not value["recordId"]
    ):
        return None
    revision = value.get("revision")
    if (
        not isinstance(revision, dict)
        or set(revision) != {"value", "immutable"}
        or not isinstance(revision.get("value"), str)
        or not revision["value"]
        or revision.get("immutable") is not True
    ):
        return None
    return value["kind"], value["recordId"]


def reference_set_findings(
    values: Any,
    path: str,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[tuple[str, str]]]:
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    duplicates: set[tuple[str, str]] = set()
    findings: list[tuple[str, str]] = []
    if not isinstance(values, list) or not values:
        findings.append(("ERROR", f"{path}: MALFORMED_REFERENCE_SET; expected a non-empty array"))
        return indexed, findings
    for index, value in enumerate(values):
        identity = immutable_reference_identity(value)
        if identity is None:
            findings.append(
                ("ERROR", f"{path}[{index}]: MALFORMED_REFERENCE; expected an exact immutable reference")
            )
            continue
        if identity in indexed:
            duplicates.add(identity)
            findings.append(
                (
                    "DENY",
                    f"{path}: DUPLICATE identity {identity[0]}/{identity[1]}; "
                    "equal identity with a different or repeated revision is denied",
                )
            )
            continue
        indexed[identity] = value
    return indexed, findings


def publication_quality_findings(
    record: dict[str, Any],
    catalog: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    if record.get("kind") != "Publication":
        return []
    spec = record.get("spec")
    if not isinstance(spec, dict):
        return [("ERROR", "$.spec: MALFORMED Publication spec")]
    quality = spec.get("quality")
    if not isinstance(quality, dict):
        return [("ERROR", "$.spec.quality: MALFORMED Quality binding")]
    reference = quality.get("reference")
    if immutable_reference_identity(reference) is None:
        return [
            (
                "ERROR",
                "$.spec.quality.reference: MALFORMED_REFERENCE; "
                "expected an exact immutable QualityVerdict reference",
            )
        ]
    assert isinstance(reference, dict)
    if reference["kind"] != "QualityVerdict":
        return [
            (
                "ERROR",
                "$.spec.quality.reference.kind: expected QualityVerdict, "
                f"found {reference['kind']}",
            )
        ]

    tenant_id = record.get("tenantId")
    record_id = reference["recordId"]
    same_tenant = [
        candidate
        for candidate in catalog
        if candidate.get("tenantId") == tenant_id
        and candidate.get("kind") == "QualityVerdict"
        and candidate.get("recordId") == record_id
    ]
    if len(same_tenant) > 1:
        return [
            (
                "ERROR",
                f"$.spec.quality.reference: DUPLICATE mapping for "
                f"QualityVerdict/{record_id}; resolution is deterministic failure",
            )
        ]
    if not same_tenant:
        other_tenant = any(
            candidate.get("kind") == "QualityVerdict"
            and candidate.get("recordId") == record_id
            for candidate in catalog
        )
        if other_tenant:
            return [
                (
                    "DENY",
                    f"$.spec.quality.reference: CROSS_TENANT mapping for "
                    f"QualityVerdict/{record_id}; access denied",
                )
            ]
        return [
            (
                "UNKNOWN",
                f"$.spec.quality.reference: UNKNOWN QualityVerdict/{record_id}; "
                "absent mapping, decision=DENY",
            )
        ]

    verdict = same_tenant[0]
    if verdict.get("revision") != reference["revision"]:
        return [
            (
                "FAIL/STALE_REVISION",
                "$.spec.quality.reference: known QualityVerdict/"
                f"{record_id} revision differs; expected {verdict.get('revision')}",
            )
        ]
    verdict_errors = validate_record(verdict)
    if verdict_errors:
        return [
            (
                "ERROR",
                "$.spec.quality.reference: MALFORMED resolved QualityVerdict; "
                + "; ".join(verdict_errors),
            )
        ]
    verdict_spec = verdict.get("spec")
    if not isinstance(verdict_spec, dict):
        return [("ERROR", "$.spec.quality.reference: MALFORMED resolved QualityVerdict spec")]

    findings: list[tuple[str, str]] = []
    required_quality_fields = (
        "outcome",
        "plan",
        "patch",
        "evaluator",
        "policyRevision",
        "inputs",
        "evidence",
    )
    for field in required_quality_fields:
        if field not in verdict_spec:
            findings.append(
                (
                    "ERROR",
                    f"$.spec.quality.{field}: MISSING canonical QualityVerdict field",
                )
            )
        if field not in quality:
            findings.append(("ERROR", f"$.spec.quality.{field}: MISSING Quality binding field"))

    if "outcome" in quality and "outcome" in verdict_spec:
        if verdict_spec["outcome"] != "PASS":
            findings.append(
                (
                    "ERROR",
                    "$.spec.quality.outcome: OUTCOME_MISMATCH; resolved QualityVerdict is not PASS",
                )
            )
        elif quality["outcome"] != verdict_spec["outcome"]:
            findings.append(
                (
                    "ERROR",
                    "$.spec.quality.outcome: OUTCOME_MISMATCH; copied outcome differs "
                    f"from canonical {verdict_spec['outcome']}",
                )
            )

    for field in ("plan", "patch", "evaluator", "policyRevision"):
        if field in quality and field in verdict_spec and quality[field] != verdict_spec[field]:
            findings.append(
                (
                    "ERROR",
                    f"$.spec.quality.{field}: MISMATCHED_INPUT; copied value differs "
                    "from the resolved QualityVerdict",
                )
            )
    for field in ("plan", "patch"):
        if field in spec and field in verdict_spec and spec[field] != verdict_spec[field]:
            findings.append(
                (
                    "ERROR",
                    f"$.spec.{field}: MISMATCHED_INPUT; publication reference differs "
                    "from the resolved QualityVerdict",
                )
            )

    for field in ("inputs", "evidence"):
        canonical, canonical_findings = reference_set_findings(
            verdict_spec.get(field), f"$.spec.quality.{field}[canonical]"
        )
        copied, copied_findings = reference_set_findings(
            quality.get(field), f"$.spec.quality.{field}"
        )
        findings.extend(canonical_findings)
        findings.extend(copied_findings)
        if canonical_findings or copied_findings:
            continue
        canonical_identities = set(canonical)
        copied_identities = set(copied)
        for identity in sorted(canonical_identities - copied_identities):
            findings.append(
                (
                    "ERROR",
                    f"$.spec.quality.{field}: MISSING_REFERENCE {identity[0]}/{identity[1]}",
                )
            )
        for identity in sorted(copied_identities - canonical_identities):
            findings.append(
                (
                    "ERROR",
                    f"$.spec.quality.{field}: UNEXPECTED_REFERENCE {identity[0]}/{identity[1]}",
                )
            )
        for identity in sorted(canonical_identities & copied_identities):
            if copied[identity] != canonical[identity]:
                findings.append(
                    (
                        "ERROR",
                        f"$.spec.quality.{field}: REFERENCE_REVISION_MISMATCH for "
                        f"{identity[0]}/{identity[1]}; expected {canonical[identity]['revision']}",
                    )
                )
    return findings


def command_operation_findings(
    record: dict[str, Any],
    catalog: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    if record.get("kind") != "CommandOperation":
        return []
    spec = record.get("spec")
    if not isinstance(spec, dict):
        return [("ERROR", "$.spec: MALFORMED CommandOperation spec")]

    required = {
        "operationId",
        "command",
        "commandFingerprint",
        "authoritativeOperation",
        "authoritativeResult",
        "replay",
        "reconciliation",
    }
    if not required <= spec.keys():
        return [("ERROR", "$.spec: MALFORMED CommandOperation spec")]

    command = spec["command"]
    fingerprint = spec["commandFingerprint"]
    if not isinstance(command, dict) or not isinstance(fingerprint, dict):
        return [("ERROR", "$.spec: MALFORMED CommandOperation command or fingerprint")]

    findings: list[tuple[str, str]] = []
    tenant_id = record.get("tenantId")
    operation_id = spec["operationId"]
    same_key = [
        candidate
        for candidate in catalog
        if candidate.get("kind") == "CommandOperation"
        and candidate.get("tenantId") == tenant_id
        and isinstance(candidate.get("spec"), dict)
        and candidate["spec"].get("operationId") == operation_id
    ]
    fingerprint_reusers = [
        candidate
        for candidate in catalog
        if candidate.get("kind") == "CommandOperation"
        and candidate.get("tenantId") == tenant_id
        and isinstance(candidate.get("spec"), dict)
        and candidate["spec"].get("commandFingerprint") == fingerprint
        and candidate["spec"].get("operationId") != operation_id
    ]
    if fingerprint_reusers:
        reused_ids = sorted(
            {
                str(candidate["spec"].get("operationId", ""))
                for candidate in fingerprint_reusers
            }
        )
        findings.append(
            (
                "DENY",
                "$.spec.commandFingerprint: FINGERPRINT_REUSE for different "
                f"operationId values in tenant {tenant_id}: {reused_ids}",
            )
        )

    key_conflict = [
        candidate
        for candidate in same_key
        if candidate["spec"].get("commandFingerprint") != fingerprint
        or candidate["spec"].get("command") != command
    ]
    if key_conflict:
        findings.append(
            (
                "DENY",
                "$.spec.operationId: KEY_CONFLICT; same tenant operation key "
                "is bound to a different fingerprint or command",
            )
        )

    operation_ref = spec["authoritativeOperation"]
    operation_identity = immutable_reference_identity(operation_ref)
    if operation_identity is None or operation_ref.get("kind") != "CommandOperation":
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeOperation: MALFORMED_REFERENCE; "
                "expected an exact immutable CommandOperation reference",
            )
        ]
    operation_record_id = operation_ref["recordId"]
    operation_matches = [
        candidate
        for candidate in catalog
        if candidate.get("kind") == "CommandOperation"
        and candidate.get("tenantId") == tenant_id
        and candidate.get("recordId") == operation_record_id
    ]
    if len(operation_matches) > 1:
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeOperation: DUPLICATE authoritative operation "
                f"mapping for CommandOperation/{operation_record_id}",
            )
        ]
    if not operation_matches:
        if any(
            candidate.get("kind") == "CommandOperation"
            and candidate.get("recordId") == operation_record_id
            for candidate in catalog
        ):
            return findings + [
                (
                    "DENY",
                    "$.spec.authoritativeOperation: CROSS_TENANT authoritative "
                    f"operation CommandOperation/{operation_record_id}",
                )
            ]
        return findings + [
            (
                "UNKNOWN",
                "$.spec.authoritativeOperation: MISSING_RESULT; authoritative "
                f"CommandOperation/{operation_record_id} is absent",
            )
        ]
    authority = operation_matches[0]
    if authority.get("revision") != operation_ref["revision"]:
        return findings + [
            (
                "FAIL/STALE_REVISION",
                "$.spec.authoritativeOperation: authoritative CommandOperation/"
                f"{operation_record_id} revision differs; expected {authority.get('revision')}",
            )
        ]
    authority_errors = validate_record(authority)
    if authority_errors:
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeOperation: MALFORMED authoritative operation; "
                + "; ".join(authority_errors),
            )
        ]
    authority_spec = authority.get("spec")
    if not isinstance(authority_spec, dict):
        return findings + [
            ("ERROR", "$.spec.authoritativeOperation: MALFORMED authoritative operation spec")
        ]

    if (
        authority_spec.get("operationId") != operation_id
        or authority_spec.get("commandFingerprint") != fingerprint
        or authority_spec.get("command") != command
    ):
        findings.append(
            (
                "ERROR",
                "$.spec.command: CONFLICTING_COMMAND; replay authority resolves "
                "to a different operation key, fingerprint, or command",
            )
        )

    authorities = [
        candidate.get("spec", {}).get("authoritativeOperation")
        for candidate in same_key
        if isinstance(candidate.get("spec"), dict)
    ]
    if any(candidate_ref != operation_ref for candidate_ref in authorities):
        findings.append(
            (
                "DENY",
                "$.spec.authoritativeOperation: AUTHORITY_CONFLICT; repeated "
                "operation key does not reuse one exact authoritative operation",
            )
        )

    replay = spec.get("replay")
    if isinstance(replay, dict):
        if (
            replay.get("state") == "ORIGINAL"
            and operation_ref.get("recordId") != record.get("recordId")
        ):
            findings.append(
                (
                    "DENY",
                    "$.spec.replay: ORIGINAL command must name itself as the "
                    "authoritative operation",
                )
            )
        if (
            replay.get("state") == "REPLAY"
            and operation_ref.get("recordId") == record.get("recordId")
        ):
            findings.append(
                (
                    "DENY",
                    "$.spec.replay: REPLAY command must resolve authority to a "
                    "different original operation",
                )
            )

    authority_result = authority_spec.get("authoritativeResult")
    declared_result = spec["authoritativeResult"]
    if declared_result != authority_result:
        findings.append(
            (
                "ERROR",
                "$.spec.authoritativeResult: CONFLICTING_RESULT; repeat does not "
                "reuse the authority's exact immutable result reference",
            )
        )
        result_ref = authority_result
    else:
        result_ref = declared_result
    result_identity = immutable_reference_identity(result_ref)
    if result_identity is None:
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeResult: MALFORMED_REFERENCE; expected an "
                "exact immutable result reference",
            )
        ]
    assert isinstance(result_ref, dict)
    if result_ref.get("kind") != command.get("kind"):
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeResult.kind: CONFLICTING_RESULT; result "
                "kind does not match command kind",
            )
        ]
    result_matches = [
        candidate
        for candidate in catalog
        if candidate.get("tenantId") == tenant_id
        and candidate.get("kind") == result_ref["kind"]
        and candidate.get("recordId") == result_ref["recordId"]
    ]
    if len(result_matches) > 1:
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeResult: DUPLICATE result mapping for "
                f"{result_ref['kind']}/{result_ref['recordId']}",
            )
        ]
    if not result_matches:
        if any(
            candidate.get("kind") == result_ref["kind"]
            and candidate.get("recordId") == result_ref["recordId"]
            for candidate in catalog
        ):
            return findings + [
                (
                    "DENY",
                    "$.spec.authoritativeResult: CROSS_TENANT result "
                    f"{result_ref['kind']}/{result_ref['recordId']}",
                )
            ]
        return findings + [
            (
                "UNKNOWN",
                "$.spec.authoritativeResult: MISSING_RESULT; authoritative "
                f"{result_ref['kind']}/{result_ref['recordId']} is absent",
            )
        ]

    result = result_matches[0]
    if result.get("revision") != result_ref["revision"]:
        return findings + [
            (
                "FAIL/STALE_REVISION",
                "$.spec.authoritativeResult: authoritative result "
                f"{result_ref['kind']}/{result_ref['recordId']} revision differs; "
                f"expected {result.get('revision')}",
            )
        ]
    result_errors = validate_record(result)
    if result_errors:
        return findings + [
            (
                "ERROR",
                "$.spec.authoritativeResult: MALFORMED authoritative result; "
                + "; ".join(result_errors),
            )
        ]
    if result.get("spec") != command.get("spec"):
        findings.append(
            (
                "ERROR",
                "$.spec.authoritativeResult: CONFLICTING_RESULT; authoritative "
                "record spec differs from the repeated command",
            )
        )
    result_spec = result.get("spec")
    if (
        result.get("kind") == "Publication"
        and isinstance(result_spec, dict)
        and result_spec.get("state") == "UNKNOWN"
    ):
        findings.append(
            (
                "UNKNOWN",
                "$.spec.authoritativeResult: external Publication result remains UNKNOWN",
            )
        )
    return findings


def exact_reference_record(
    tenant_id: str,
    reference: Any,
    catalog: list[dict[str, Any]],
) -> dict[str, Any] | None:
    identity = immutable_reference_identity(reference)
    if identity is None or not isinstance(reference, dict):
        return None
    kind, record_id = identity
    matches = [
        candidate
        for candidate in catalog
        if candidate.get("tenantId") == tenant_id
        and candidate.get("kind") == kind
        and candidate.get("recordId") == record_id
        and candidate.get("revision") == reference["revision"]
    ]
    return matches[0] if len(matches) == 1 else None


def source_provider_identity(record: dict[str, Any]) -> tuple[str, str, str] | None:
    spec = record.get("spec")
    if not isinstance(spec, dict):
        return None
    project = spec.get("project")
    project_item = spec.get("projectItem")
    issue = spec.get("issue")
    if not all(isinstance(value, dict) for value in (project, project_item, issue)):
        return None
    values = (
        project.get("nodeId"),
        project_item.get("nodeId"),
        issue.get("nodeId"),
    )
    if not all(isinstance(value, str) and value for value in values):
        return None
    return values


def phase2_context_findings(
    record: dict[str, Any],
    catalog: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    tenant_id = record.get("tenantId")
    if not isinstance(tenant_id, str):
        return findings
    kind = record.get("kind")
    spec = record.get("spec")
    if not isinstance(spec, dict):
        return findings

    if kind == "SourceSnapshot":
        change_class = spec.get("changeClass")
        supersedes = spec.get("supersedes")
        previous = exact_reference_record(tenant_id, supersedes, catalog)
        if previous and change_class == "MATERIAL":
            if source_provider_identity(record) != source_provider_identity(previous):
                findings.append(
                    (
                        "DENY",
                        "$.spec.supersedes: material change must preserve the same "
                        "Project, Project item, and issue identity",
                    )
                )
            else:
                findings.append(
                    (
                        "OPEN",
                        "$.spec.changeClass: MATERIAL source change requires a new "
                        "plan revision and matching Preflight cycle",
                    )
                )
        elif previous and change_class == "NON_MATERIAL":
            findings.append(
                (
                    "PASS",
                    "$.spec.changeClass: non-material source observation preserves "
                    "the pinned plan",
                )
            )

    if kind == "CoherentPlan":
        source = exact_reference_record(tenant_id, spec.get("source"), catalog)
        task = exact_reference_record(tenant_id, spec.get("task"), catalog)
        if isinstance(source, dict) and isinstance(task, dict):
            task_spec = task.get("spec")
            if isinstance(task_spec, dict) and task_spec.get("source") != spec.get("source"):
                findings.append(
                    (
                        "ERROR",
                        "$.spec.source: plan and task must pin the same immutable "
                        "source snapshot",
                    )
                )
            identity = source_provider_identity(source)
            source_spec = source.get("spec", {})
            if identity and isinstance(source_spec, dict):
                later_material = [
                    candidate
                    for candidate in catalog
                    if candidate is not source
                    and candidate.get("tenantId") == tenant_id
                    and candidate.get("kind") == "SourceSnapshot"
                    and source_provider_identity(candidate) == identity
                    and isinstance(candidate.get("spec"), dict)
                    and candidate["spec"].get("changeClass") == "MATERIAL"
                    and candidate["spec"].get("observedAt", "")
                    > source_spec.get("observedAt", "")
                ]
                if later_material:
                    findings.append(
                        (
                            "FAIL/STALE_REVISION",
                            "$.spec.source: material source change supersedes the "
                            "plan input; re-plan and re-run Preflight",
                        )
                    )
        domains = [
            plan.get("domain")
            for plan in spec.get("domainPlans", [])
            if isinstance(plan, dict)
        ]
        if len(domains) != len(set(domains)):
            findings.append(
                (
                    "DENY",
                    "$.spec.domainPlans: OWNERSHIP_CONFLICT from multiple "
                    "responsibility plans for one domain",
                )
            )
        for index, plan in enumerate(spec.get("domainPlans", [])):
            if (
                isinstance(plan, dict)
                and isinstance(plan.get("delegatedTo"), str)
                and plan.get("delegatedTo") == plan.get("owner")
            ):
                findings.append(
                    (
                        "ERROR",
                        f"$.spec.domainPlans[{index}].delegatedTo: delegation "
                        "must name a distinct delegate",
                    )
                )
        if spec.get("state") == "BLOCKED":
            findings.append(
                (
                    "OPEN",
                    f"$.spec.blocker: {spec.get('blocker')} blocks coherent "
                    "planning and cannot reach Preflight",
                )
            )

    return findings


def context_findings(record: dict[str, Any], catalog: list[dict[str, Any]]) -> list[tuple[str, str]]:
    by_identity: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    by_kind_and_id: dict[tuple[str, str], list[dict[str, Any]]] = {}
    patch_bindings: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for candidate in catalog:
        by_identity.setdefault(record_identity(candidate), []).append(candidate)
        by_kind_and_id.setdefault(
            (record_identity(candidate)[1], record_identity(candidate)[2]), []
        ).append(candidate)
        spec = candidate.get("spec", {})
        if not isinstance(spec, dict):
            continue
        tenant_id = record_identity(candidate)[0]
        if candidate.get("kind") == "QualityVerdict":
            patch = spec.get("patch")
            if isinstance(patch, dict):
                patch_id = patch.get("recordId", "")
                patch_bindings.setdefault((tenant_id, patch_id if isinstance(patch_id, str) else repr(patch_id)), []).append(patch)
        if candidate.get("kind") == "Publication":
            patch = spec.get("patch")
            quality = spec.get("quality", {})
            if not isinstance(quality, dict):
                quality = {}
            quality_patch = quality.get("patch")
            if (
                isinstance(patch, dict)
                and isinstance(quality_patch, dict)
                and patch == quality_patch
                and spec.get("plan") == quality.get("plan")
            ):
                for binding in (patch, quality_patch):
                    patch_id = binding.get("recordId", "")
                    patch_bindings.setdefault(
                        (tenant_id, patch_id if isinstance(patch_id, str) else repr(patch_id)), []
                    ).append(binding)

    findings: list[tuple[str, str]] = []
    for path, reference in references(record):
        kind = reference["kind"]
        record_id = reference["recordId"]
        if not isinstance(kind, str) or not isinstance(record_id, str):
            findings.append(("ERROR", f"{path}: malformed reference kind or recordId"))
            continue
        if kind == "ModelProfile":
            identity = (record_identity(record)[0], kind, record_id)
            matches = by_identity.get(identity, [])
            if len(matches) > 1:
                findings.append(
                    (
                        "ERROR",
                        f"{path}: DUPLICATE mapping for ModelProfile/{record_id}; "
                        "resolution is deterministic failure",
                    )
                )
                continue
            if not matches:
                if by_kind_and_id.get((kind, record_id)):
                    findings.append(
                        (
                            "DENY",
                            f"{path}: CROSS_TENANT mapping for ModelProfile/{record_id}; access denied",
                        )
                    )
                else:
                    findings.append(
                        (
                            "UNKNOWN",
                            f"{path}: UNKNOWN ModelProfile/{record_id}; absent mapping, decision=DENY",
                        )
                    )
                continue
            profile = matches[0]
            if profile.get("revision") != reference.get("revision"):
                findings.append(
                    (
                        "FAIL/STALE_REVISION",
                        f"{path}: known ModelProfile/{record_id} revision differs; "
                        f"expected {profile.get('revision')}",
                    )
                )
                continue
            profile_errors = validate_record(profile)
            if profile_errors:
                findings.append(
                    (
                        "ERROR",
                        f"{path}: MALFORMED resolved ModelProfile/{record_id}; "
                        + "; ".join(profile_errors),
                    )
                )
                continue
            profile_spec = profile.get("spec")
            assert isinstance(profile_spec, dict)
            canonical_digest = profile_spec["canonicalDigest"]
            recomputed = {
                "algorithm": "sha256",
                "value": canonical_model_profile_digest(profile),
            }
            if canonical_digest != recomputed or reference.get("canonicalDigest") != recomputed:
                findings.append(
                    (
                        "ERROR",
                        f"{path}: PROFILE_DIGEST_DRIFT for ModelProfile/{record_id}; "
                        f"expected {recomputed}",
                    )
                )
            else:
                findings.append(
                    (
                        "PASS",
                        f"{path}: exact immutable non-routable ModelProfile/{record_id} digest pin",
                    )
                )
            continue

        if kind == "Patch":
            # Patch is an exact reference in the current schema, not a record
            # kind. Resolve it only through explicit Quality/publication bindings.
            tenant_id = record_identity(record)[0]
            bindings = patch_bindings.get((tenant_id, record_id), [])
            if bindings and all(binding == reference for binding in bindings):
                findings.append(("PASS", f"{path}: exact immutable Patch/{record_id} binding"))
            elif bindings:
                findings.append(("FAIL", f"{path}: STALE_REVISION for bound Patch/{record_id}"))
            elif any(key[1] == record_id for key in patch_bindings):
                findings.append(("DENY", f"{path}: CROSS_TENANT mapping for Patch/{record_id}; access denied"))
            else:
                findings.append(("UNKNOWN", f"{path}: UNKNOWN Patch/{record_id}; absent mapping, decision=DENY"))
            continue

        identity = (record_identity(record)[0], kind, record_id)
        matches = by_identity.get(identity, [])
        if len(matches) > 1:
            findings.append(
                ("ERROR", f"{path}: DUPLICATE mapping for {kind}/{record_id}; resolution is deterministic failure")
            )
            continue
        if matches:
            known_revision = matches[0].get("revision")
            if known_revision == reference["revision"]:
                findings.append(("PASS", f"{path}: exact immutable {kind}/{record_id} input"))
            else:
                findings.append(
                    (
                        "FAIL/STALE_REVISION",
                        f"{path}: known {kind}/{record_id} revision differs; expected {known_revision}",
                    )
                )
            continue

        other_tenant = by_kind_and_id.get((kind, record_id), [])
        if other_tenant:
            findings.append(
                ("DENY", f"{path}: CROSS_TENANT mapping for {kind}/{record_id}; access denied")
            )
        else:
            findings.append(
                ("UNKNOWN", f"{path}: UNKNOWN {kind}/{record_id}; absent mapping, decision=DENY")
            )

    spec = record.get("spec", {})
    if not isinstance(spec, dict):
        spec = {}
    if record.get("kind") == "RoleChange" and spec.get("actorRole") != "PlatformAdministrator":
        findings.append(("DENY", "$.spec.actorRole: unauthorized RoleChange actor"))
    if record.get("kind") == "ProfileChange":
        if spec.get("actorRole") != "ModelProfileOperator":
            findings.append(("DENY", "$.spec.actorRole: unauthorized ProfileChange actor"))
        if spec.get("backendSecretsAccessible") is not False:
            findings.append(("DENY", "$.spec.backendSecretsAccessible: profile operators cannot access backend secrets"))
    if record.get("kind") == "QualityVerdict":
        if not spec.get("inputs"):
            findings.append(("NOT_RUN", "$.spec.inputs: required checks are missing"))
        if not spec.get("patch") or not spec.get("evidence"):
            findings.append(("NOT_RUN", "$.spec: Quality patch/evidence checks are incomplete"))
    if record.get("kind") == "Publication":
        quality = spec.get("quality", {})
        if not isinstance(quality, dict):
            quality = {}
        if spec.get("plan") != quality.get("plan") or spec.get("patch") != quality.get("patch"):
            findings.append(("ERROR", "$.spec.quality: MISMATCHED_INPUT; publication bindings differ"))
        findings.extend(publication_quality_findings(record, catalog))
    if record.get("kind") == "CommandOperation":
        command = spec.get("command")
        if (
            isinstance(command, dict)
            and command.get("kind") == "Publication"
            and isinstance(command.get("spec"), dict)
        ):
            findings.extend(
                publication_quality_findings(
                    {
                        **record,
                        "kind": "Publication",
                        "spec": command["spec"],
                    },
                    catalog,
                )
            )
        findings.extend(command_operation_findings(record, catalog))
    if record.get("kind") == "ModelGatewayRequest":
        run = spec.get("run")
        agent_type = spec.get("agentType")
        profile = spec.get("profile")
        if isinstance(run, str) and isinstance(agent_type, str) and isinstance(profile, dict):
            same_run_agent = [
                candidate
                for candidate in catalog
                if candidate.get("kind") == "ModelGatewayRequest"
                and candidate.get("tenantId") == record.get("tenantId")
                and isinstance(candidate.get("spec"), dict)
                and candidate["spec"].get("run") == run
                and candidate["spec"].get("agentType") == agent_type
            ]
            if any(
                candidate["spec"].get("profile") != profile
                for candidate in same_run_agent
            ):
                findings.append(
                    (
                        "ERROR",
                        "$.spec.profile: profile pin changed for this workflow run and agent type; retries and resumes must retain the exact immutable reference",
                    )
                )
    if record.get("kind") == "ModelGatewayResult":
        request_reference = spec.get("request")
        result_profile = spec.get("profile")
        if isinstance(request_reference, dict) and isinstance(result_profile, dict):
            matching_requests = [
                candidate
                for candidate in catalog
                if candidate.get("tenantId") == record.get("tenantId")
                and candidate.get("kind") == "ModelGatewayRequest"
                and candidate.get("recordId") == request_reference.get("recordId")
            ]
            if (
                len(matching_requests) == 1
                and matching_requests[0].get("revision") == request_reference.get("revision")
            ):
                request_spec = matching_requests[0].get("spec", {})
                if (
                    isinstance(request_spec, dict)
                    and request_spec.get("profile") != result_profile
                ):
                    findings.append(
                        (
                            "ERROR",
                            "$.spec.profile: ModelGatewayResult profile must exactly match the referenced request's immutable profile",
                        )
                    )
    findings.extend(phase2_context_findings(record, catalog))
    return findings


def load_catalog(path: Path) -> list[tuple[Path, dict[str, Any]]]:
    if not path.is_dir():
        raise ValueError(f"catalog path is not a directory: {path}")
    files = sorted(path.rglob("*.json"))
    if not files:
        raise ValueError(f"catalog contains no JSON records: {path}")
    loaded: list[tuple[Path, dict[str, Any]]] = []
    for file_path in files:
        record = load_json(file_path)
        if not isinstance(record, dict):
            raise ValueError(f"catalog record must be a JSON object: {file_path}")
        loaded.append((file_path, record))
    return loaded


def catalog_findings(records: list[dict[str, Any]]) -> list[str]:
    counts: dict[tuple[str, str, str], int] = {}
    errors: list[str] = []
    for record in records:
        identity = record_identity(record)
        counts[identity] = counts.get(identity, 0) + 1
    for (tenant_id, kind, record_id), count in sorted(counts.items()):
        if count > 1:
            errors.append(
                f"DUPLICATE: {tenant_id}/{kind}/{record_id} occurs {count} times; resolution is deterministic failure"
            )
    return errors


def validate_record(record: Any) -> list[str]:
    schema = load_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"{'.'.join(str(part) for part in error.absolute_path) or '$'}: {error.message}"
        for error in sorted(validator.iter_errors(record), key=lambda item: str(list(item.absolute_path)))
    ]
    errors.extend(check_forbidden_keys(record))
    errors.extend(check_gateway_routing_overrides(record))
    if not errors and isinstance(record, dict):
        errors.extend(check_semantics(record))
    return errors


def validate_manifest() -> list[str]:
    schema_kinds: set[str] = set()
    schema = load_json(SCHEMA_PATH)
    for definition_name in ("sourceSnapshot", "task", "coherentPlan"):
        schema_kinds.update(
            value
            for candidate in schema["$defs"][definition_name]["allOf"][1]["properties"]["kind"].values()
            for value in ([candidate] if isinstance(candidate, str) else candidate)
        )
    for definition_name in (
        "executionAttempt",
        "evidenceReference",
        "modelGatewayRequest",
        "modelGatewayResult",
        "modelProfile",
        "agentDefinition",
        "roleChange",
        "profileChange",
        "publication",
        "commandOperation",
        "feedback",
    ):
        schema_kinds.add(schema["$defs"][definition_name]["allOf"][1]["properties"]["kind"]["const"])
    schema_kinds.update(("PreflightVerdict", "QualityVerdict"))

    manifest = load_json(MANIFEST_PATH)
    errors: list[str] = []
    if manifest["apiVersion"] != "codefactory.utopiklab.com/v1":
        errors.append("contract-manifest.json: unexpected API version")
    if manifest["contractVersion"] != "1.0.0":
        errors.append("contract-manifest.json: unexpected contract version")

    manifest_kinds = [entry["kind"] for entry in manifest["records"]]
    if len(manifest_kinds) != len(set(manifest_kinds)):
        errors.append("contract-manifest.json: duplicate record kinds")
    if set(manifest_kinds) != schema_kinds:
        errors.append(
            "contract-manifest.json: record kinds must exactly match the logical schema "
            f"(schema-only={sorted(schema_kinds - set(manifest_kinds))}, "
            f"manifest-only={sorted(set(manifest_kinds) - schema_kinds)})"
        )
    for entry in manifest["records"]:
        if not entry["acceptedBasis"]:
            errors.append(f"{entry['kind']}: acceptedBasis cannot be empty")
        if not entry["openFields"]:
            errors.append(f"{entry['kind']}: openFields must explicitly record unresolved detail")
    return errors


def repository_relative_path(path: Path) -> str:
    return path.resolve().relative_to(REPOSITORY_ROOT).as_posix()


def markdown_without_fenced_code(text: str) -> str:
    visible_lines: list[str] = []
    fence_character: str | None = None
    fence_length = 0
    for line in text.splitlines():
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence_character is None and match:
            fence_character = match.group(1)[0]
            fence_length = len(match.group(1))
            continue
        if fence_character is not None:
            if re.match(
                rf"^\s*{re.escape(fence_character)}{{{fence_length},}}\s*$",
                line,
            ):
                fence_character = None
                fence_length = 0
            continue
        visible_lines.append(line)
    return "\n".join(visible_lines)


def markdown_heading_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for line in markdown_without_fenced_code(text).splitlines():
        match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not match:
            continue
        heading = re.sub(r"`([^`]*)`", r"\1", match.group(1))
        heading = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
        slug = heading.casefold()
        slug = re.sub(r"[^\w\- ]", "", slug, flags=re.UNICODE)
        slug = re.sub(r"\s+", "-", slug.strip())
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def validate_local_documentation() -> tuple[list[tuple[str, str]], int]:
    errors: list[tuple[str, str]] = []
    checked_links = 0
    link_pattern = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+[^)]*)?\)")

    for document in DOCUMENTATION_PATHS:
        document_name = repository_relative_path(document)
        try:
            document_text = document.read_text(encoding="utf-8")
        except OSError:
            errors.append((document_name, "cannot read documentation file"))
            continue

        visible_text = markdown_without_fenced_code(document_text)
        for match in link_pattern.finditer(visible_text):
            destination = match.group(1)
            if destination.startswith("<") and destination.endswith(">"):
                destination = destination[1:-1]
            parsed = urlsplit(destination)
            if parsed.scheme or parsed.netloc:
                continue

            checked_links += 1
            local_path = unquote(parsed.path)
            target = (document.parent / local_path).resolve() if local_path else document.resolve()
            try:
                target.relative_to(REPOSITORY_ROOT.resolve())
            except ValueError:
                errors.append((document_name, f"local link escapes repository: {destination}"))
                continue
            if not target.is_file():
                errors.append((document_name, f"local link target does not exist: {destination}"))
                continue

            fragment = unquote(parsed.fragment)
            if fragment and target.suffix.casefold() == ".md":
                try:
                    target_text = target.read_text(encoding="utf-8")
                except OSError:
                    errors.append((document_name, f"cannot read Markdown link target: {destination}"))
                    continue
                if fragment not in markdown_heading_anchors(target_text):
                    errors.append((document_name, f"local Markdown fragment does not exist: {destination}"))
    return errors, checked_links


def load_evidence_fixtures() -> tuple[
    list[tuple[Path, dict[str, Any]]],
    list[dict[str, str]],
    list[tuple[str, str]],
]:
    records: list[tuple[Path, dict[str, Any]]] = []
    provenance: list[dict[str, str]] = []
    errors: list[tuple[str, str]] = []
    for directory in FIXTURE_DIRECTORIES:
        try:
            files = sorted(directory.rglob("*.json"), key=lambda path: path.as_posix())
        except OSError:
            errors.append((repository_relative_path(directory), "cannot enumerate fixture directory"))
            continue
        if not files:
            errors.append((repository_relative_path(directory), "fixture directory contains no JSON records"))
            continue
        for file_path in files:
            relative_path = repository_relative_path(file_path)
            try:
                content = file_path.read_bytes()
                record = json.loads(content.decode("utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                errors.append((relative_path, "cannot read a UTF-8 JSON fixture"))
                continue
            provenance.append(
                {
                    "path": relative_path,
                    "sha256": hashlib.sha256(content).hexdigest(),
                }
            )
            if not isinstance(record, dict):
                errors.append((relative_path, "fixture record must be a JSON object"))
                continue
            records.append((file_path, record))
    provenance.sort(key=lambda item: item["path"])
    return records, provenance, errors


def check_version_pin_consistency(
    fixtures: list[tuple[Path, dict[str, Any]]],
) -> list[tuple[str, str]]:
    errors: list[tuple[str, str]] = []
    schema = load_json(SCHEMA_PATH)
    manifest = load_json(MANIFEST_PATH)
    schema_api_version = schema["$defs"]["apiVersion"]["const"]
    schema_contract_version = schema["$defs"]["contractVersion"]["const"]
    manifest_api_version = manifest["apiVersion"]
    manifest_contract_version = manifest["contractVersion"]
    if manifest_api_version != schema_api_version:
        errors.append(
            (
                repository_relative_path(MANIFEST_PATH),
                "manifest apiVersion does not exactly match the schema pin",
            )
        )
    if manifest_contract_version != schema_contract_version:
        errors.append(
            (
                repository_relative_path(MANIFEST_PATH),
                "manifest contractVersion does not exactly match the schema pin",
            )
        )
    for file_path, record in fixtures:
        relative_path = repository_relative_path(file_path)
        if record.get("apiVersion") != schema_api_version:
            errors.append((relative_path, "fixture apiVersion does not exactly match the schema pin"))
        if record.get("contractVersion") != schema_contract_version:
            errors.append((relative_path, "fixture contractVersion does not exactly match the schema pin"))
    return errors


def evidence_check(
    check_id: str,
    status: str,
    summary: str,
    **details: Any,
) -> dict[str, Any]:
    if status not in OVERALL_STATUSES:
        raise ValueError(f"invalid overall evidence status: {status}")
    return {"id": check_id, "status": status, "summary": summary, **details}


def observation_expectation_errors(
    observed: dict[str, list[dict[str, str]]],
    expectations: dict[str, Any],
    field: str,
) -> list[str]:
    errors: list[str] = []
    for path in sorted(set(observed) | set(expectations)):
        actual = observed.get(path, [])
        malformed = [
            finding
            for finding in actual
            if not isinstance(finding, dict)
            or set(finding) != {"status", "path", "message", "source"}
            or finding.get("status") not in RAW_FINDING_STATUSES
            or finding.get("path") != path
        ]
        if malformed:
            errors.append(f"{path}: malformed or unrecognized {field} observation")
            continue
        actual_statuses = sorted(finding["status"] for finding in actual)
        expected_entry = expectations.get(path)
        expected_statuses = (
            sorted(expected_entry[field])
            if isinstance(expected_entry, dict) and field in expected_entry
            else None
        )
        if expected_statuses is None:
            errors.append(f"{path}: unexpected {field} path")
        elif actual_statuses != expected_statuses:
            errors.append(
                f"{path}: expected {field}={expected_statuses}, observed={actual_statuses}"
            )
    return errors


def catalog_expectation_errors(
    observed: list[dict[str, str]],
    expected_statuses: list[str],
    label: str,
) -> list[str]:
    malformed = [
        finding
        for finding in observed
        if not isinstance(finding, dict)
        or set(finding) != {"status", "path", "message", "source"}
        or finding.get("status") not in RAW_FINDING_STATUSES
    ]
    if malformed:
        return [f"{label}: malformed or unrecognized catalog observation"]
    actual = sorted(finding["status"] for finding in observed)
    expected = sorted(expected_statuses)
    return [] if actual == expected else [
        f"{label}: expected catalog statuses={expected}, observed={actual}"
    ]


def generate_local_evidence() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    raw_findings: list[dict[str, str]] = []

    try:
        fixture_expectations = load_fixture_expectations()
        fixture_expectation_error = None
        actual_fixture_paths = sorted(
            repository_relative_path(path)
            for directory in FIXTURE_DIRECTORIES
            for path in directory.rglob("*.json")
        )
        expected_fixture_paths = sorted(fixture_expectations["fixtures"])
        expectation_path_errors = (
            []
            if actual_fixture_paths == expected_fixture_paths
            else [
                "fixture expectation paths do not exactly match current fixture inventory "
                f"(expected={expected_fixture_paths}, actual={actual_fixture_paths})"
            ]
        )
        checks.append(
            evidence_check(
                "fixture_expectations",
                "FAIL" if expectation_path_errors else "PASS",
                "Versioned fixture expectations loaded and checked against the exact current fixture inventory.",
                expectedFixtureCount=len(expected_fixture_paths),
                actualFixtureCount=len(actual_fixture_paths),
                findingCount=len(expectation_path_errors),
            )
        )
        for message in expectation_path_errors:
            raw_findings.append(
                {
                    "status": "ERROR",
                    "path": repository_relative_path(EXPECTATIONS_PATH),
                    "message": message,
                    "source": "expectations",
                }
            )
    except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
        fixture_expectations = None
        fixture_expectation_error = (
            f"fixture expectations could not be evaluated ({type(error).__name__}: {error})"
        )
        checks.append(
            evidence_check(
                "fixture_expectations",
                "ERROR",
                "Fixture expectations could not be loaded and validated.",
                errorType=type(error).__name__,
            )
        )

    try:
        schema = load_json(SCHEMA_PATH)
        Draft202012Validator.check_schema(schema)
        manifest_errors = validate_manifest()
        for error in manifest_errors:
            raw_findings.append(
                {
                    "status": "ERROR",
                    "path": repository_relative_path(MANIFEST_PATH),
                    "message": error,
                    "source": "schema-manifest",
                }
            )
        checks.append(
            evidence_check(
                "schema_manifest",
                "FAIL" if manifest_errors else "PASS",
                "Schema syntax and manifest consistency checked locally.",
                findingCount=len(manifest_errors),
            )
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        checks.append(
            evidence_check(
                "schema_manifest",
                "ERROR",
                "Schema or manifest could not be checked.",
                errorType=type(error).__name__,
            )
        )

    try:
        fixtures, provenance, fixture_load_errors = load_evidence_fixtures()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        fixtures, provenance = [], []
        fixture_load_errors = [(".", f"fixture evidence could not be collected ({type(error).__name__})")]
    for path, message in fixture_load_errors:
        raw_findings.append(
            {
                "status": "ERROR",
                "path": path,
                "message": message,
                "source": "fixture-load",
            }
        )

    direct_observations: dict[str, list[dict[str, str]]] = {
        repository_relative_path(file_path): []
        for file_path, _ in fixtures
    }
    for file_path, record in fixtures:
        relative_path = repository_relative_path(file_path)
        try:
            record_errors = validate_record(record)
        except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
            record_errors = [f"validator raised {type(error).__name__}"]
        for message in record_errors:
            finding = {
                "status": "ERROR",
                "path": relative_path,
                "message": message,
                "source": "direct",
            }
            direct_observations[relative_path].append(finding)
            raw_findings.append(finding)

    checks.append(
        evidence_check(
            "fixture_inventory",
            "ERROR" if fixture_load_errors else "PASS",
            "Real fixture JSON bytes inventoried and hashed locally.",
            fixtureCount=len(fixtures),
            provenanceCount=len(provenance),
            findingCount=len(fixture_load_errors),
        )
    )
    for group in ("canonical", "adversarial"):
        group_fixtures = [
            item for item in fixtures
            if item[0].is_relative_to(FIXTURE_DIRECTORIES[0 if group == "canonical" else 1])
        ]
        expected_subset = (
            {
                path: expected
                for path, expected in fixture_expectations["fixtures"].items()
                if path.startswith(repository_relative_path(FIXTURE_DIRECTORIES[0 if group == "canonical" else 1]) + "/")
            }
            if fixture_expectations
            else {}
        )
        observed_subset = {
            path: observations
            for path, observations in direct_observations.items()
            if path.startswith(repository_relative_path(FIXTURE_DIRECTORIES[0 if group == "canonical" else 1]) + "/")
        }
        group_errors = (
            [fixture_expectation_error]
            if fixture_expectation_error
            else observation_expectation_errors(
                observed_subset, expected_subset, "directStatuses"
            )
        )
        checks.append(
            evidence_check(
                f"{group}_fixture_records",
                "ERROR" if fixture_expectation_error else "FAIL" if group_errors else "PASS",
                f"Real {group} fixture observations evaluated against versioned expectations; raw findings remain separate.",
                fixtureCount=len(group_fixtures),
                observedFindingCount=sum(len(items) for items in observed_subset.values()),
                mismatchCount=len(group_errors),
            )
        )

    canonical = [
        item for item in fixtures
        if item[0].is_relative_to(FIXTURE_DIRECTORIES[0])
    ]
    adversarial = [
        item for item in fixtures
        if item[0].is_relative_to(FIXTURE_DIRECTORIES[1])
    ]

    def catalog_evidence(
        check_id: str,
        target: list[tuple[Path, dict[str, Any]]],
        context: list[tuple[Path, dict[str, Any]]],
        target_directory: Path,
        context_directory: Path | None = None,
    ) -> dict[str, Any]:
        contextual_observations: dict[str, list[dict[str, str]]] = {
            repository_relative_path(file_path): []
            for file_path, _ in target
        }
        catalog_observations: list[dict[str, str]] = []
        cli_errors: list[str] = []
        combined = [record for _, record in target + context]
        target_label = (
            repository_relative_path(target[0][0].parent)
            if target
            else "."
        )
        for error in catalog_findings(combined):
            cli_errors.append(error)
            finding = {
                "status": "ERROR",
                "path": target_label,
                "message": error,
                "source": "catalog",
            }
            catalog_observations.append(finding)
            raw_findings.append(finding)
        for file_path, record in target:
            relative_path = repository_relative_path(file_path)
            for error in validate_record(record):
                cli_errors.append(f"{relative_path}: {error}")
            for finding_status, message in context_findings(record, combined):
                finding = {
                    "status": finding_status,
                    "path": relative_path,
                    "message": message,
                    "source": "context",
                }
                contextual_observations[relative_path].append(finding)
                raw_findings.append(finding)
                if finding_status in FAIL_CLOSED_STATUSES:
                    cli_errors.append(f"{relative_path}: {finding_status}: {message}")
        target_load_errors = [
            path
            for path, _ in fixture_load_errors
            if (REPOSITORY_ROOT / path).is_relative_to(target_directory)
        ]
        context_load_errors = [
            path
            for path, _ in fixture_load_errors
            if context_directory
            and (REPOSITORY_ROOT / path).is_relative_to(context_directory)
        ]
        input_errors = target_load_errors + context_load_errors
        exit_code = 2 if input_errors else 1 if cli_errors else 0
        expectation_name = (
            "canonical" if target_directory == FIXTURE_DIRECTORIES[0] else "adversarialContext"
        )
        expected_subset = (
            {
                path: expected
                for path, expected in fixture_expectations["fixtures"].items()
                if (REPOSITORY_ROOT / path).is_relative_to(target_directory)
            }
            if fixture_expectations
            else {}
        )
        mismatches = (
            [fixture_expectation_error]
            if fixture_expectation_error
            else observation_expectation_errors(
                contextual_observations, expected_subset, "contextStatuses"
            )
            + observation_expectation_errors(
                {
                    path: direct_observations.get(path, [])
                    for path in expected_subset
                },
                expected_subset,
                "directStatuses",
            )
            + catalog_expectation_errors(
                catalog_observations,
                fixture_expectations["catalogs"][expectation_name],
                expectation_name,
            )
        )
        check_status = (
            "ERROR"
            if input_errors or fixture_expectation_error
            else "FAIL"
            if mismatches
            else "PASS"
        )
        return evidence_check(
            check_id,
            check_status,
            "Production catalog/context observations evaluated against versioned expectations; raw outcomes remain separate.",
            recordCount=len(target),
            reportedExitCode=exit_code,
            observedFindingCount=len(cli_errors),
            mismatchCount=len(mismatches),
            inputErrorCount=len(input_errors),
        )

    try:
        checks.append(
            catalog_evidence(
                "canonical_catalog",
                canonical,
                [],
                FIXTURE_DIRECTORIES[0],
            )
        )
        checks.append(
            catalog_evidence(
                "adversarial_context",
                adversarial,
                canonical,
                FIXTURE_DIRECTORIES[1],
                FIXTURE_DIRECTORIES[0],
            )
        )
    except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
        checks.append(
            evidence_check(
                "fixture_catalogs",
                "ERROR",
                "Catalog/context evidence could not be generated.",
                errorType=type(error).__name__,
            )
        )

    try:
        pin_errors = check_version_pin_consistency(fixtures)
        for path, message in pin_errors:
            raw_findings.append(
                {
                    "status": "FAIL",
                    "path": path,
                    "message": message,
                    "source": "version-pin",
                }
            )
        checks.append(
            evidence_check(
                "version_pin_consistency",
                "ERROR"
                if fixture_load_errors
                else "FAIL"
                if pin_errors
                else "PASS",
                "Manifest and real fixture version pins compared for exact equality with schema constants.",
                findingCount=len(pin_errors) + len(fixture_load_errors),
            )
        )
    except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
        checks.append(
            evidence_check(
                "version_pin_consistency",
                "ERROR",
                "Exact version-pin consistency could not be checked.",
                errorType=type(error).__name__,
            )
        )

    try:
        schema = load_json(SCHEMA_PATH)
        manifest = load_json(MANIFEST_PATH)
        schema_pins = (
            schema["$defs"]["apiVersion"]["const"],
            schema["$defs"]["contractVersion"]["const"],
        )
        manifest_pins = (manifest["apiVersion"], manifest["contractVersion"])
        compatibility = manifest["compatibility"]
        no_promise_rule = (
            "No compatibility guarantee is defined by ADR. A contract consumer must pin the exact immutable "
            "contract version; this revision makes no forward- or backward-compatibility promise."
        )
        pin_errors = [
            message
            for message, condition in (
                ("manifest pins do not exactly match schema pins", manifest_pins != schema_pins),
                ("compatibility policy is not OPEN", compatibility.get("status") != "OPEN"),
                ("manifest compatibility rule is not the accepted no-promise rule", compatibility.get("rule") != no_promise_rule),
            )
            if condition
        ]
        checks.append(
            evidence_check(
                "task_local_exact_pin_no_promises",
                "FAIL" if pin_errors else "PASS",
                "Task-local exact pins and the accepted no-compatibility-promises policy checked; no compatibility comparison is performed.",
                manifestPolicyStatus=compatibility.get("status"),
                comparisonPerformed=False,
                compatibilityPromise=False,
                findingCount=len(pin_errors),
            )
        )
    except (OSError, ValueError, json.JSONDecodeError, TypeError, KeyError) as error:
        checks.append(
            evidence_check(
                "task_local_exact_pin_no_promises",
                "ERROR",
                "Task-local exact-pin/no-promises evidence could not be evaluated.",
                errorType=type(error).__name__,
            )
        )

    try:
        documentation_errors, checked_links = validate_local_documentation()
        for path, message in documentation_errors:
            raw_findings.append(
                {
                    "status": "FAIL",
                    "path": path,
                    "message": message,
                    "source": "documentation",
                }
            )
        checks.append(
            evidence_check(
                "local_documentation_links",
                "FAIL" if documentation_errors else "PASS",
                "Bounded local Markdown links and fragments checked without network access.",
                documents=[repository_relative_path(path) for path in DOCUMENTATION_PATHS],
                checkedLinkCount=checked_links,
                findingCount=len(documentation_errors),
            )
        )
    except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
        checks.append(
            evidence_check(
                "local_documentation_links",
                "ERROR",
                "Bounded local Markdown documentation could not be checked.",
                errorType=type(error).__name__,
            )
        )

    severity = {"PASS": 0, "NOT_RUN": 1, "FAIL": 2, "ERROR": 3}
    status = max((check["status"] for check in checks), key=severity.__getitem__)
    raw_findings.sort(
        key=lambda finding: (
            finding["path"],
            finding["source"],
            finding["status"],
            finding["message"],
        )
    )
    return {
        "evidenceVersion": "codefactory-local-contract-evidence/v1",
        "status": status,
        "checks": checks,
        "fixtureProvenance": provenance,
        "fixtureHashMeaning": (
            "SHA-256 identifies these local fixture bytes only; it is not a signature, "
            "trusted provenance, or publication claim."
        ),
        "rawValidatorFindings": raw_findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Code Factory V1 logical contract record.")
    parser.add_argument("record", nargs="?", type=Path, help="JSON record to validate")
    parser.add_argument("--self-check", action="store_true", help="Validate the contract schema and manifest")
    parser.add_argument(
        "--local-evidence",
        action="store_true",
        help="Emit deterministic local contract-check evidence as JSON",
    )
    parser.add_argument("--catalog", type=Path, help="Validate all JSON records in a fixture catalog")
    parser.add_argument(
        "--context",
        type=Path,
        help="Resolve a record or catalog against this directory of known records",
    )
    arguments = parser.parse_args()

    if arguments.self_check and (
        arguments.local_evidence or arguments.record or arguments.catalog or arguments.context
    ):
        parser.error("--self-check cannot be combined with --local-evidence, record, --catalog, or --context")
    if arguments.local_evidence and (arguments.record or arguments.catalog or arguments.context):
        parser.error("--local-evidence cannot be combined with record, --catalog, or --context")
    if arguments.catalog and arguments.record:
        parser.error("provide either a record path or --catalog, not both")
    if arguments.context and not (arguments.record or arguments.catalog):
        parser.error("--context requires a record path or --catalog")
    if not arguments.self_check and not arguments.local_evidence and not (
        arguments.record or arguments.catalog
    ):
        parser.error("provide a record path, --catalog, --self-check, or --local-evidence")

    try:
        if arguments.local_evidence:
            evidence = generate_local_evidence()
            print(json.dumps(evidence, indent=2, sort_keys=True))
            return {
                "PASS": 0,
                "NOT_RUN": 0,
                "FAIL": 1,
                "ERROR": 2,
            }[evidence["status"]]
        if arguments.self_check:
            errors = validate_manifest()
        elif arguments.catalog:
            target = load_catalog(arguments.catalog)
            context = load_catalog(arguments.context) if arguments.context else []
            combined = [record for _, record in target + context]
            errors = catalog_findings(combined)
            for file_path, record in target:
                record_errors = validate_record(record)
                errors.extend(f"{file_path}: {error}" for error in record_errors)
                for status, message in context_findings(record, combined):
                    print(f"{status}: {file_path}: {message}")
                    if status in FAIL_CLOSED_STATUSES:
                        errors.append(f"{file_path}: {status}: {message}")
        else:
            record = load_json(arguments.record)
            errors = validate_record(record)
            if isinstance(record, dict):
                context = (
                    [candidate for _, candidate in load_catalog(arguments.context)]
                    if arguments.context
                    else []
                )
                combined_context = list(context)
                if not any(candidate == record for candidate in combined_context):
                    combined_context.append(record)
                for status, message in context_findings(record, combined_context):
                    if arguments.context or status == "OPEN":
                        print(f"{status}: {message}")
                    if status in FAIL_CLOSED_STATUSES and (arguments.context or status == "OPEN"):
                        errors.append(f"{status}: {message}")
    except ValueError as error:
        parser.exit(2, f"{error}\n")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("PASS: contract validation succeeded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
