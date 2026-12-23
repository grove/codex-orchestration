"""Render explicit model mappings; no discovery, network requests, or automatic replacement."""
import json
import re
import tomllib
from pathlib import Path

KIT = Path(__file__).resolve().parent
TIERS = {"economy", "balanced", "diagnostics", "advanced"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_registry(path):
    data = tomllib.loads(Path(path).read_text())
    require(set(data) <= {"tiers", "effort_overrides"} and "tiers" in data and isinstance(data["tiers"], dict)
            and set(data["tiers"]) == TIERS, "Registry must define the four known tiers")
    for tier, item in data["tiers"].items():
        require(isinstance(item, dict) and set(item) == {"model", "efforts"},
                f"Invalid registry fields for {tier}")
        require(isinstance(item["model"], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]*", item["model"]),
                f"Invalid model ID for {tier}")
        require(isinstance(item["efforts"], list) and item["efforts"] and
                all(isinstance(e, str) and re.fullmatch(r"[a-z][a-z0-9_-]*", e) for e in item["efforts"])
                and len(set(item["efforts"])) == len(item["efforts"]),
                f"Invalid efforts for {tier}")
    overrides = data.get("effort_overrides", {})
    valid_paths = {"config.toml", *[p.relative_to(KIT).as_posix() for p in (KIT/"agents").glob("*.toml")],
                   *[p.relative_to(KIT).as_posix() for p in (KIT/"profiles").glob("*.toml")]}
    require(isinstance(overrides, dict) and set(overrides) <= valid_paths and
            all(isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_-]*", v) for v in overrides.values()),
            "Effort overrides must name known kit templates and valid effort strings")
    return data


def render(path, registry):
    text = Path(path).read_text()
    data = tomllib.loads(text)
    tier = data.pop("model_tier", None)
    effort = registry.get("effort_overrides", {}).get(Path(path).relative_to(KIT).as_posix(), data.get("model_reasoning_effort"))
    require(isinstance(tier, str) and tier in registry["tiers"], f"Unknown tier in {Path(path).name}")
    entry = registry["tiers"][tier]
    require(effort in entry["efforts"], f"Unsupported required effort {effort} for {tier} in {Path(path).name}")
    require("model" not in data, f"Template contains a direct model ID: {Path(path).name}")
    native, count = re.subn(r'^model_tier = "[^"]+"$', lambda _: "model = " + json.dumps(entry["model"]), text, flags=re.M)
    native, effort_count = re.subn(r'^model_reasoning_effort = "[^"]+"$', lambda _: "model_reasoning_effort = " + json.dumps(effort), native, flags=re.M)
    data["model_reasoning_effort"] = effort
    require(count == 1 and effort_count == 1 and tomllib.loads(native) == dict(data, model=entry["model"]),
            f"Ambiguous model template: {Path(path).name}")
    return native.encode()


def targets(registry):
    paths = [KIT / "config.toml", *sorted((KIT / "agents").glob("*.toml")),
             *sorted((KIT / "profiles").glob("*.toml"))]
    return {p.relative_to(KIT).as_posix(): render(p, registry) for p in paths}


def check_catalog(path, rendered):
    """Compare with a user-provided complete model/list result; never fetch credentials."""
    document = json.loads(Path(path).read_text())
    require(isinstance(document, dict), "Catalog must be a model/list JSON object")
    result = document.get("result", document)
    require(isinstance(result, dict) and isinstance(result.get("data"), list)
            and result.get("nextCursor") is None,
            "Supply a complete model/list result (no outstanding nextCursor)")
    models = {}
    for entry in result["data"]:
        require(isinstance(entry, dict) and isinstance(entry.get("model"), str)
                and entry["model"] not in models, "Malformed or duplicate catalog model")
        models[entry["model"]] = entry
    errors = []
    for path, content in rendered.items():
        d = tomllib.loads(content.decode())
        model, effort = d["model"], d["model_reasoning_effort"]
        item = models.get(model)
        if not item:
            errors.append(f"{path}: {model} absent from provided catalog")
            continue
        levels = item.get("supportedReasoningEfforts")
        if not isinstance(levels, list) or not any(isinstance(e, dict) and e.get("reasoningEffort") == effort for e in levels):
            errors.append(f"{path}: {model} {effort} unsupported or unknown in provided catalog")
        if item.get("upgrade") or item.get("upgradeInfo") or item.get("hidden"):
            print(f"NOTICE {path}: catalog indicates a successor or hidden model; review manually")
    require(not errors, "\n".join(errors))
    print("PASS: all configured model/effort pairs occur in the supplied catalog (not live entitlement proof)")
