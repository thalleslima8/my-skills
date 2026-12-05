import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
from engine import workflow_state
from reference_host import ReferenceHost
from runtime import TrustedContext

REV = "c" * 40


class ReferenceHostTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.state = Path(t.name) / "trusted"
        self.repo = Path(t.name) / "project"
        self.state.mkdir()
        self.repo.mkdir()
        self.host = ReferenceHost(self.state, self.repo, REV)

    def test_new_host_resumes_handoff_in_trusted_directory(self):
        actor = TrustedContext("orchestrator")
        self.host.begin(workflow_state("run", "feature/change", REV, "implement-slice"))
        self.host.complete("start", actor, dict(revision=REV, status="handoff", evidence=[],
                           next_action="continue"), trusted_evidence={})
        restored = ReferenceHost(self.state, self.repo, REV)
        self.assertEqual(restored.requests({}, {}), [])
        restored.resume_stage("start", actor)
        self.assertEqual(restored.requests({}, {})[0]["id"], "start")
        with self.assertRaises(ValueError):
            ReferenceHost(self.state, self.repo, "d" * 40).requests({}, {})

    def test_scoped_edit_respects_role_protected_path_and_digest(self):
        actor = TrustedContext("developer", ("test.txt", ".claude/agent.md"))
        payload = hashlib.sha256(b"hi").hexdigest()
        self.assertEqual(self.host.apply_text_proposal(actor, "test.txt", None, "hi"), payload)
        with self.assertRaises(ValueError):
            self.host.apply_text_proposal(actor, "test.txt", None, "changed")
        with self.assertRaises(PermissionError):
            self.host.apply_text_proposal(TrustedContext("reviewer"), "test.txt", payload, "no")
        with self.assertRaises(PermissionError):
            self.host.apply_text_proposal(actor, ".claude/agent.md", None, "no")
        self.assertEqual((self.repo / "test.txt").read_text(), "hi")

    def test_out_of_scope_and_case_variant_protected_paths_are_denied(self):
        variants = (".GIT/config", ".Claude/agent.md", ".git./config", ".git /config", ".ENV",
                    "GIT~1/config")
        actor = TrustedContext("developer", variants)
        for path in variants:
            with self.subTest(path=path), self.assertRaisesRegex(PermissionError, "protected"):
                self.host.apply_text_proposal(actor, path, None, "no")
        with self.assertRaisesRegex(PermissionError, "scope"):
            self.host.apply_text_proposal(actor, "other.txt", None, "no")
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_test_action_refuses_unverified_host_context(self):
        def fixture():
            return "synthetic result"
        with self.assertRaises(PermissionError):
            self.host.run_tests(TrustedContext("tester"), fixture)
        self.assertEqual(self.host.run_tests(TrustedContext("tester", (), True, True), fixture),
                         "synthetic result")
