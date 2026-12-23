"""Offline regression cases for private evidence records."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
from scripts.verify_evidence import milestone, routing, unique_keys


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        examples = (KIT / "docs/evidence.md").read_text().split("```json\n")[1:]
        self.delivery, self.observed = [json.loads(e.split("```")[0]) for e in examples]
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

    def test_duplicate_check_fails(self):
        with self.assertRaises(ValueError):
            json.loads('{"test":"fail","test":"pass"}', object_pairs_hook=unique_keys)
