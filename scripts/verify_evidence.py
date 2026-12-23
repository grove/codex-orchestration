"""Check private milestone or routing observations without contacting a provider."""
import argparse
import json
from pathlib import Path
import sys
import tomllib

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
from model_registry import load_registry, targets


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and value.strip().lower() not in ("", "unknown", "not run")


def milestone(record):
    candidate = record["candidate"]
    require(label(candidate), "Missing candidate")
    authors = record["authors"]
    require(isinstance(authors, list) and authors and all(map(label, authors)), "Missing authors")
    risk = record["risk"]
    require(risk in ("routine", "high"), "Unknown risk level")
    checks = record["checks"]
    require(isinstance(checks, dict) and checks, "List required checks by name")
    for name, check in checks.items():
        require(label(name) and check["candidate"] == candidate and check["status"] == "pass"
                and label(check["evidence"]), f"Incomplete or stale check {name}")
    review = record["review"]
    require(review["candidate"] == candidate and review["status"] == "clear"
            and label(review["evidence"]), "Missing or stale review clearance")
    require(label(review["reviewer"]) and review["reviewer"].strip() not in
            {author.strip() for author in authors} and review["fresh"] is True,
            "Review needs a fresh non-author")
    require(review["role"] == "critical_reviewer" or
            (risk == "routine" and review["role"] == "routine_reviewer"),
            "Reviewer does not meet risk requirement")
    require(record["unresolved_risks"] == [], "Unresolved risks remain")


def routing(record, registry):
    expected = {}
    for path, payload in targets(load_registry(registry)).items():
        if path == "config.toml":
            continue  # Global defaults are optional.
        config = tomllib.loads(payload.decode())
        values = {"model": config["model"], "effort": config["model_reasoning_effort"]}
        if path.startswith("profiles/"):
            values.update(service_tier=config["service_tier"],
                          worker_cap=config["agents"]["max_concurrent_threads_per_session"])
        else:
            values["isolated"] = True
        expected[Path(path).name.split(".")[0]] = values
    require(set(record) == set(expected), "Supply both profiles and all six roles")
    for name, fields in expected.items():
        observed = record[name]
        require(isinstance(observed, dict) and label(observed.get("evidence")),
                f"{name} needs a runtime evidence reference")
        for key, value in fields.items():
            actual = observed.get(key)
            require(type(actual) is type(value) and actual == value,
                    f"{name}.{key} differs or is unknown")


def unique_keys(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("milestone", "routing"))
    parser.add_argument("record", type=Path)
    parser.add_argument("--registry", type=Path, default=KIT / "models.toml")
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(), object_pairs_hook=unique_keys)
        require(isinstance(record, dict), "Expected a JSON object")
        if args.kind == "milestone":
            milestone(record)
        else:
            routing(record, args.registry)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Incomplete or inconsistent {args.kind} record: {error}\n")
    print(f"PASS: supplied {args.kind} record is consistent. Observations are self-reported.")


if __name__ == "__main__":
    main()
