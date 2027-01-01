import importlib.util
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPOSITORY_ROOT / "contracts" / "v1" / "validate.py"
SPEC = importlib.util.spec_from_file_location("contract_v1_validate", VALIDATOR_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def observation(path: str, status: str) -> dict[str, str]:
    return {
        "status": status,
        "path": path,
        "message": "observed fixture result",
        "source": "test",
    }


class ContractV1EvidenceTests(unittest.TestCase):
    def test_expectations_cover_exact_current_fixture_inventory(self) -> None:
        expectations = validator.load_fixture_expectations()
        actual = sorted(
            path.as_posix().removeprefix(f"{REPOSITORY_ROOT.as_posix()}/")
            for directory in validator.FIXTURE_DIRECTORIES
            for path in directory.rglob("*.json")
        )
        self.assertEqual(sorted(expectations["fixtures"]), actual)

    def test_expected_negative_observations_produce_outer_pass(self) -> None:
        evidence = validator.generate_local_evidence()
        checks = {check["id"]: check for check in evidence["checks"]}
        self.assertEqual(evidence["status"], "PASS")
        self.assertEqual(checks["adversarial_fixture_records"]["status"], "PASS")
        self.assertEqual(checks["adversarial_context"]["status"], "PASS")
        self.assertTrue(
            any(
                finding["status"] in {"OPEN", "DENY", "UNKNOWN", "NOT_RUN", "ERROR"}
                for finding in evidence["rawValidatorFindings"]
            )
        )

    def test_compatibility_check_is_bounded_exact_pin_and_no_promises(self) -> None:
        evidence = validator.generate_local_evidence()
        checks = {check["id"]: check for check in evidence["checks"]}
        check = checks["task_local_exact_pin_no_promises"]
        self.assertEqual(check["status"], "PASS")
        self.assertIs(check["comparisonPerformed"], False)
        self.assertIs(check["compatibilityPromise"], False)
        self.assertNotIn("forward_backward_compatibility", checks)
        self.assertFalse(any(item["status"] == "NOT_RUN" for item in evidence["checks"]))

    def test_missing_extra_and_malformed_observations_fail_closed(self) -> None:
        path = "contracts/v1/fixtures/adversarial/example.json"
        expected = {
            path: {
                "directStatuses": ["DENY"],
                "contextStatuses": [],
            }
        }
        self.assertEqual(
            validator.observation_expectation_errors(
                {path: [observation(path, "DENY")]},
                expected,
                "directStatuses",
            ),
            [],
        )
        self.assertTrue(
            validator.observation_expectation_errors(
                {path: []}, expected, "directStatuses"
            )
        )
        self.assertTrue(
            validator.observation_expectation_errors(
                {path: [observation(path, "DENY"), observation(path, "ERROR")]},
                expected,
                "directStatuses",
            )
        )
        malformed = observation(path, "UNKNOWN_STATUS")
        self.assertTrue(
            validator.observation_expectation_errors(
                {path: [malformed]}, expected, "directStatuses"
            )
        )

    def test_malformed_expectation_file_is_rejected(self) -> None:
        malformed = {
            "expectationVersion": "codefactory-fixture-expectations/v1",
            "fixtures": {"contracts/v1/fixtures/example.json": {}},
            "catalogs": {
                "canonical": [],
                "adversarialContext": [],
            },
        }
        with self.assertRaisesRegex(ValueError, "malformed fixture expectation"):
            validator.validate_fixture_expectations(malformed)


if __name__ == "__main__":
    unittest.main()
