"""Fault injection for file replacement and partial rollback."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import transactions


class TransactionTests(unittest.TestCase):
    def test_rollback_continues_past_failed_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            paths = [root / name for name in ("first", "second", "third")]
            for path in paths:
                path.write_bytes(b"original")
            current = {p: transactions.snapshot(p) for p in paths}
            changes = {p: (b"installed", 0o600) for p in paths}
            replace = transactions.os.replace

            def fail_twice(source, destination):
                if destination == paths[2]:
                    raise OSError("install failure")
                if destination == paths[1] and Path(source).read_bytes() == b"original":
                    raise OSError("rollback failure")
                replace(source, destination)

            with patch("transactions.os.replace", fail_twice), patch("builtins.print") as output:
                with self.assertRaisesRegex(OSError, "install failure"):
                    transactions.execute(root, current, changes, apply=True, restore=False)
                self.assertIn("Rollback incomplete", str(output.call_args_list))
            self.assertEqual([p.read_bytes() for p in paths], [b"original", b"installed", b"original"])
            self.assertEqual({p for p in root.iterdir() if p.is_file()}, set(paths))
            backup, = root.glob("milestone-backup-*")
            _, remaining = transactions.plan_restore(backup, paths)
            self.assertEqual(remaining, {paths[1]: current[paths[1]]})
