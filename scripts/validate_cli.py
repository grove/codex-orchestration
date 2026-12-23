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


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(argv, env, cwd, expect_success=True):
    result = subprocess.run(argv, env=env, cwd=cwd, text=True, capture_output=True, timeout=TIMEOUT)
    require((result.returncode == 0) == expect_success,
            f"{Path(argv[0]).name} {argv[1]} returned {result.returncode}")
    return result.stdout


def verify_config_and_skill(codex, env, project):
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
        expected = tomllib.loads((KIT / "config.toml").read_text())
        for key in ("model", "model_reasoning_effort", "service_tier"):
            require(effective.get(key) == expected[key], f"Effective {key} differs from kit default")
        agents = effective.get("agents") or {}
        for key, value in expected["agents"].items():
            require(agents.get(key) == value, f"Effective agents.{key} differs from kit default")
        for key in ("default_subagent_model", "default_subagent_reasoning_effort"):
            require(agents.get(key) is None, f"Unexpected effective agents.{key}")
        print("PASS: effective owner model, effort, service tier and worker cap")
        result = request(3, "skills/list", {"cwds": [str(project)], "forceReload": True})
        found = [skill for entry in result["data"] for skill in entry.get("skills", [])
                 if skill.get("name") == "milestone-delivery" and skill.get("enabled") is True]
        require(len(found) == 1, "Expected exactly one enabled milestone-delivery skill")
        print("PASS: milestone-delivery skill discovered and enabled")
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
            # Deliberately do not inherit API keys, auth tokens, hooks or user's CODEX_HOME.
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home),
                   "CODEX_HOME": str(home / ".codex"), "TMPDIR": str(temp)}
            print(run([exe, "--version"], env, project).strip())
            run([sys.executable, str(KIT / "install.py"), "--apply"], env, project)
            startup = [exe, "app-server", "--strict-config", "--print-startup-config"]
            json.loads(run(startup, env, project))
            print("PASS: strict startup configuration")
            config = home / ".codex/config.toml"
            original = config.read_bytes()
            try:
                config.write_bytes(b"unknown_orchestration_validation_key = true\n" + original)
                run(startup, env, project, expect_success=False)
                print("PASS: unknown key rejected in strict mode")
            finally:
                config.write_bytes(original)
            verify_config_and_skill(exe, env, project)
            print("NOT TESTED: authenticated routing, context exclusion, actual service tier or usage")
            return 0
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
