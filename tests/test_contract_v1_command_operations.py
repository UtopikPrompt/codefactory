import copy
import importlib.util
import json
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPOSITORY_ROOT / "contracts" / "v1" / "validate.py"
SPEC = importlib.util.spec_from_file_location("contract_v1_command_operations", VALIDATOR_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def load_fixture(group: str, name: str) -> dict:
    path = REPOSITORY_ROOT / "contracts" / "v1" / "fixtures" / group / name
    return json.loads(path.read_text(encoding="utf-8"))


class ContractV1CommandOperationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.operation = load_fixture("canonical", "command-operation.json")
        self.result = load_fixture("canonical", "role-change.json")

    def findings(self, operation, catalog):
        return validator.command_operation_findings(operation, [operation, *catalog])

    def retarget(self, operation: dict, result: dict) -> None:
        operation["spec"]["commandFingerprint"]["value"] = (
            validator.canonical_command_fingerprint(operation["spec"]["command"])
        )
        operation["spec"]["authoritativeResult"] = {
            "kind": result["kind"],
            "recordId": result["recordId"],
            "revision": result["revision"],
        }

    def test_fingerprint_is_canonical_utf8_sha256(self) -> None:
        self.assertEqual(validator.validate_record(self.operation), [])
        invalid = copy.deepcopy(self.operation)
        invalid["spec"]["command"]["spec"]["principal"] = "principal-fixture-002"
        self.assertTrue(
            any("commandFingerprint" in error for error in validator.validate_record(invalid))
        )

    def test_same_key_fingerprint_and_command_reuses_exact_authority(self) -> None:
        replay = copy.deepcopy(self.operation)
        replay["recordId"] = "command-operation-replay"
        replay["revision"]["value"] = "command-operation-replay-r1"
        replay["spec"]["authoritativeOperation"] = {
            "kind": "CommandOperation",
            "recordId": self.operation["recordId"],
            "revision": self.operation["revision"],
        }
        replay["spec"]["replay"] = {"state": "REPLAY", "outcome": "REUSED"}
        replay["spec"]["reconciliation"] = {"state": "CONFIRMED", "outcome": "MATCHED"}
        self.assertEqual(
            self.findings(replay, [self.operation, self.result]),
            [],
        )

    def test_operation_key_conflict_and_fingerprint_reuse_are_denied(self) -> None:
        key_conflict = copy.deepcopy(self.operation)
        key_conflict["recordId"] = "command-operation-conflict"
        key_conflict["revision"]["value"] = "command-operation-conflict-r1"
        key_conflict["spec"]["command"]["spec"]["principal"] = "principal-conflict"
        self.retarget(key_conflict, self.result)

        reuse = copy.deepcopy(self.operation)
        reuse["recordId"] = "command-operation-reuse"
        reuse["revision"]["value"] = "command-operation-reuse-r1"
        reuse["spec"]["operationId"] = "operation-other"

        key_messages = self.findings(
            key_conflict, [self.operation, self.result]
        )
        reuse_messages = self.findings(reuse, [self.operation, self.result])
        self.assertIn("DENY", [status for status, _ in key_messages])
        self.assertIn("KEY_CONFLICT", " ".join(message for _, message in key_messages))
        self.assertIn(
            "FINGERPRINT_REUSE",
            " ".join(message for _, message in reuse_messages),
        )

    def test_result_conflict_missing_and_duplicate_fail_closed(self) -> None:
        conflict = copy.deepcopy(self.operation)
        conflict["spec"]["command"]["spec"]["principal"] = "principal-conflict"
        conflict["spec"]["commandFingerprint"]["value"] = (
            validator.canonical_command_fingerprint(conflict["spec"]["command"])
        )
        conflict_findings = self.findings(conflict, [self.result])
        self.assertIn(
            "CONFLICTING_RESULT",
            " ".join(message for _, message in conflict_findings),
        )

        missing = copy.deepcopy(self.operation)
        missing["spec"]["authoritativeResult"]["recordId"] = "role-change-missing"
        missing_findings = self.findings(missing, [])
        self.assertIn("UNKNOWN", [status for status, _ in missing_findings])

        duplicate = copy.deepcopy(self.result)
        duplicate["revision"]["value"] = "role-change-r2"
        duplicate_findings = self.findings(self.operation, [self.result, duplicate])
        self.assertIn("ERROR", [status for status, _ in duplicate_findings])

    def test_stale_malformed_and_cross_tenant_results_fail_closed(self) -> None:
        stale = copy.deepcopy(self.operation)
        stale["spec"]["authoritativeResult"]["revision"]["value"] = "role-change-old"
        self.assertIn(
            "FAIL/STALE_REVISION",
            [status for status, _ in self.findings(stale, [self.result])],
        )

        cross_tenant = copy.deepcopy(self.result)
        cross_tenant["tenantId"] = "tenant-other"
        self.assertIn(
            "DENY",
            [status for status, _ in self.findings(self.operation, [cross_tenant])],
        )

        malformed = copy.deepcopy(self.result)
        del malformed["spec"]["actorRole"]
        self.assertIn(
            "ERROR",
            [status for status, _ in self.findings(self.operation, [malformed])],
        )

    def test_external_unknown_result_remains_unknown(self) -> None:
        result = load_fixture("canonical", "publication.json")
        result["spec"]["state"] = "UNKNOWN"
        operation = copy.deepcopy(self.operation)
        operation["spec"]["command"] = {"kind": "Publication", "spec": result["spec"]}
        operation["spec"]["replay"] = {"state": "ORIGINAL", "outcome": "UNKNOWN"}
        operation["spec"]["reconciliation"] = {
            "state": "AMBIGUOUS",
            "outcome": "UNRESOLVED",
        }
        self.retarget(operation, result)
        self.assertIn(
            "UNKNOWN",
            [status for status, _ in self.findings(operation, [result])],
        )


if __name__ == "__main__":
    unittest.main()
