#!/usr/bin/env python3
import argparse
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
FIXTURE_DIRECTORIES = (
    CONTRACT_DIRECTORY / "fixtures" / "canonical",
    CONTRACT_DIRECTORY / "fixtures" / "adversarial",
)
DOCUMENTATION_PATHS = (
    CONTRACT_DIRECTORY / "README.md",
    REPOSITORY_ROOT / "docs" / "progress" / "CFV1-007.md",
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


def load_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read JSON from {path}: {error}") from error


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

    if record["kind"] == "CoherentPlan":
        require_reference_kind(spec["task"], "$.spec.task", "Task")
        require_reference_kind(spec["source"], "$.spec.source", "SourceSnapshot")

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

    if record["kind"] == "Feedback":
        require_reference_kind(spec["publication"], "$.spec.publication", "Publication")
        require_reference_kind(spec["reviewedPatch"], "$.spec.reviewedPatch", "Patch")

    return errors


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
            # Profile contents and agent-type assignments remain open. A profile
            # reference is recorded, but is deliberately not resolved here.
            findings.append(
                ("OPEN", f"{path}: ModelProfile {record_id} is provisional; no assignment is inferred")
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
        if spec.get("plan") != quality.get("plan") or spec.get("patch") != quality.get("patch"):
            findings.append(("ERROR", "$.spec.quality: MISMATCHED_INPUT; publication bindings differ"))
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
        "agentDefinition",
        "roleChange",
        "profileChange",
        "publication",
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


def generate_local_evidence() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    raw_findings: list[dict[str, str]] = []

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
        raw_findings.append({"status": "ERROR", "path": path, "message": message})

    fixture_validation_errors: dict[str, list[tuple[str, str]]] = {
        "canonical": [],
        "adversarial": [],
    }
    for file_path, record in fixtures:
        relative_path = repository_relative_path(file_path)
        group = "canonical" if file_path.is_relative_to(FIXTURE_DIRECTORIES[0]) else "adversarial"
        try:
            record_errors = validate_record(record)
        except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
            record_errors = [f"validator raised {type(error).__name__}"]
        for message in record_errors:
            fixture_validation_errors[group].append((relative_path, message))
            raw_findings.append(
                {"status": "ERROR", "path": relative_path, "message": message}
            )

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
        group_errors = fixture_validation_errors[group]
        checks.append(
            evidence_check(
                f"{group}_fixture_records",
                "FAIL" if group_errors else "PASS",
                f"Real {group} fixture records checked directly by the production validator.",
                fixtureCount=len(group_fixtures),
                findingCount=len(group_errors),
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
        cli_errors: list[str] = []
        combined = [record for _, record in target + context]
        target_label = (
            repository_relative_path(target[0][0].parent)
            if target
            else "."
        )
        for error in catalog_findings(combined):
            cli_errors.append(error)
            raw_findings.append(
                {"status": "ERROR", "path": target_label, "message": error}
            )
        for file_path, record in target:
            relative_path = repository_relative_path(file_path)
            for error in validate_record(record):
                cli_errors.append(f"{relative_path}: {error}")
                raw_findings.append(
                    {"status": "ERROR", "path": relative_path, "message": error}
                )
            for finding_status, message in context_findings(record, combined):
                raw_findings.append(
                    {
                        "status": finding_status,
                        "path": relative_path,
                        "message": message,
                    }
                )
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
        check_status = (
            "ERROR" if input_errors else "FAIL" if exit_code else "PASS"
        )
        return evidence_check(
            check_id,
            check_status,
            "Production catalog/context semantics applied to real fixtures; raw outcomes are listed separately.",
            recordCount=len(target),
            reportedExitCode=exit_code,
            findingCount=len(cli_errors),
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
            raw_findings.append({"status": "FAIL", "path": path, "message": message})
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
        compatibility_status = load_json(MANIFEST_PATH)["compatibility"]["status"]
        if compatibility_status == "OPEN":
            compatibility_summary = (
                "No forward- or backward-compatibility comparison is run; the manifest policy remains OPEN and makes no such promise."
            )
        else:
            compatibility_summary = (
                "No forward- or backward-compatibility comparison is run by this local evidence command; no compatibility claim is made."
            )
        checks.append(
            evidence_check(
                "forward_backward_compatibility",
                "NOT_RUN",
                compatibility_summary,
                manifestPolicyStatus=compatibility_status,
            )
        )
    except (OSError, ValueError, json.JSONDecodeError, TypeError) as error:
        checks.append(
            evidence_check(
                "forward_backward_compatibility",
                "ERROR",
                "Manifest compatibility policy could not be read; compatibility remains unchecked.",
                errorType=type(error).__name__,
            )
        )

    try:
        documentation_errors, checked_links = validate_local_documentation()
        for path, message in documentation_errors:
            raw_findings.append({"status": "FAIL", "path": path, "message": message})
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
                for status, message in context_findings(record, context + [record]):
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
