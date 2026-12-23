"""Synthetic benchmark measurements test the arithmetic, never actual savings."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.benchmark import summarize


def run(config, **changes):
    return dict({"pair": "1", "task": "fix", "revision": "abc", "checks": "suite",
                 "config": config, "result": "pass", "retries": 0, "usage": 8,
                 "seconds": 4, "unit": "tokens", "window": "run"}, **changes)


class BenchmarkTests(unittest.TestCase):
    def test_four_configurations_medians_and_separate_windows(self):
        report = summarize([
            run("owner"), run("worker", usage=6), run("review", usage=10),
            run("milestone", seconds=2), run("owner", pair="2", seconds=0),
            run("worker", pair="2", usage=2), run("owner", pair="3", window="week"),
            run("worker", pair="3", window="week", usage=0)
        ])
        buckets = {(r["config"], r["window"]): r for r in report["summary"]}
        worker = buckets["worker", "run"]
        self.assertEqual(worker["pairs"], 2)
        self.assertEqual(worker["timed_pairs"], 1)
        self.assertEqual(worker["median_usage_reduction_pct"], 50)
        self.assertEqual(buckets["review", "run"]["median_usage_reduction_pct"], -25)
        self.assertEqual(buckets["milestone", "run"]["median_time_reduction_pct"], 50)
        self.assertEqual(buckets["worker", "week"]["median_usage_reduction_pct"], 100)

    def test_exclusions_preserve_failures_without_savings(self):
        for change in (dict(usage=None), dict(result="fail"), dict(result="incomplete"),
                       dict(unit="credits"), dict(window="day"), dict(revision="other"),
                       dict(task="other"), dict(checks="weaker")):
            report = summarize([run("owner"), run("review", retries=2, **change)])
            self.assertFalse(report["summary"])
            item, = report["comparisons"]
            self.assertTrue(item["excluded"])
            self.assertEqual(item["candidate"]["retries"], 2)
            self.assertNotIn("usage_reduction_pct", item)
        for rows in ([run("owner", usage=0), run("worker")], [run("owner")], [run("review")]):
            report = summarize(rows)
            self.assertFalse(report["summary"])
            self.assertTrue(report["comparisons"][0]["excluded"])

    def test_reject_bad_or_duplicate_rows(self):
        for rows in ([], [run("owner")] * 2, [run("other")], [run("owner", retries=True)],
                     [run("owner", seconds=-1)], [run("review", usage=float("nan"))]):
            with self.assertRaises(ValueError):
                summarize(rows)
