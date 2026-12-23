"""Offline tests: all personal paths are redirected to temporary directories."""
import os
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
from model_registry import load_registry, targets
NATIVE = targets(load_registry(KIT / "models.toml"))


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.root = self.home / "custom-codex"
        self.skill = self.home / ".agents/skills/milestone-delivery"
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.root))

    def run_installer(self, *args, success=True, cwd=None):
        result = subprocess.run(
            [sys.executable, str(KIT / "install.py"), *args],
            env=self.env, cwd=cwd,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_preview_apply_idempotence_restore(self):
        self.run_installer()
        self.assertFalse(self.root.exists())
        self.assertFalse(self.skill.exists())
        out = self.run_installer("--apply")
        self.assertIn("Private backup:", out)
        backup, = self.root.glob("milestone-backup-*")
        self.assertFalse((self.root / "config.toml").exists())
        for name in ("balanced.config.toml", "milestone.config.toml"):
            self.assertEqual((self.root / name).read_bytes(), NATIVE["profiles/"+name])
        self.assertEqual(len(list((self.root / "agents").glob("*.toml"))), 6)
        for path in (KIT / "agents").glob("*.toml"):
            self.assertEqual(NATIVE["agents/"+path.name], (self.root / "agents" / path.name).read_bytes())
        self.assertTrue((self.skill / "SKILL.md").is_file())
        self.assertIn("No changes.", self.run_installer("--apply"))
        self.run_installer("--restore", str(backup))
        self.assertTrue((self.root / "milestone.config.toml").is_file())
        self.run_installer("--restore", str(backup), "--apply")
        self.assertFalse((self.root / "config.toml").exists())
        self.assertFalse((self.skill / "SKILL.md").exists())
        self.assertFalse((self.root / "balanced.config.toml").exists())
        self.assertFalse((self.root / "milestone.config.toml").exists())
        self.assertFalse(list((self.root / "agents").glob("*.toml")))

    def test_merge_and_restore_preserve_unrelated_values(self):
        self.root.mkdir()
        config = self.root / "config.toml"
        original = b'model = "other"\nservice_tier = "fast" # previous choice\n[agents]\nmax_threads = 9\ndefault_subagent_model = "another"\n[example]\nvalue = true\n'
        config.write_bytes(original)
        config.chmod(0o640)
        policy = self.root / "AGENTS.md"
        policy.write_bytes(b"# Existing notes\n")
        out = self.run_installer("--apply", "--overwrite-defaults")
        self.assertIn("WARNING", out)
        merged = tomllib.loads(config.read_text())
        self.assertEqual(merged["service_tier"], "default")
        self.assertEqual(merged["agents"]["max_threads"], 4)
        self.assertNotIn("max_concurrent_threads_per_session", merged["agents"])
        self.assertEqual(merged["agents"]["default_subagent_model"], "another")
        self.assertEqual(merged["example"], {"value": True})
        self.assertTrue(policy.read_bytes().startswith(b"# Existing notes\n"))
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(config.stat().st_mode & 0o777, 0o640)
        self.assertEqual(policy.read_bytes(), b"# Existing notes\n")

    def test_original_kit_upgrade_and_exact_rollback(self):
        fixture = KIT / "tests/fixtures/original-kit"
        self.root.mkdir()
        self.skill.mkdir(parents=True)
        self.root.joinpath("config.toml").write_bytes(fixture.joinpath("config.toml.fixture").read_bytes())
        self.root.joinpath("AGENTS.md").write_bytes(
            b"# Existing user notes\n\n" + fixture.joinpath("AGENTS.md.fixture").read_bytes()
        )
        (self.root / "agents").mkdir()
        for path in (KIT / "agents").glob("*.toml"):
            (self.root / "agents" / path.name).write_bytes(NATIVE["agents/"+path.name])
        for name in ("SKILL.md", "checkpoint.md"):
            shutil.copyfile(fixture / "milestone-delivery" / (name + ".fixture"), self.skill / name)
        tracked = [self.root / "config.toml", self.root / "AGENTS.md", *self.skill.iterdir()]
        originals = {path: path.read_bytes() for path in tracked}
        self.run_installer("--apply")
        self.assertEqual((self.root / "config.toml").read_bytes(), originals[self.root / "config.toml"])
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            b"# Existing user notes\n\n" + (KIT / "AGENTS.md").read_bytes(),
        )
        for name in ("SKILL.md", "checkpoint.md"):
            self.assertEqual((self.skill / name).read_bytes(), (KIT / "milestone-delivery" / name).read_bytes())
        self.assertIn("No changes.", self.run_installer("--apply"))
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        for path, value in originals.items():
            self.assertEqual(path.read_bytes(), value)

    def test_current_style_config_preserves_notification(self):
        self.root.mkdir()
        config = self.root / "config.toml"
        # Synthetic path: never store personal filesystem paths.
        original = (
            'model = "gpt-6-luna"\n'
            'model_reasoning_effort = "xhigh"\n'
            'notify = ["/example/notification-client", "turn-ended"]\n'
            'service_tier = "default"\n'
            '[agents]\nenabled = true\nmax_concurrent_threads_per_session = 8\n'
        )
        config.write_text(original)
        self.run_installer("--apply")
        merged = tomllib.loads(config.read_text())
        self.assertEqual(merged["notify"], ["/example/notification-client", "turn-ended"])
        self.assertEqual(merged["model"], "gpt-6-luna")
        self.assertEqual(merged["model_reasoning_effort"], "xhigh")
        self.assertEqual(merged["service_tier"], "default")
        self.assertEqual(merged["agents"]["max_concurrent_threads_per_session"], 8)
        self.assertEqual(config.read_text(), original)
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(config.read_text(), original)

    def test_unset_preferences_and_disabled_agents_preserved(self):
        self.root.mkdir()
        config = self.root / "config.toml"
        original = b'# Keep implicit defaults\n[agents]\nenabled = false\nmax_threads = 8\n'
        config.write_bytes(original)
        config.chmod(0o640)
        out = self.run_installer("--apply")
        self.assertIn("agents.enabled=false retained", out)
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(config.stat().st_mode & 0o777, 0o640)
        self.assertTrue(tomllib.loads((self.root / "milestone.config.toml").read_text())["agents"]["enabled"])

    def test_explicit_opt_in_fresh_config_and_restore(self):
        self.run_installer("--overwrite-defaults")
        self.assertFalse(self.root.exists())
        self.run_installer("--apply", "--overwrite-defaults")
        config = self.root / "config.toml"
        self.assertEqual(tomllib.loads(config.read_text()), tomllib.loads(NATIVE["config.toml"].decode()))
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--overwrite-defaults", success=False)
        self.run_installer("--restore", str(backup), "--apply")
        self.assertFalse(config.exists())

    def test_profile_collision_preserved_even_with_opt_in(self):
        self.root.mkdir()
        profile = self.root / "balanced.config.toml"
        profile.write_text('model = "custom"')
        self.run_installer("--apply", "--overwrite-defaults", success=False)
        self.assertEqual(profile.read_text(), 'model = "custom"')
        self.assertFalse((self.root / "config.toml").exists())
        self.assertFalse(self.skill.exists())

    def test_v02_policy_upgrade_preserves_global_and_rolls_back(self):
        self.root.mkdir()
        policy = self.root / "AGENTS.md"
        before = b"# Existing notes\n\n" + (KIT / "tests/fixtures/v0.2.0/AGENTS.md.fixture").read_bytes()
        policy.write_bytes(before)
        config = self.root / "config.toml"
        global_before = NATIVE["config.toml"]
        config.write_bytes(global_before)
        self.run_installer("--apply")
        self.assertEqual(policy.read_bytes(), b"# Existing notes\n\n" + (KIT / "AGENTS.md").read_bytes())
        self.assertEqual(config.read_bytes(), global_before)
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(policy.read_bytes(), before)
        self.assertEqual(config.read_bytes(), global_before)

    def migration_inputs(self, new_model="example-approved-successor", effort="high"):
        registry = self.home / "proposed.toml"
        registry.write_text((KIT / "models.toml").read_text().replace("gpt-6-luna", new_model)
                            + '\n[effort_overrides]\n"agents/implementation_worker.toml" = "' + effort + '"\n')
        rendered = targets(load_registry(registry))
        pairs = {}
        for payload in rendered.values():
            data = tomllib.loads(payload.decode())
            pairs.setdefault(data["model"], set()).add(data["model_reasoning_effort"])
        catalog = self.home / "catalog.json"
        catalog.write_text(json.dumps({"data": [
            {"model": model, "supportedReasoningEfforts": [{"reasoningEffort": e} for e in sorted(efforts)]}
            for model, efforts in pairs.items()], "nextCursor": None}))
        return registry, catalog

    def migration_args(self):
        registry, catalog = self.migration_inputs()
        return ("--update-models", "--registry", str(registry), "--catalog", str(catalog))

    def test_migration_never_installs_missing_files(self):
        args = self.migration_args()
        for flags in ((), ("--apply",)):
            self.assertIn("Missing migration target", self.run_installer(*args, *flags, success=False))
            self.assertFalse(self.root.exists())
            self.assertFalse(self.skill.exists())
        self.run_installer("--apply")
        (self.root / "milestone.config.toml").unlink()
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.run_installer(*args, "--apply", success=False)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_migration_ignores_personal_files(self):
        self.run_installer("--apply")
        (self.root / "AGENTS.md").unlink()
        (self.skill / "SKILL.md").unlink()
        checkpoint = self.skill / "checkpoint.md"
        checkpoint.write_text("personal notes")
        config = self.root / "config.toml"
        config.write_text("invalid [ TOML")
        self.run_installer(*self.migration_args(), "--apply")
        self.assertEqual(config.read_text(), "invalid [ TOML")
        self.assertEqual(checkpoint.read_text(), "personal notes")
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertFalse((self.skill / "SKILL.md").exists())
        self.assertIn("example-approved-successor", (self.root / "agents/repo_mapper.toml").read_text())

    def test_migration_rejects_duplicate_role(self):
        self.run_installer("--apply")
        (self.root / "agents/extra.toml").write_text('name = "repo_mapper"')
        self.assertIn("Duplicate role", self.run_installer(*self.migration_args(), "--apply", success=False))
        self.assertEqual((self.root / "agents/repo_mapper.toml").read_bytes(), NATIVE["agents/repo_mapper.toml"])

    def test_migration_rejects_partial_ownership_even_if_target_matches(self):
        self.run_installer("--apply")
        state = self.root / "orchestration-managed.json"
        record = json.loads(state.read_text())
        del record["files"]["profiles/balanced.config.toml"]
        state.write_text(json.dumps(record))
        self.assertIn("Unmanaged", self.run_installer(*self.migration_args(), "--apply", success=False))

    def test_resume_partial_restore_and_repeat(self):
        self.root.mkdir()
        policy = self.root / "AGENTS.md"
        policy.write_text("personal")
        policy.chmod(0o640)
        self.run_installer("--apply")
        backup, = self.root.glob("milestone-backup-*")
        args = ("--restore", str(backup))
        policy.write_text("personal")
        policy.chmod(0o640)
        (self.root / "orchestration-managed.json").unlink()
        self.run_installer(*args)
        self.assertTrue((self.skill / "SKILL.md").exists())
        self.run_installer(*args, "--apply")
        self.assertFalse((self.skill / "SKILL.md").exists())
        self.assertEqual(policy.read_text(), "personal")
        self.assertEqual(policy.stat().st_mode & 0o777, 0o640)
        self.assertIn("No changes", self.run_installer(*args, "--apply"))

    def test_partial_restore_rejects_unrelated_mode_change(self):
        self.run_installer("--apply")
        backup, = self.root.glob("milestone-backup-*")
        (self.root / "balanced.config.toml").unlink()
        (self.skill / "SKILL.md").chmod(0o640)
        self.run_installer("--restore", str(backup), "--apply", success=False)
        self.assertTrue((self.root / "milestone.config.toml").exists())

    def test_v04_checkpoint_upgrade_and_restore(self):
        self.skill.mkdir(parents=True)
        checkpoint = self.skill / "checkpoint.md"
        old = (KIT / "tests/fixtures/v0.4.0/checkpoint.md.fixture").read_bytes()
        checkpoint.write_bytes(old)
        self.run_installer("--apply")
        self.assertEqual(checkpoint.read_bytes(), (KIT / "milestone-delivery/checkpoint.md").read_bytes())
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(checkpoint.read_bytes(), old)

    def seed_pre_compat_policy(self):
        fixture = KIT / "tests/fixtures/pre-compat"
        self.run_installer("--apply")
        original = {
            self.root / "AGENTS.md": b"# Personal notes\n\n" + (fixture / "AGENTS.md.fixture").read_bytes(),
            **{self.skill / name: (fixture / "milestone-delivery" / (name + ".fixture")).read_bytes()
               for name in ("SKILL.md", "checkpoint.md")}
        }
        for path, payload in original.items():
            path.write_bytes(payload)
            path.chmod(0o640)
        return original

    def test_pre_compat_upgrade_preview_apply_restore(self):
        original = self.seed_pre_compat_policy()
        config = self.root / "config.toml"
        config.write_text('model = "personal-model"\n')
        config.chmod(0o640)
        state = self.root / "orchestration-managed.json"
        state_before = state.read_bytes()
        roles_before = {p: p.read_bytes() for p in (self.root / "agents").glob("*.toml")}
        self.run_installer()
        self.assertEqual(original, {p: p.read_bytes() for p in original})
        out = self.run_installer("--apply")
        backup = Path(next(line.split("Private backup: ", 1)[1] for line in out.splitlines()
                           if line.startswith("Private backup: ")))
        self.assertEqual((self.root / "AGENTS.md").read_bytes(),
                         b"# Personal notes\n\n" + (KIT / "AGENTS.md").read_bytes())
        for name in ("SKILL.md", "checkpoint.md"):
            self.assertEqual((self.skill / name).read_bytes(), (KIT / "milestone-delivery" / name).read_bytes())
        self.assertEqual(config.read_text(), 'model = "personal-model"\n')
        self.assertEqual(config.stat().st_mode & 0o777, 0o640)
        self.assertEqual(state.read_bytes(), state_before)
        self.assertEqual(roles_before, {p: p.read_bytes() for p in roles_before})
        self.assertIn("No changes.", self.run_installer("--apply"))
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(original, {p: p.read_bytes() for p in original})
        self.assertTrue(all(p.stat().st_mode & 0o777 == 0o640 for p in original))

    def test_pre_compat_upgrade_refuses_edited_policy_or_skill(self):
        original = self.seed_pre_compat_policy()
        for path, payload in original.items():
            with self.subTest(path=path.name):
                path.write_bytes(payload + b"\n# Personal edit\n")
                before = {p: p.read_bytes() for p in original}
                backups = set(self.root.glob("milestone-backup-*"))
                self.run_installer("--apply", success=False)
                self.assertEqual(before, {p: p.read_bytes() for p in original})
                self.assertEqual(backups, set(self.root.glob("milestone-backup-*")))
                path.write_bytes(payload)

    def test_install_migrate_restore_leave_project_files_unchanged(self):
        project = self.home / "project"
        shutil.copytree(KIT / "tests/fixtures/project", project)

        def snapshot():
            return {p.relative_to(project): (p.read_bytes(), p.stat().st_mode)
                    for p in project.rglob("*") if p.is_file()}

        before = snapshot()
        self.run_installer(cwd=project)
        self.assertEqual(before, snapshot())
        self.run_installer("--apply", cwd=project)
        self.assertEqual(before, snapshot())
        initial, = self.root.glob("milestone-backup-*")
        out = self.run_installer(*self.migration_args(), "--apply", cwd=project)
        migrated = Path(next(line.split("Private backup: ", 1)[1] for line in out.splitlines()
                             if line.startswith("Private backup: ")))
        self.assertEqual(before, snapshot())
        self.run_installer("--restore", str(migrated), "--apply", cwd=project)
        self.run_installer("--restore", str(initial), "--apply", cwd=project)
        self.assertEqual(before, snapshot())

    def test_explicit_migration_preview_apply_rollback(self):
        self.run_installer("--apply")
        registry, catalog = self.migration_inputs()
        args = ("--registry", str(registry), "--catalog", str(catalog))
        role = self.root / "agents/implementation_worker.toml"
        before = role.read_bytes()
        state = self.root / "orchestration-managed.json"
        state_before = state.read_bytes()
        self.run_installer("--check-models", *args)
        self.run_installer("--apply", *args, success=False)
        self.assertEqual(role.read_bytes(), before)
        out = self.run_installer("--update-models", *args)
        self.assertIn("Migrate agents/implementation_worker.toml", out)
        self.assertEqual(role.read_bytes(), before)
        self.assertEqual(state.read_bytes(), state_before)
        out = self.run_installer("--update-models", "--apply", *args)
        backup = Path(next(line.split("Private backup: ",1)[1] for line in out.splitlines() if line.startswith("Private backup: ")))
        data = tomllib.loads(role.read_text())
        self.assertEqual(data["model"], "example-approved-successor")
        self.assertEqual(data["model_reasoning_effort"], "high")
        self.assertFalse((self.root / "config.toml").exists())
        self.assertIn("No changes.", self.run_installer("--apply", *args))
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(role.read_bytes(), before)
        self.assertEqual(state.read_bytes(), state_before)

    def test_migration_rejects_modified_role_atomically(self):
        self.run_installer("--apply")
        registry, catalog = self.migration_inputs()
        role = self.root / "agents/repo_mapper.toml"
        role.write_bytes(role.read_bytes() + b"\n# local edit\n")
        other = self.root / "agents/implementation_worker.toml"
        before = other.read_bytes()
        self.run_installer("--update-models", "--apply", "--registry", str(registry),
                           "--catalog", str(catalog), success=False)
        self.assertEqual(other.read_bytes(), before)
        self.assertTrue(role.read_bytes().endswith(b"# local edit\n"))

    def test_catalog_rejects_missing_model_effort_and_pagination(self):
        registry, catalog = self.migration_inputs()
        args = ("--check-models", "--registry", str(registry), "--catalog", str(catalog))
        original = json.loads(catalog.read_text())
        for bad in ({"data": [], "nextCursor": None},
                    {"data": original["data"], "nextCursor": "more"},
                    {"data": [{"model": item["model"], "supportedReasoningEfforts": []}
                              for item in original["data"]]}):
            catalog.write_text(json.dumps(bad))
            self.run_installer(*args, success=False)
            self.assertFalse(self.root.exists())

    def test_invalid_registry_and_missing_catalog_fail_without_writes(self):
        registry, _ = self.migration_inputs()
        self.run_installer("--apply", "--registry", str(registry), success=False)
        self.run_installer("--update-models", "--registry", str(registry), success=False)
        registry.write_text('[tiers.economy]\nmodel = "anything"\n')
        self.run_installer("--registry", str(registry), success=False)
        self.assertFalse(self.root.exists())

    def test_malformed_managed_state_is_not_used(self):
        self.run_installer("--apply")
        state = self.root / "orchestration-managed.json"
        role = self.root / "agents/repo_mapper.toml"
        before = role.read_bytes()
        state.write_text('{"schema":1,"files":{"arbitrary/path":"bad"}}')
        self.run_installer("--apply", success=False)
        self.assertEqual(role.read_bytes(), before)

    def test_previous_version_managed_files_can_migrate(self):
        self.root.mkdir()
        fixture = KIT / "tests/fixtures/v0.3.0"
        self.root.joinpath("AGENTS.md").write_bytes((fixture/"AGENTS.md.fixture").read_bytes())
        self.root.joinpath("agents").mkdir()
        for path in (fixture/"agents").glob("*.fixture"):
            self.root.joinpath("agents", path.name.removesuffix(".fixture")).write_bytes(path.read_bytes())
        for path in (fixture/"profiles").glob("*.fixture"):
            self.root.joinpath(path.name.removesuffix(".fixture")).write_bytes(path.read_bytes())
        registry, catalog = self.migration_inputs()
        self.run_installer("--update-models","--apply","--registry",str(registry),"--catalog",str(catalog))
        self.assertEqual(tomllib.loads((self.root/"agents/repo_mapper.toml").read_text())["model"], "example-approved-successor")
        self.assertEqual((self.root/"AGENTS.md").read_bytes(), (fixture/"AGENTS.md.fixture").read_bytes())
        self.assertFalse(self.skill.exists())

    def test_edited_previous_kit_policy_is_not_overwritten(self):
        self.root.mkdir()
        policy = self.root / "AGENTS.md"
        original = (KIT / "tests/fixtures/original-kit/AGENTS.md.fixture").read_bytes() + b"\nUser edits\n"
        policy.write_bytes(original)
        self.run_installer("--apply", success=False)
        self.assertEqual(policy.read_bytes(), original)
        self.assertFalse((self.root / "config.toml").exists())

    def test_override_blocks_installation(self):
        self.root.mkdir()
        (self.root / "AGENTS.override.md").write_text("# Existing override")
        self.run_installer("--apply", success=False)
        self.assertFalse((self.root / "config.toml").exists())

    def test_symlink_target_is_not_changed(self):
        self.root.mkdir()
        target = self.home / "target.toml"
        target.write_text('model = "other"')
        (self.root / "config.toml").symlink_to(target)
        self.run_installer("--apply", success=False)
        self.assertEqual(target.read_text(), 'model = "other"')
        self.assertFalse(self.skill.exists())

    def test_conflicting_role_fails_before_writes(self):
        role = self.root / "agents/repo_mapper.toml"
        role.parent.mkdir(parents=True)
        role.write_text("custom content")
        self.run_installer("--apply", success=False)
        self.assertFalse((self.root / "config.toml").exists())
        self.assertEqual(role.read_text(), "custom content")
        self.assertFalse(self.skill.exists())

    def test_conflicting_concurrency_aliases(self):
        self.root.mkdir()
        config = self.root / "config.toml"
        original = "[agents]\nmax_threads = 5\nmax_concurrent_threads_per_session = 6\n"
        config.write_text(original)
        self.run_installer("--apply", success=False)
        self.assertEqual(config.read_text(), original)
        self.assertFalse(self.skill.exists())

    def test_restore_refuses_later_edits(self):
        self.run_installer("--apply")
        backup, = self.root.glob("milestone-backup-*")
        config = self.root / "milestone.config.toml"
        config.write_text("# updated after installation\n")
        self.run_installer("--restore", str(backup), "--apply", success=False)
        self.assertEqual(config.read_text(), "# updated after installation\n")
        self.assertTrue((self.skill / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
