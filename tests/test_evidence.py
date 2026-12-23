"""Offline regression cases for private evidence records."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
from scripts.verify_evidence import milestone, routing, unique_keys


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        examples = (KIT / "docs/evidence.md").read_text().split("```json\n")[1:]
        self.delivery, self.observed, self.policy, self.na_check, self.project_roles = [
            json.loads(e.split("```")[0]) for e in examples
        ]
        self.registry = KIT / "models.toml"

    def test_examples(self):
        milestone(self.delivery)
        routing(self.observed, self.registry)

    def test_review_must_be_fresh_independent_qualified_and_current(self):
        for field, value in (("fresh", False), ("reviewer", self.delivery["authors"][0]),
                             ("role", "routine_reviewer"), ("candidate", "stale"),
                             ("evidence", "unknown"), ("status", "changes required")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                milestone(dict(self.delivery, review={**self.delivery["review"], field: value}))

    def test_blocking_risks_and_checks(self):
        with self.assertRaises(ValueError):
            milestone(dict(self.delivery, unresolved_risks=["recovery untested"]))
        with self.assertRaises(ValueError):
            milestone(dict(self.delivery, checks={}))
        for field, value in (("candidate", "stale"), ("status", "skipped"), ("evidence", "")):
            record = deepcopy(self.delivery)
            next(iter(record["checks"].values()))[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                milestone(record)

    def test_incomplete_or_mismatched_routing(self):
        for key, field, value in (("balanced", "worker_cap", 8), ("milestone", "service_tier", "unknown"),
                                  ("critical_reviewer", "model", "other"), ("repo_mapper", "isolated", 1),
                                  ("implementation_worker", "effort", "high"), ("test_engineer", "evidence", "")):
            record = deepcopy(self.observed)
            record[key][field] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                routing(record, self.registry)
        self.observed.pop("diagnostics_engineer")
        with self.assertRaises(ValueError):
            routing(self.observed, self.registry)

    def project_delivery(self):
        record = deepcopy(self.delivery)
        record["review"]["role"] = "rockstream_verifier"
        record["checks"]["connector compatibility"] = deepcopy(self.na_check)
        return record

    def test_project_policy_examples_and_default_remains_strict(self):
        record = self.project_delivery()
        record["limitations"] = [{"scope": "production deployment outside this candidate",
                                  "reason": "not commissioned", "evidence": "scope record"}]
        milestone(record, self.policy)
        with self.assertRaises(ValueError):
            milestone(record)
        record["review"]["role"] = "critical_reviewer"
        with self.assertRaises(ValueError):
            milestone(record, self.policy)

    def test_project_policy_rejects_wrong_candidate_risk_or_unqualified_review(self):
        record = self.project_delivery()
        for policy in (dict(self.policy, candidate="stale"), dict(self.policy, risk="routine"),
                       dict(self.policy, review_roles={"rockstream_verifier": "routine"}),
                       dict(self.policy, review_roles={"routine_reviewer": "high"}),
                       dict(self.policy, checks={})):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                milestone(record, policy)
        for field, value in (("reviewer", record["authors"][0]), ("candidate", "stale"),
                             ("fresh", False), ("status", "changes required")):
            invalid = deepcopy(record)
            invalid["review"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                milestone(invalid, self.policy)

    def test_project_policy_rejects_omitted_required_and_inapplicable_evidence(self):
        for key in ("installer tests", "connector compatibility"):
            record = self.project_delivery()
            del record["checks"][key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                milestone(record, self.policy)
        for field, value in (("status", "skipped"), ("status", "fail"), ("candidate", "stale"),
                             ("rationale", ""), ("evidence", "unknown")):
            record = self.project_delivery()
            record["checks"]["connector compatibility"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                milestone(record, self.policy)
        record = self.project_delivery()
        record["checks"]["installer tests"] = self.na_check
        with self.assertRaises(ValueError):
            milestone(record, self.policy)
        record = self.project_delivery()
        record["unresolved_risks"] = ["unverified recovery"]
        with self.assertRaises(ValueError):
            milestone(record, self.policy)
        record = self.project_delivery()
        record["limitations"] = [{"scope": "outside", "reason": "unknown", "evidence": "log"}]
        with self.assertRaises(ValueError):
            milestone(record, self.policy)

    def test_project_policy_requires_applicable_check(self):
        record = self.project_delivery()
        record["checks"]["installer tests"] = self.na_check
        policy = deepcopy(self.policy)
        policy["checks"]["installer tests"] = "may_be_inapplicable"
        with self.assertRaisesRegex(ValueError, "At least one applicable check"):
            milestone(record, policy)

    def test_project_routing_checks_each_additional_role(self):
        record = deepcopy(self.observed)
        for name, expected in self.project_roles.items():
            record[name] = dict(expected, isolated=True, evidence="runtime-thread")
        routing(record, self.registry, self.project_roles)
        with self.assertRaises(ValueError):
            routing(record, self.registry)
        for field, value in (("model", "other"), ("effort", "medium"),
                             ("isolated", False), ("evidence", "unknown")):
            invalid = deepcopy(record)
            invalid["rockstream_verifier"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                routing(invalid, self.registry, self.project_roles)
        del record["rockstream_architect"]
        with self.assertRaises(ValueError):
            routing(record, self.registry, self.project_roles)
        with self.assertRaises(ValueError):
            routing(self.observed, self.registry, {"critical_reviewer": {"model": "other", "effort": "high"}})

    def test_project_policy_cli_and_mode_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            record, policy = directory / "record.json", directory / "policy.json"
            record.write_text(json.dumps(self.project_delivery()))
            policy.write_text(json.dumps(self.policy))
            command = [sys.executable, str(KIT / "scripts/verify_evidence.py")]
            success = subprocess.run([*command, "milestone", str(record), "--project-policy", str(policy)],
                                     capture_output=True, text=True)
            self.assertEqual(success.returncode, 0, success.stderr)
            wrong = subprocess.run([*command, "routing", str(record), "--project-policy", str(policy)],
                                   capture_output=True, text=True)
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn("applies only", wrong.stderr)
            policy.write_text('{"candidate":"abc123","candidate":"other"}')
            invalid = subprocess.run([*command, "milestone", str(record), "--project-policy", str(policy)],
                                     capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn("Duplicate JSON key", invalid.stderr)

    def test_project_roles_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            record, roles = directory / "observations.json", directory / "roles.json"
            observations = deepcopy(self.observed)
            for name, expected in self.project_roles.items():
                observations[name] = dict(expected, isolated=True, evidence="runtime-thread")
            record.write_text(json.dumps(observations))
            roles.write_text(json.dumps(self.project_roles))
            command = [sys.executable, str(KIT / "scripts/verify_evidence.py"),
                       "routing", str(record), "--project-roles", str(roles)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            observations["rockstream_verifier"]["isolated"] = "unknown"
            record.write_text(json.dumps(observations))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("rockstream_verifier.isolated", result.stderr)

    def test_duplicate_check_fails(self):
        with self.assertRaises(ValueError):
            json.loads('{"test":"fail","test":"pass"}', object_pairs_hook=unique_keys)
