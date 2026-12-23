"""Offline tests: all personal paths are redirected to temporary directories."""
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

KIT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.root = self.home / "custom-codex"
        self.skill = self.home / ".agents/skills/milestone-delivery"
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.root))

    def run_installer(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(KIT / "install.py"), *args],
            env=self.env,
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
            self.assertEqual((self.root / name).read_bytes(), (KIT / "profiles" / name).read_bytes())
        self.assertEqual(len(list((self.root / "agents").glob("*.toml"))), 6)
        for path in (KIT / "agents").glob("*.toml"):
            self.assertEqual(path.read_bytes(), (self.root / "agents" / path.name).read_bytes())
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
        shutil.copytree(KIT / "agents", self.root / "agents")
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
        self.assertEqual(tomllib.loads(config.read_text()), tomllib.loads((KIT / "config.toml").read_text()))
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
        global_before = (KIT / "config.toml").read_bytes()
        config.write_bytes(global_before)
        self.run_installer("--apply")
        self.assertEqual(policy.read_bytes(), b"# Existing notes\n\n" + (KIT / "AGENTS.md").read_bytes())
        self.assertEqual(config.read_bytes(), global_before)
        backup, = self.root.glob("milestone-backup-*")
        self.run_installer("--restore", str(backup), "--apply")
        self.assertEqual(policy.read_bytes(), before)
        self.assertEqual(config.read_bytes(), global_before)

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
