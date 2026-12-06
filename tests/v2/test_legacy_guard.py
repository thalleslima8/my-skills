from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class LegacyGuardTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.skill = self.root / "plugins/demo/SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_bytes(b"one\ntwo\n")
        self.lock = self.root / "evals/baseline/legacy-lock.json"
        self.lock.parent.mkdir(parents=True)
        self.lock.write_text(json.dumps({"files": {}, "approvals": []}))
        self.guard("approve", "--reason", "fixture", "--approved-by", "fixture")

    def guard(self, *args, exit_code=0):
        run = subprocess.run([sys.executable, str(ROOT / "scripts/legacy_guard.py"), *args,
                              "--root", str(self.root)], text=True, capture_output=True,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(run.returncode, exit_code, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def test_unintended_changes_fail(self):
        self.skill.write_bytes(b"changed\n")
        self.assertIn("modified", self.guard("check", exit_code=1))
        self.skill.unlink()
        self.assertIn("removed", self.guard("check", exit_code=1))
        self.skill.write_bytes(b"one\ntwo\n")
        (self.skill.parent / "extra.md").write_bytes(b"new")
        self.assertIn("added", self.guard("check", exit_code=1))

    def test_line_endings_alone_pass(self):
        self.skill.write_bytes(b"one\r\ntwo\r\n")
        self.guard("check")

    def test_maintenance_needs_a_recorded_approval(self):
        self.skill.write_bytes(b"fixed\n")
        self.guard("approve", exit_code=2)
        self.guard("check", exit_code=1)
        self.guard("approve", "--reason", "bug fix", "--approved-by", "maintainer")
        self.guard("check")
        self.assertEqual(json.loads(self.lock.read_text())["approvals"][-1]["reason"], "bug fix")
