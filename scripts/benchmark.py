"""Summarize private paired run records offline. See docs/benchmark.md."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median


CONFIGS = ("owner", "worker", "review", "milestone")


def group_runs(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array of runs")
    groups = defaultdict(dict)
    for i, row in enumerate(rows, 1):
        fields = ("pair", "task", "revision", "checks", "unit", "window")
        if not isinstance(row, dict) or not all(
            isinstance(row.get(k), str) and row[k].strip() for k in fields
        ):
            raise ValueError(f"Row {i} requires nonempty strings for {', '.join(fields)}")
        if row.get("config") not in CONFIGS or row.get("result") not in ("pass", "fail", "incomplete"):
            raise ValueError(f"Row {i} has an invalid config or result")
        if type(row.get("retries")) is not int or row["retries"] < 0:
            raise ValueError(f"Row {i} requires a nonnegative integer retry count")
        for key in ("usage", "seconds"):
            value = row.get(key)
            if value is not None and (type(value) not in (int, float)
                                      or not math.isfinite(value) or value < 0):
                raise ValueError(f"Row {i} requires nonnegative finite {key} or null")
        group = groups[row["pair"]]
        if row["config"] in group:
            raise ValueError(f"Duplicate configuration in row {i}")
        group[row["config"]] = row
    return groups


def exclusion(base, run):
    if base is None or run is None:
        return "missing owner or comparison"
    for key in ("task", "revision", "checks", "unit", "window"):
        if base[key] != run[key]:
            return f"different {key}"
    if base["result"] != "pass" or run["result"] != "pass":
        return "failed or incomplete"
    if not base.get("usage") or run.get("usage") is None:
        return "unknown usage or zero baseline"
    return None


def summarize(rows):
    comparisons = []
    qualified = defaultdict(list)
    for pair, runs in group_runs(rows).items():
        base = runs.get("owner")
        variants = [name for name in CONFIGS[1:] if name in runs]
        for name in variants or [None]:
            run = runs.get(name)
            item = {"pair": pair, "config": name, "excluded": exclusion(base, run)}
            comparisons.append(item)
            for label, row in (("owner", base), ("candidate", run)):
                if row:
                    item[label] = {k: row.get(k) for k in ("result", "retries", "usage", "seconds", "unit", "window")}
            if item["excluded"]:
                continue
            item["usage_reduction_pct"] = 100 * (1 - run["usage"] / base["usage"])
            if base.get("seconds") and run.get("seconds") is not None:
                item["time_reduction_pct"] = 100 * (1 - run["seconds"] / base["seconds"])
            qualified[name, run["unit"], run["window"]].append(item)

    summaries = []
    for (name, unit, window), items in sorted(qualified.items()):
        times = [item["time_reduction_pct"] for item in items if "time_reduction_pct" in item]
        summaries.append({
            "config": name, "unit": unit, "window": window, "pairs": len(items),
            "median_usage_reduction_pct": median(item["usage_reduction_pct"] for item in items),
            "timed_pairs": len(times), "median_time_reduction_pct": median(times) if times else None,
        })
    return {"comparisons": comparisons, "summary": summaries}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    args = parser.parse_args()
    try:
        report = summarize(json.loads(args.records.read_text(encoding="utf-8")))
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
