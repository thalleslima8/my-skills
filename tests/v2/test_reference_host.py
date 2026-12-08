import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
from engine import workflow_state
from reference_host import ReferenceHost
import runtime as rt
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

    def test_fix_rounds_survive_restart_and_exhaustion_blocks_the_run(self):
        actor = TrustedContext("orchestrator")
        revisions = [c * 40 for c in "cdef"]

        def host(revision):
            return ReferenceHost(self.state, self.repo, revision)

        def block_gate(revision):
            current = host(revision)
            stages = [("assess-security", "security"), ("assess-change", "reviewer")]
            if current.requests({}, {})[0]["id"] == "review-fix":
                stages = [("review-fix", "reviewer")]
            for stage, role in stages:
                evidence = [x for r in current.requests({}, {}) if r["id"] == stage
                            for x in r["expected"]]
                current.complete(stage, TrustedContext(role),
                                 dict(revision=revision, status="done", evidence=evidence,
                                      next_action="gate"),
                                 trusted_evidence=dict.fromkeys(evidence, True))
            gate = current.requests({}, {})[0]["id"]
            current.complete(gate, actor, dict(revision=revision, status="blocked", evidence=[],
                             next_action="fix"), trusted_evidence={})

        self.host.begin(workflow_state("run", "feature/change", revisions[0], "review-full"))
        with self.assertRaisesRegex(ValueError, "no gate result"):
            host(revisions[1]).start_fix_round(actor, "review")
        block_gate(revisions[0])
        with self.assertRaisesRegex(ValueError, "new revision"):
            host(revisions[0]).start_fix_round(actor, "review")
        with self.assertRaises(PermissionError):
            host(revisions[1]).start_fix_round(TrustedContext("developer"), "review")
        for revision in revisions[1:3]:
            host(revision).start_fix_round(actor, "review")
            block_gate(revision)
        with self.assertRaisesRegex(ValueError, "exhausted"):
            host(revisions[3]).start_fix_round(actor, "review")
        for call in (lambda: host(revisions[2]).requests({}, {}),
                     lambda: host(revisions[2]).resume_stage("delta-gate", actor),
                     lambda: host(revisions[3]).start_fix_round(actor, "ci")):
            with self.assertRaisesRegex(ValueError, "run is blocked"):
                call()
        with self.assertRaisesRegex(ValueError, "changed"):
            host(revisions[0]).begin(
                workflow_state("run", "feature/change", revisions[0], "review-full"))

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
            self.host.run_tests(TrustedContext("tester"), fixture, services=[])
        self.assertEqual(self.host.run_tests(TrustedContext("tester", (), True, True), fixture, services=[]),
                         "synthetic result")

    def test_tests_refuse_a_stale_local_service(self):
        calls = []

        def fixture():
            calls.append(1)
            return "synthetic result"
        tester = TrustedContext("tester", (), True, True)
        fresh = dict(name="backend", started_revision=REV, started_at="2026-01-02T10:00:00Z",
                     last_change_at="2026-01-02T09:00:00Z")
        self.assertEqual(self.host.run_tests(tester, fixture, services=[fresh]), "synthetic result")
        for stale in (dict(fresh, started_revision="d" * 40), dict(fresh, last_change_at="2026-01-02T11:00:00Z")):
            with self.subTest(service=stale), self.assertRaisesRegex(PermissionError, "restart it before testing"):
                self.host.run_tests(tester, fixture, services=[fresh, stale])
        self.assertEqual(calls, [1])
        # The host names its services explicitly; [] declares none. A malformed fact never runs the tests.
        with self.assertRaises(TypeError):
            self.host.run_tests(tester, fixture)
        for services in (None, (), "backend", [dict(fresh, port=8080)], [dict(fresh, started_at=" ")],
                         [{k: v for k, v in fresh.items() if k != "last_change_at"}]):
            with self.subTest(services=services), self.assertRaisesRegex(ValueError, "declare the long-running"):
                self.host.run_tests(tester, fixture, services=services)
        with self.assertRaisesRegex(PermissionError, "no valid start time"):
            self.host.run_tests(tester, fixture, services=[dict(fresh, started_at="2026-01-02T10:00:00")])
        self.assertEqual(calls, [1])
        with self.assertRaisesRegex(PermissionError, "operation denied"):
            rt.authorize(tester, "restart-service")


class HandleSupportTest(unittest.TestCase):
    def test_linux_must_not_fall_back_to_check_then_write(self):
        if sys.platform.startswith("linux"):
            self.assertTrue(rt.handle_relative_write_supported())
        self.assertIn(rt.handle_relative_write_supported(), (True, False))


@unittest.skipUnless(rt.handle_relative_write_supported(), "handle-relative writes need POSIX; Windows T5 stays OPEN")
class DirectorySwapTest(unittest.TestCase):
    """T5: a directory replaced by a link between the path check and the write."""

    def test_swapped_directory_is_not_followed(self):
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as base:
            base = Path(base)
            project, outside, state = base / "project", base / "outside", base / "state"
            for folder in (project, outside, state, project / "sub"):
                folder.mkdir()
            host = ReferenceHost(state, project, REV)
            actor = TrustedContext("developer", ("sub/file.txt",))
            real = rt.migration_safe_path

            def swap_after_check(root, relative):
                path = real(root, relative)
                (project / "sub").rmdir()
                os.symlink(outside, project / "sub")
                return path

            with mock.patch.object(rt, "migration_safe_path", swap_after_check):
                with self.assertRaises(OSError):
                    host.apply_text_proposal(actor, "sub/file.txt", None, "payload")
            self.assertEqual(list(outside.iterdir()), [])
            self.assertEqual([p.name for p in project.iterdir()], ["sub"])


class VcsGatewayTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        for name in ("state", "project"):
            (Path(t.name) / name).mkdir()
        self.host = ReferenceHost(Path(t.name) / "state", Path(t.name) / "project", REV)
        self.calls = []

    def execute(self, argv):
        self.calls.append(argv)
        return "ran"

    def test_refused_commands_never_reach_the_executor(self):
        actor = TrustedContext("orchestrator")
        for argv in (["git", "push", "--force"], ["git", "commit", "--no-verify"], ["gh", "pr", "merge", "1"]):
            with self.subTest(argv=argv), self.assertRaisesRegex(PermissionError, "refused"):
                self.host.run_vcs(actor, argv, self.execute)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.host.run_vcs(actor, ["git", "status", "--porcelain"], self.execute), "ran")
        self.assertEqual(self.calls, [["git", "status", "--porcelain"]])

    def test_only_the_orchestrator_may_run_them(self):
        for role in ("developer", "reviewer", "tester"):
            with self.subTest(role=role), self.assertRaises(PermissionError):
                self.host.run_vcs(TrustedContext(role), ["git", "status"], self.execute)
        self.assertEqual(self.calls, [])
