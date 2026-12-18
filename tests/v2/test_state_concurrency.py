"""Concurrent hook and flow processes must not lose records of a run (REQ-010, AC-022)."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import ROOT, ai_dev

SCRIPTS = ROOT / "core/scripts"
ROLES = ("architect", "tester", "infra", "security")
CHILD = """
import sys, time
sys.path.insert(0, sys.argv[1])
import workflow
while time.time() < float(sys.argv[4]):
    pass
workflow.select(sys.argv[2], sys.argv[3], "need of " + sys.argv[3])
"""


class ConcurrentStateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.workflow, = ai_dev.pinned_modules(SCRIPTS, ("workflow",))
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)

    def test_simultaneous_writers_keep_every_record(self):
        self.workflow.start(self.root, "task", "a task", session_id="s1")
        for attempt in range(5):
            state, digest = self.workflow.load(self.root)
            self.workflow.save(self.root, {**state, "selected": {}}, digest)
            start = str(time.time() + 1.5)
            children = [subprocess.Popen([sys.executable, "-B", "-c", CHILD, str(SCRIPTS), str(self.root), role, start],
                                         stderr=subprocess.PIPE, text=True) for role in ROLES]
            errors = [child.communicate()[1] for child in children]
            self.assertEqual([child.returncode for child in children], [0] * len(ROLES), "".join(errors))
            self.assertEqual(sorted(self.workflow.load(self.root)[0]["selected"]), sorted(ROLES), attempt)

    def test_leftover_lock_of_a_dead_writer_does_not_block(self):
        self.workflow.start(self.root, "task", "a task", session_id="s1")
        (self.root / ".ai-dev-state/session.lock").write_text("")
        self.workflow.select(self.root, "infra", "a need")
        self.assertIn("infra", self.workflow.load(self.root)[0]["selected"])


if __name__ == "__main__":
    unittest.main()
