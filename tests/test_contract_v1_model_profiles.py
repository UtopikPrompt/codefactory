import copy
import importlib.util
import json
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPOSITORY_ROOT / "contracts" / "v1" / "validate.py"
SPEC = importlib.util.spec_from_file_location("contract_v1_model_profiles", VALIDATOR_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def load_fixture(group: str, name: str) -> dict:
    path = REPOSITORY_ROOT / "contracts" / "v1" / "fixtures" / group / name
    return json.loads(path.read_text(encoding="utf-8"))


class ContractV1ModelProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = load_fixture("canonical", "model-profile.json")
        self.request = load_fixture("canonical", "model-gateway-request.json")

    def findings(self, record, catalog=None):
        return validator.context_findings(
            record,
            catalog if catalog is not None else [self.profile, record],
        )

    def test_profile_has_only_baseline_spec_and_valid_canonical_digest(self) -> None:
        self.assertEqual(validator.validate_record(self.profile), [])
        for field in (
            "endpoint",
            "model",
            "provider",
            "backend",
            "deployment",
            "routing",
            "secret",
            "activationState",
            "assignment",
        ):
            with self.subTest(field=field):
                profile = copy.deepcopy(self.profile)
                profile["spec"][field] = "forbidden"
                self.assertTrue(validator.validate_record(profile))

        drifted = copy.deepcopy(self.profile)
        drifted["spec"]["canonicalDigest"]["value"] = "0" * 64
        self.assertTrue(
            any("canonicalDigest" in error for error in validator.validate_record(drifted))
        )

    def test_profile_reference_requires_exact_revision_and_digest(self) -> None:
        reference = copy.deepcopy(self.request["spec"]["profile"])
        self.assertEqual(set(reference), {"kind", "recordId", "revision", "canonicalDigest"})

        missing = copy.deepcopy(self.request)
        del missing["spec"]["profile"]["canonicalDigest"]
        self.assertTrue(validator.validate_record(missing))

        wrong = copy.deepcopy(self.request)
        wrong["spec"]["profile"]["canonicalDigest"]["value"] = "f" * 64
        messages = [message for _, message in self.findings(wrong)]
        self.assertTrue(any("PROFILE_DIGEST_DRIFT" in message for message in messages))

    def test_resolution_fails_closed_for_unknown_stale_duplicate_cross_tenant(self) -> None:
        cases = []
        cases.append(("unknown", self.request, [], "UNKNOWN"))

        stale_request = copy.deepcopy(self.request)
        stale_request["spec"]["profile"]["revision"]["value"] = "profile-old"
        cases.append(("stale", stale_request, [self.profile], "FAIL/STALE_REVISION"))

        duplicate = copy.deepcopy(self.profile)
        duplicate["revision"]["value"] = "profile-r2"
        cases.append(("duplicate", self.request, [self.profile, duplicate], "ERROR"))

        cross_tenant = copy.deepcopy(self.profile)
        cross_tenant["tenantId"] = "tenant-other"
        cases.append(("cross-tenant", self.request, [cross_tenant], "DENY"))

        for label, record, catalog, expected in cases:
            with self.subTest(label=label):
                statuses = [status for status, _ in self.findings(record, catalog)]
                self.assertIn(expected, statuses)

    def test_request_retry_and_resume_require_identical_profile_pin(self) -> None:
        retry = load_fixture("canonical", "model-gateway-retry.json")
        resume = load_fixture("canonical", "model-gateway-resume.json")
        self.assertEqual(self.request["spec"]["profile"], retry["spec"]["profile"])
        self.assertEqual(self.request["spec"]["profile"], resume["spec"]["profile"])
        self.assertFalse(
            any(status != "PASS" for status, _ in self.findings(
                retry, [self.profile, self.request, retry, resume]
            ))
        )

        drift = copy.deepcopy(resume)
        drift["spec"]["profile"]["canonicalDigest"]["value"] = "0" * 64
        findings = self.findings(drift, [self.profile, self.request, retry, drift])
        self.assertTrue(any("profile pin changed" in message for _, message in findings))

    def test_result_repeats_the_exact_request_profile_pin(self) -> None:
        result = load_fixture("canonical", "model-gateway-result.json")
        self.assertEqual(result["spec"]["profile"], self.request["spec"]["profile"])
        self.assertFalse(
            any(
                "exactly match" in message
                for _, message in self.findings(
                    result, [self.profile, self.request, result]
                )
            )
        )


if __name__ == "__main__":
    unittest.main()
