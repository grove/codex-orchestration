#!/usr/bin/env python3
"""Check an installed Codex CLI without using personal credentials or model turns."""
import argparse
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tomllib

KIT = Path(__file__).resolve().parents[1]
TIMEOUT = 20
sys.path.insert(0, str(KIT))
from model_registry import load_registry, targets
NATIVE = targets(load_registry(KIT / "models.toml"))
PROJECT_FIXTURE = KIT / "tests/fixtures/project"
EXPECTED_SKILLS = ("milestone-delivery", "project-resume", "project-reassess")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(argv, env, cwd, expect_success=True):
    result = subprocess.run(argv, env=env, cwd=cwd, text=True, capture_output=True, timeout=TIMEOUT)
    require((result.returncode == 0) == expect_success,
            f"{Path(argv[0]).name} {argv[1]} returned {result.returncode}")
    return result.stdout


def verify_config_and_skill(codex, env, project, expected, label):
    # Only local, read-only RPCs. No thread/start, turn/start or model requests.
    proc = subprocess.Popen(
        [codex, "app-server", "--strict-config", "--listen", "stdio://"],
        env=env, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True,
    )
    responses = queue.Queue()

    def collect():
        try:
            for line in proc.stdout:
                responses.put(line)
        finally:
            responses.put(None)

    reader = threading.Thread(target=collect, daemon=True)
    reader.start()

    def send(message):
        proc.stdin.write(json.dumps(message) + "\n")
        proc.stdin.flush()

    def request(rid, method, params):
        send({"id": rid, "method": method, "params": params})
        deadline = time.monotonic() + TIMEOUT
        while True:
            try:
                line = responses.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty as exc:
                raise RuntimeError(f"Timed out waiting for {method}") from exc
            require(line is not None, f"App server exited during {method}")
            obj = json.loads(line)
            if obj.get("id") == rid:
                require("result" in obj, f"App server rejected {method}")
                return obj["result"]
            require(time.monotonic() < deadline, f"Timed out waiting for {method}")

    try:
        request(1, "initialize", {"clientInfo": {
            "name": "codex_orchestration_validation",
            "title": "Codex Orchestration Validation",
            "version": (KIT / "VERSION").read_text().strip(),
        }})
        send({"method": "initialized"})
        effective = request(2, "config/read", {"includeLayers": False, "cwd": str(project)})["config"]
        for key in ("model", "model_reasoning_effort", "service_tier"):
            require(effective.get(key) == expected[key], f"Effective {key} differs from kit default")
        agents = effective.get("agents") or {}
        for key, value in expected["agents"].items():
            require(agents.get(key) == value, f"Effective agents.{key} differs from kit default")
        for key in ("default_subagent_model", "default_subagent_reasoning_effort"):
            require(agents.get(key) is None, f"Unexpected effective agents.{key}")
        require(effective.get("project_doc_max_bytes") == 65536, "Project config layer not retained")
        print(f"PASS: {label}: effective owner model, effort, tier, worker cap and project config layer")
        result = request(3, "skills/list", {"cwds": [str(project)], "forceReload": True})
        skills = [skill for entry in result["data"] for skill in entry.get("skills", [])]
        for name in EXPECTED_SKILLS:
            found = [skill for skill in skills if skill.get("name") == name and skill.get("enabled") is True]
            require(len(found) == 1, f"Expected exactly one enabled {name} skill")
        print("PASS: personal and project skills discovered and enabled")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        proc.stdin.close()
        reader.join(timeout=2)
        proc.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", default="codex", help="Path to an already installed Codex CLI")
    args = parser.parse_args()
    exe = shutil.which(args.codex)
    if not exe:
        print("UNAVAILABLE: Codex CLI not installed", file=sys.stderr)
        return 2
    exe = str(Path(exe).resolve())
    try:
        with tempfile.TemporaryDirectory(prefix="orchestration-validation-") as directory:
            root = Path(directory).resolve()
            home = root / "home"
            project = root / "project"
            temp = root / "tmp"
            for path in (home, project, temp):
                path.mkdir()
            shutil.copytree(PROJECT_FIXTURE, project, dirs_exist_ok=True)
            project_before = {p.relative_to(project): p.read_bytes()
                              for p in project.rglob("*") if p.is_file()}
            # Deliberately do not inherit API keys, auth tokens, hooks or user's CODEX_HOME.
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home),
                   "CODEX_HOME": str(home / ".codex"), "TMPDIR": str(temp)}
            print(run([exe, "--version"], env, project).strip())
            run(["git", "init", "-q"], env, project)
            trust = ('\n[projects.' + json.dumps(str(project)) + ']\ntrust_level = "trusted"\n').encode()
            config = home / ".codex/config.toml"
            config.parent.mkdir()
            original = (
                b'model = "gpt-6-luna"\nmodel_reasoning_effort = "xhigh"\n'
                b'service_tier = "default"\n[agents]\nenabled = true\n'
                b'max_concurrent_threads_per_session = 8\n'
            )
            original += trust
            config.write_bytes(original)
            run([sys.executable, str(KIT / "install.py"), "--apply"], env, project)
            require(config.read_bytes() == original, "Default install modified global settings")
            print("PASS: original global configuration preserved byte-for-byte")
            startup = [exe, "app-server", "--strict-config", "--print-startup-config"]
            json.loads(run(startup, env, project))
            print("PASS: strict startup configuration")
            try:
                config.write_bytes(b"unknown_orchestration_validation_key = true\n" + original)
                run(startup, env, project, expect_success=False)
                print("PASS: unknown key rejected in strict mode")
            finally:
                config.write_bytes(original)
            verify_config_and_skill(exe, env, project, tomllib.loads(original.decode()), "preserved global")
            for name in ("balanced", "milestone"):
                profile = config.parent / f"{name}.config.toml"
                profile_bytes = profile.read_bytes()
                require(profile_bytes == NATIVE["profiles/"+profile.name],
                        f"Installed {name} profile differs from source")
                # The app-server subcommand does not accept --profile on all versions.
                # Verify selection via the local MCP list command (no servers configured).
                selected = [exe, "--profile", name, "mcp", "list"]
                run(selected, env, project)
                try:
                    profile.write_bytes(b"invalid [ profile syntax")
                    run(selected, env, project, expect_success=False)
                    print(f"PASS: {name} profile selection and malformed-profile negative control")
                finally:
                    profile.write_bytes(profile_bytes)
                # Check the profile's values as a standalone temporary config.
                # This verifies parsing and effective values, not layered runtime routing.
                try:
                    config.write_bytes(profile_bytes + trust)
                    json.loads(run(startup, env, project))
                    verify_config_and_skill(exe, env, project, tomllib.loads(profile_bytes.decode()),
                                            f"{name} profile as standalone config")
                finally:
                    config.write_bytes(original)
            require(config.read_bytes() == original, "Global settings changed during validation")
            run([sys.executable, str(KIT / "install.py"), "--apply", "--overwrite-defaults"], env, project)
            verify_config_and_skill(exe, env, project, tomllib.loads(NATIVE["config.toml"].decode()),
                                    "explicit global opt-in")
            # Exercise precedence with a conflicting key, independently of
            # profile selection (which app-server cannot inspect on all clients).
            local_config = project / ".codex/config.toml"
            local_before = local_config.read_bytes()
            try:
                local_config.write_bytes(local_before + b'\n[agents]\nmax_concurrent_threads_per_session = 2\n')
                expected_override = tomllib.loads(NATIVE["config.toml"].decode())
                expected_override["agents"]["max_concurrent_threads_per_session"] = 2
                verify_config_and_skill(exe, env, project, expected_override,
                                        "project worker limit overrides user limit")
            finally:
                local_config.write_bytes(local_before)
            require(all((project / path).read_bytes() == data for path, data in project_before.items()),
                    "Project fixture files modified")
            print("PASS: project config, roles, skills and policy files preserved")
            print("NOT TESTED: project role discovery, layered session metadata, authenticated routing, policy loading by workers, context exclusion, actual request tier or usage")
            return 0
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
