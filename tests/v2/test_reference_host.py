import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
from engine import workflow_state
import reference_host
from reference_host import ReferenceHost
import runner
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
                self.host.run_vcs(actor, argv, self.execute, default_branch="main")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.host.run_vcs(actor, ["git", "status", "--porcelain"], self.execute, default_branch="main"), "ran")
        self.assertEqual(self.calls, [["git", "status", "--porcelain"]])

    def test_the_executor_gets_the_argv_that_was_checked(self):
        # Review F9 class: an argv that changes between two reads must not pass the check with one
        # value and reach the executor with another.
        class Shifting:
            reads = 0

            def __iter__(self):
                Shifting.reads += 1
                yield from (["git", "status"] if Shifting.reads == 1 else ["git", "merge", "x"])

        actor = TrustedContext("orchestrator")
        self.host.run_vcs(actor, Shifting(), self.execute, default_branch="main")
        self.assertEqual(self.calls, [["git", "status"]])
        self.host.run_vcs(actor, iter(["git", "status"]), self.execute, default_branch="main")
        self.assertEqual(self.calls[-1], ["git", "status"])
        for argv in (["./git", "push", "origin", "flow/2026-12-05"], ["/tmp/x/gh", "auth", "status"]):
            with self.subTest(argv=argv), self.assertRaisesRegex(PermissionError, "without a path"):
                self.host.run_vcs(actor, argv, self.execute, default_branch="main")
        self.assertEqual(len(self.calls), 2)

    def test_only_the_orchestrator_may_run_them(self):
        for role in ("developer", "reviewer", "tester"):
            with self.subTest(role=role), self.assertRaises(PermissionError):
                self.host.run_vcs(TrustedContext(role), ["git", "status"], self.execute, default_branch="main")
        self.assertEqual(self.calls, [])

    def test_merge_and_force_push_never_reach_the_executor_for_any_role(self):
        # The host is the only Git path of a run: native sessions get no Git tool (cli/launcher.py).
        for role in ("orchestrator", "developer", "integrator"):
            for argv in (["gh", "pr", "merge", "7", "--squash"], ["git", "push", "--force", "origin", "x"],
                         ["git", "push", "origin", "+flow/2026-01-01"]):
                with self.subTest(role=role, argv=argv), self.assertRaises(PermissionError):
                    self.host.run_vcs(TrustedContext(role), argv, self.execute, default_branch="main")
        self.assertEqual(self.calls, [])


    def test_global_options_and_an_unknown_default_branch_do_not_open_a_path(self):
        actor = TrustedContext("orchestrator")
        for argv in (["git", "-C", "x", "merge", "y"], ["git", "-c", "a=b", "push", "--force"],
                     ["git", "-C", ".", "push", "origin", "main"], ["gh", "-R", "o/r", "pr", "merge", "1"]):
            with self.subTest(argv=argv), self.assertRaisesRegex(PermissionError, "refused"):
                self.host.run_vcs(actor, argv, self.execute, default_branch="main")
        with self.assertRaises(TypeError):  # no silent `main`: the caller names the default branch
            self.host.run_vcs(actor, ["git", "status"], self.execute)
        with self.assertRaisesRegex(PermissionError, "default branch is unknown"):
            self.host.run_vcs(actor, ["git", "push", "origin", "master"], self.execute, default_branch=None)
        self.assertEqual(self.calls, [])
        self.host.run_vcs(actor, ["git", "push", "origin", "flow/2026-12-05"], self.execute, default_branch=None)
        self.assertEqual(self.calls, [["git", "push", "origin", "flow/2026-12-05"]])

    def test_the_allowlist_and_the_named_run_branch_apply_before_the_executor(self):
        actor = TrustedContext("orchestrator")
        for argv in (["git", "push"], ["git", "config", "core.hooksPath", "x"], ["git", "update-ref", "refs/heads/main", "x"],
                     ["GIT", "merge", "x"], ["gh", "alias", "set", "m", "pr merge"],
                     ["git", "push", "origin", "flow/2026-12-05"]):
            with self.subTest(argv=argv), self.assertRaisesRegex(PermissionError, "refused"):
                self.host.run_vcs(actor, argv, self.execute, default_branch="main", run_branch="flow/2026-12-05-2")
        self.assertEqual(self.calls, [])
        self.host.run_vcs(actor, ["git", "push", "-u", "origin", "flow/2026-12-05-2"], self.execute,
                          default_branch="main", run_branch="flow/2026-12-05-2")
        self.assertEqual(self.calls, [["git", "push", "-u", "origin", "flow/2026-12-05-2"]])


class OutputLimitHostTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        for name in ("state", "project"):
            (self.base / name).mkdir()
        self.host = ReferenceHost(self.base / "state", self.base / "project", REV)
        self.long = "\n".join("line %d" % n for n in range(500))

    def test_long_command_output_shows_the_last_lines_and_saves_the_whole_text_outside_the_project(self):
        shown = self.host.run_vcs(TrustedContext("orchestrator"), ["git", "log"], lambda _: self.long, default_branch="main")
        marker, *lines = shown.split("\n")
        self.assertEqual(lines, self.long.split("\n")[-100:])
        self.assertIn("400 lines", marker)
        saved = list((self.base / "state" / "output").iterdir())
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].read_text(encoding="utf-8"), self.long)
        self.assertIn(str(saved[0]), marker)
        self.assertEqual(list((self.base / "project").iterdir()), [])

    def test_short_output_is_unchanged_and_writes_no_file(self):
        result = {"exit_code": 0, "output": "ok"}
        self.assertIs(self.host.run_vcs(TrustedContext("orchestrator"), ["git", "status"], lambda _: result, default_branch="main"),
                      result)
        self.assertFalse((self.base / "state" / "output").exists())

    def test_a_host_parser_gets_every_line_with_whole(self):
        self.assertEqual(self.host.run_vcs(TrustedContext("orchestrator"), ["git", "log"],
                                           lambda _: self.long, default_branch="main", whole=True), self.long)
        self.assertFalse((self.base / "state" / "output").exists())

    def test_runner_results_keep_the_exit_code_and_mark_the_cut(self):
        tester = TrustedContext("tester", (), True, True)
        result = self.host.run_tests(tester, lambda: {"exit_code": 1, "output": self.long, "runner": "docker"},
                                     services=[])
        cut = result["cuts"]["output"]
        self.assertEqual((result["exit_code"], result["runner"], result["truncated"], cut["omitted_lines"]),
                         (1, "docker", True, 400))
        self.assertEqual(result["output"].split("\n")[1:], self.long.split("\n")[-100:])
        self.assertEqual(Path(cut["saved_to"]).read_text(encoding="utf-8"), self.long)
        self.assertTrue(Path(cut["saved_to"]).resolve().is_relative_to((self.base / "state").resolve()))

    def run_git(self, result):
        return self.host.run_vcs(TrustedContext("orchestrator"), ["git", "log"], lambda _: result,
                                 default_branch="main")

    def test_secrets_are_redacted_before_the_output_is_shown_or_saved(self):
        token = "ghp_" + "b" * 30
        long = "Authorization: Bearer " + "c" * 20 + "\n" + self.long + "\npassword=" + "d" * 12 + "\n" + token
        shown = self.run_git(long)
        (saved,) = (self.base / "state" / "output").iterdir()
        for text in (shown, saved.read_text(encoding="utf-8")):
            for secret in ("c" * 20, "d" * 12, token):
                self.assertNotIn(secret, text)
        self.assertIn("3 secret shapes redacted, best effort", shown.split("\n")[0])
        self.assertEqual(self.run_git("token=" + token), "token=[redacted]")  # short output too
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(saved.stat().st_mode), 0o600)

    def test_only_the_newest_logs_are_kept(self):
        for n in range(reference_host.OUTPUT_LOGS + 3):
            self.run_git(self.long + "\nrun %d" % n)
        logs = list((self.base / "state" / "output").iterdir())
        self.assertEqual(len(logs), reference_host.OUTPUT_LOGS)
        self.assertIn("run %d" % (reference_host.OUTPUT_LOGS + 2), "".join(p.read_text() for p in logs))

    def test_bytes_stdout_and_other_result_shapes_are_bounded_or_refused(self):
        shown = self.run_git(self.long.encode("utf-8"))
        self.assertEqual(shown.split("\n")[1:], self.long.split("\n")[-100:])
        result = self.run_git({"exit_code": 1, "stdout": self.long, "stderr": self.long.encode(), "files": ["a"]})
        self.assertEqual(set(result["cuts"]), {"stdout", "stderr"})
        for key in ("stdout", "stderr"):
            self.assertEqual(len(result[key].split("\n")), 101)
        self.assertEqual(result["files"], ["a"])
        for refused in ({"output": "ok", "lines": self.long.split("\n") * 10}, ["a", "b"], 7):
            with self.subTest(result=type(refused).__name__), self.assertRaises(ValueError):
                self.run_git(refused)

    def test_a_runner_cut_stays_visible_and_is_never_called_the_whole_output(self):
        tester = TrustedContext("tester", (), True, True)
        received = runner.captured(1, ("x" * 99 + "\n").encode() * 2_100)
        result = self.host.run_tests(tester, lambda: received, services=[])
        marker = result["output"].split("\n")[0]
        self.assertIn("the runner dropped the first 10000 bytes", marker)
        self.assertIn("saved the output it received", marker)
        self.assertNotIn("whole", marker)
        cut = result["cuts"]["output"]
        self.assertEqual((cut["runner_dropped_bytes"], cut["omitted_bytes"] > 10_000), (10_000, True))

    def test_a_linked_output_folder_is_refused(self):
        target = self.base / "elsewhere"
        target.mkdir()
        try:
            (self.base / "state" / "output").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("no symbolic link privilege")
        with self.assertRaisesRegex(ValueError, "symbolic"):
            self.host.run_vcs(TrustedContext("orchestrator"), ["git", "log"], lambda _: self.long, default_branch="main")
        self.assertEqual(list(target.iterdir()), [])
