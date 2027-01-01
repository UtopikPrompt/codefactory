import copy
import importlib.util
import json
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPOSITORY_ROOT / "contracts" / "v1" / "validate.py"
SPEC = importlib.util.spec_from_file_location("contract_v1_validate_publication", VALIDATOR_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def load_fixture(group: str, name: str) -> dict:
    path = REPOSITORY_ROOT / "contracts" / "v1" / "fixtures" / group / name
    return json.loads(path.read_text(encoding="utf-8"))


class ContractV1PublicationBindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.publication = load_fixture("canonical", "publication.json")
        self.verdict = load_fixture("canonical", "quality-verdict.json")

    def bindings(self, publication=None, catalog=None):
        return validator.publication_quality_findings(
            publication or self.publication,
            catalog if catalog is not None else [self.verdict],
        )

    def test_publication_requires_exact_quality_shape(self) -> None:
        for field in (
            "reference",
            "outcome",
            "plan",
            "patch",
            "evaluator",
            "policyRevision",
            "inputs",
            "evidence",
        ):
            with self.subTest(field=field):
                publication = copy.deepcopy(self.publication)
                del publication["spec"]["quality"][field]
                self.assertTrue(validator.validate_record(publication))

    def test_input_and_evidence_order_are_irrelevant(self) -> None:
        publication = copy.deepcopy(self.publication)
        publication["spec"]["quality"]["inputs"].reverse()
        publication["spec"]["quality"]["evidence"].reverse()
        self.assertEqual(self.bindings(publication), [])

    def test_every_copied_quality_field_is_compared_to_verdict(self) -> None:
        for field in (
            "outcome",
            "plan",
            "patch",
            "evaluator",
            "policyRevision",
            "inputs",
            "evidence",
        ):
            with self.subTest(field=field):
                publication = copy.deepcopy(self.publication)
                if field == "outcome":
                    verdict = copy.deepcopy(self.verdict)
                    verdict["spec"]["outcome"] = "FAIL"
                    findings = self.bindings(publication, [verdict])
                elif field in {"inputs", "evidence"}:
                    publication["spec"]["quality"][field].pop()
                    findings = self.bindings(publication)
                elif field in {"plan", "patch"}:
                    publication["spec"]["quality"][field]["recordId"] = f"{field}-other"
                    findings = self.bindings(publication)
                elif field == "evaluator":
                    publication["spec"]["quality"][field]["identifier"] = "evaluator-other"
                    findings = self.bindings(publication)
                else:
                    publication["spec"]["quality"][field]["value"] = "policy-other"
                    findings = self.bindings(publication)
                self.assertTrue(any(status in {"ERROR", "DENY"} for status, _ in findings))

    def test_publication_plan_and_patch_must_match_resolved_verdict(self) -> None:
        for field in ("plan", "patch"):
            with self.subTest(field=field):
                publication = copy.deepcopy(self.publication)
                publication["spec"][field]["revision"]["value"] = "revision-other"
                messages = [message for _, message in self.bindings(publication)]
                self.assertTrue(any(f"$.spec.{field}" in message for message in messages))

    def test_duplicate_reference_identity_with_different_revision_is_denied(self) -> None:
        publication = copy.deepcopy(self.publication)
        duplicate = copy.deepcopy(publication["spec"]["quality"]["inputs"][0])
        duplicate["revision"]["value"] = "different-revision"
        publication["spec"]["quality"]["inputs"].append(duplicate)
        statuses = [status for status, _ in self.bindings(publication)]
        self.assertIn("DENY", statuses)

    def test_quality_resolution_fails_closed(self) -> None:
        cases = []

        stale = copy.deepcopy(self.publication)
        stale["spec"]["quality"]["reference"]["revision"]["value"] = "quality-r0"
        cases.append(("stale", stale, [self.verdict], "FAIL/STALE_REVISION"))

        unknown = copy.deepcopy(self.publication)
        unknown["spec"]["quality"]["reference"]["recordId"] = "quality-missing"
        cases.append(("unknown", unknown, [self.verdict], "UNKNOWN"))

        cross_tenant = copy.deepcopy(self.verdict)
        cross_tenant["tenantId"] = "tenant-other"
        cases.append(("cross-tenant", self.publication, [cross_tenant], "DENY"))

        duplicate = copy.deepcopy(self.verdict)
        duplicate["revision"]["value"] = "quality-r2"
        cases.append(("duplicate", self.publication, [self.verdict, duplicate], "ERROR"))

        malformed = copy.deepcopy(self.verdict)
        del malformed["spec"]["evaluator"]
        cases.append(("malformed", self.publication, [malformed], "ERROR"))

        for label, publication, catalog, expected_status in cases:
            with self.subTest(label=label):
                self.assertIn(expected_status, [s for s, _ in self.bindings(publication, catalog)])

    def test_malformed_publication_context_fails_without_raising(self) -> None:
        publication = copy.deepcopy(self.publication)
        publication["spec"]["quality"] = ["not-an-object"]
        findings = validator.context_findings(publication, [self.verdict, publication])
        self.assertIn("ERROR", [status for status, _ in findings])


if __name__ == "__main__":
    unittest.main()
