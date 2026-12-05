from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class CliTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)

    def cmd(self, *args, exit_code=0):
        run = subprocess.run([sys.executable, str(ROOT / "ai-dev"), *args,
                              "--root", str(self.project)], text=True, capture_output=True,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(run.returncode, exit_code, run.stdout + run.stderr)
        return json.loads(run.stdout) if exit_code == 0 else run.stderr

    def snapshot(self):
        return {str(p.relative_to(self.project)): p.read_bytes()
                for p in self.project.rglob("*") if p.is_file()}

    def test_init_check_and_doctor(self):
        self.cmd("init")
        self.assertEqual(self.cmd("check")["managed_files"], 20)
        self.assertTrue(self.cmd("doctor")["installed"])

    def test_migrate_dry_run_and_apply_preserve_legacy(self):
        legacy = self.project / ".claude/commands/flow.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(b"old flow")
        (self.project / "AGENTS.md").write_bytes(b"project rule")
        before = self.snapshot()
        dry = self.cmd("migrate", "--dry-run")
        self.assertTrue(dry["changes"])
        self.assertEqual(self.snapshot(), before)
        self.cmd("migrate")
        self.assertTrue(all(self.snapshot()[p] == v for p, v in before.items()))
        self.cmd("rollback")
        for p, v in before.items():
            self.assertEqual(self.snapshot()[p], v)

    def test_adapter_add_rollback_and_check(self):
        self.cmd("init")
        self.cmd("adapter", "add", "github-copilot")
        self.assertEqual(self.cmd("check")["managed_files"], 28)
        self.cmd("rollback")
        self.assertEqual(self.cmd("check")["adapters"], ["claude-code"])

    def test_upgrade_preview_never_modifies_and_idempotent(self):
        self.cmd("init")
        before = self.snapshot()
        self.assertEqual(self.cmd("upgrade", "--dry-run")["changes"], [])
        self.assertEqual(self.cmd("upgrade")["changes"], [])
        self.assertEqual(self.snapshot(), before)

    def test_upgrade_after_managed_release_change(self):
        self.cmd("init")
        manifest = self.project / ".ai-dev/manifest.json"
        doc = json.loads(manifest.read_text())
        doc["release"] = "2.0.0-old"
        manifest.write_text(json.dumps(doc))
        before = self.snapshot()
        self.assertTrue(self.cmd("upgrade", "--dry-run")["changes"])
        self.assertEqual(self.snapshot(), before)
        self.cmd("upgrade")
        self.assertNotEqual(manifest.read_bytes(), before[".ai-dev/manifest.json"])
        self.cmd("rollback")
        self.assertEqual(manifest.read_bytes(), before[".ai-dev/manifest.json"])

    def test_refuses_collision_and_managed_drift(self):
        p = self.project / ".claude/agents/v2-reviewer.md"
        p.parent.mkdir(parents=True)
        p.write_text("unmanaged")
        self.assertIn("unmanaged", self.cmd("init", exit_code=2))
        p.unlink()
        self.cmd("init")
        p.write_text("changed")
        self.assertIn("changed", self.cmd("upgrade", exit_code=2))
        self.assertIn("changed file", self.cmd("rollback", exit_code=2))
        self.assertEqual(p.read_text(), "changed")

    def test_symlink_target_is_never_followed(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.project / ".claude").symlink_to(outside, target_is_directory=True)
            self.assertIn("symbolic", self.cmd("init", exit_code=2))
            self.assertEqual(list(Path(outside).iterdir()), [])
