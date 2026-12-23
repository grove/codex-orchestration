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


DEFAULT_REVIEW_ROLES = {"routine_reviewer": "routine", "critical_reviewer": "high"}


def project_requirements(policy, candidate, risk):
    """Use a separately supplied candidate-scoped project policy, never role claims in the record."""
    require(isinstance(policy, dict) and set(policy) == {"candidate", "risk", "review_roles", "checks"},
            "Project policy needs candidate, risk, review_roles and checks")
    require(policy["candidate"] == candidate and policy["risk"] == risk,
            "Project policy is stale or risk differs")
    roles = policy["review_roles"]
    require(isinstance(roles, dict) and roles and all(label(name) and level in ("routine", "high")
            for name, level in roles.items()), "Invalid project reviewer qualifications")
    for name, level in roles.items():
        require(name not in DEFAULT_REVIEW_ROLES or level == DEFAULT_REVIEW_ROLES[name],
                "Project policy cannot redefine a kit reviewer qualification")
    checks = policy["checks"]
    require(isinstance(checks, dict) and checks and all(label(name) and requirement in
            ("required", "may_be_inapplicable") for name, requirement in checks.items()),
            "Invalid project check requirements")
    return roles, checks


def milestone(record, project_policy=None):
    candidate = record["candidate"]
    require(label(candidate), "Missing candidate")
    authors = record["authors"]
    require(isinstance(authors, list) and authors and all(map(label, authors)), "Missing authors")
    risk = record["risk"]
    require(risk in ("routine", "high"), "Unknown risk level")
    checks = record["checks"]
    require(isinstance(checks, dict) and checks, "List required checks by name")
    roles, requirements = DEFAULT_REVIEW_ROLES, {}
    if project_policy is not None:
        roles, requirements = project_requirements(project_policy, candidate, risk)
        require(set(checks) == set(requirements), "Project check list differs from supplied requirements")
    passed = False
    for name, check in checks.items():
        require(isinstance(check, dict) and label(name) and check["candidate"] == candidate
                and label(check["evidence"]), f"Incomplete or stale check {name}")
        if check["status"] == "pass":
            passed = True
        else:
            require(check["status"] == "not_applicable" and requirements.get(name) == "may_be_inapplicable"
                    and label(check.get("rationale")), f"Unapproved, incomplete or failed check {name}")
    require(passed, "At least one applicable check must pass")
    review = record["review"]
    require(review["candidate"] == candidate and review["status"] == "clear"
            and label(review["evidence"]), "Missing or stale review clearance")
    require(label(review["reviewer"]) and review["reviewer"].strip() not in
            {author.strip() for author in authors} and review["fresh"] is True,
            "Review needs a fresh non-author")
    level = roles.get(review["role"])
    require(level == "high" or (risk == "routine" and level == "routine"),
            "Reviewer does not meet risk requirement")
    require(record["unresolved_risks"] == [], "Unresolved risks remain")
    limitations = record.get("limitations", [])
    require(isinstance(limitations, list) and all(isinstance(item, dict) and
            all(label(item.get(key)) for key in ("scope", "reason", "evidence"))
            for item in limitations), "Record scoped limitations with reason and evidence")


def routing(record, registry, project_roles=None):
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
    if project_roles is not None:
        require(isinstance(project_roles, dict) and project_roles, "Expected project role mapping")
        for name, fields in project_roles.items():
            require(label(name) and name not in expected, "Project roles must not redefine kit roles or profiles")
            require(isinstance(fields, dict) and set(fields) == {"model", "effort"}
                    and all(label(value) for value in fields.values()), f"Invalid routing expectation for {name}")
            expected[name] = dict(fields, isolated=True)
    require(set(record) == set(expected), "Supply both profiles, all six kit roles and any requested project roles")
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


def read_object(path):
    result = json.loads(path.read_text(), object_pairs_hook=unique_keys)
    require(isinstance(result, dict), "Expected a JSON object")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("milestone", "routing"))
    parser.add_argument("record", type=Path)
    parser.add_argument("--registry", type=Path, default=KIT / "models.toml")
    parser.add_argument("--project-policy", type=Path, help="optional candidate-scoped milestone requirements")
    parser.add_argument("--project-roles", type=Path, help="optional explicit expectations for additional routing roles")
    args = parser.parse_args()
    if args.project_policy and args.kind != "milestone":
        parser.error("--project-policy applies only to milestone")
    if args.project_roles and args.kind != "routing":
        parser.error("--project-roles applies only to routing")
    try:
        record = read_object(args.record)
        if args.kind == "milestone":
            policy = read_object(args.project_policy) if args.project_policy else None
            milestone(record, policy)
        else:
            roles = read_object(args.project_roles) if args.project_roles else None
            routing(record, args.registry, roles)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Incomplete or inconsistent {args.kind} record: {error}\n")
    print(f"PASS: supplied {args.kind} record is consistent. Observations are self-reported; project acceptance is separate.")


if __name__ == "__main__":
    main()
