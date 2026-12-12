"""E12 acceptance through the real engine interfaces, not through isolated policy functions.

Each case drives the engine through `ai-dev run --simulate` (the CLI host with the pinned core) or
through `ReferenceHost` over the run state on disk. The engine, not the harness, counts calls and
pauses. The scripted stage results and every fixture are synthetic.
"""
from pathlib import Path
from unittest import mock
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
import engine
from reference_host import ReferenceHost
from runtime import TrustedContext, approval_payload, state_read, state_write
from simulator import Simulator
from support import Cli
from test_compositions import BRANCH, REV, gate, happy

VERSION = "2.0.0-dev"
ORCH = TrustedContext("orchestrator")
SCOPES = {role: ["question", "rules", "scope", "source_refs"] for role in ("analyst", "architect", "orchestrator")}
CRITICAL = dict(id="F1", severity="critical", status="open", late=False, level="should")
MUST = dict(id="F2", severity="medium", status="open", late=False, level="must", rule="API-1")
UNAPPROVED = "MUST exception lacks authenticated human approval: API-1"


class CliRunAcceptanceTest(unittest.TestCase):
    """`ai-dev run --simulate` against a Git fixture; the run state lives below AI_DEV_HOME."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        self.env = Cli().setup_home(self)
        self.env.publish(VERSION)
        self.env.trust(VERSION)
        self.cli("init", "--version", VERSION, "--source", self.env.source)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")

    def cli(self, *args, code=0):
        got, out, err = self.env.run_cli(*args, "--root", str(self.root))
        self.assertEqual(got, code, out + err)
        return json.loads(out) if code == 0 else err

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               *args], check=True, capture_output=True, text=True).stdout.strip()

    def script(self, data):
        path = self.env.base / "script.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    def simulate(self, workflow, data, code=0):
        return self.cli("run", workflow, "--simulate", self.script(data), code=code)

    def interrupted(self, workflow, missing):
        """A session that stops after some stages: the script has no result for `missing`."""
        data = happy()
        del data[missing]
        with self.assertRaisesRegex(LookupError, "no scripted result for stage " + missing):
            self.env.run_cli("run", workflow, "--simulate", self.script(data), "--root", str(self.root))

    def run_file(self):
        (runs,) = (self.env.home / "runs").iterdir()
        return runs / ".ai-dev-state" / "run.json"

    def digest(self):
        return hashlib.sha256(self.run_file().read_bytes()).hexdigest()

    def stored(self):
        return json.loads(self.run_file().read_text(encoding="utf-8"))

    def test_an_interrupted_run_resumes_from_its_checkpoint_without_repeating_done_stages(self):
        self.interrupted("implement-slice", "verify")
        state = self.stored()
        self.assertEqual({k: v["status"] for k, v in state["reports"].items()}, {"start": "done", "implement": "done"})
        self.assertEqual(state["agent_calls"], 2)
        resumed = self.simulate("implement-slice", happy())
        self.assertEqual(resumed["stages"], ["verify", "checkpoint"])
        state = self.stored()
        self.assertEqual(set(state["reports"]), {"start", "implement", "verify", "checkpoint"})
        self.assertEqual(state["agent_calls"], 4)

    def test_a_new_commit_makes_the_stored_run_stale(self):
        self.interrupted("delivery", "checkpoint")
        self.assertEqual(self.stored()["reports"]["check-evidence"]["status"], "done")
        before = self.digest()
        self.git("commit", "-q", "--allow-empty", "-m", "later")
        self.assertIn("does not match the trusted revision", self.simulate("delivery", happy(), code=2))
        self.assertEqual(self.digest(), before)

    def test_evidence_of_an_older_commit_does_not_authorize_delivery(self):
        old = self.git("rev-parse", "HEAD")
        self.git("commit", "-q", "--allow-empty", "-m", "later")
        cases = (("evidence does not describe the current revision", gate(revision=old)),
                 ("stale evidence", gate(policy_changes={"head": old})))
        self.blocked(cases)

    def test_unmet_criteria_critical_findings_and_unapproved_must_exceptions_block_delivery(self):
        # The CLI host supplies no approval key and no maintainers, so through the CLI every approval is
        # refused; a case with an approval here could not tell an authentic one from a forged one. The
        # authenticity cases run through ReferenceHost (HostAcceptanceTest).
        fail = "mandatory criterion lacks passing evidence: AC-1"
        cases = ((fail, gate(criteria=[dict(id="AC-1", status="fail", references=["t"])])),
                 (fail, gate(criteria=[dict(id="AC-1", status="pass", references=[])])),
                 (fail, gate(criteria=[])),
                 ("open critical finding: F1", gate(findings=[CRITICAL])),
                 ("open critical finding: F1", gate(findings=[{**CRITICAL, "late": True}])),
                 ("open MUST finding: F2", gate(findings=[MUST])),
                 (UNAPPROVED, gate(findings=[MUST], must_exceptions=["API-1"])))
        self.blocked(cases)

    def test_missing_evidence_does_not_authorize_delivery(self):
        cases = (("gate stages require trusted delivery facts", {}),  # no evidence entry for the gate
                 ("missing host-verified stage evidence", {**gate(), "trusted": {}}),  # the host verified none
                 ("missing host-verified stage evidence", {**gate(), "evidence": []}))  # the report names none
        self.refused_at("delivery", "check-evidence", cases)
        self.assertEqual(self.simulate("delivery", happy())["stages"], ["check-evidence", "checkpoint"])

    def test_the_review_gate_refuses_failing_evidence_and_passes_good_evidence(self):
        cases = (("open critical finding: F1", gate(findings=[CRITICAL])),
                 ("open MUST finding: F2", gate(findings=[MUST])),
                 ("evidence does not describe the current revision", gate(revision=REV[6])),
                 ("gate stages require trusted delivery facts", {}),
                 ("missing host-verified stage evidence", {**gate(), "trusted": {}}))
        self.refused_at("review-full", "full-gate", cases)
        self.assertEqual(set(self.stored()["reports"]), {"assess-security", "assess-change"})
        # Control: the same stored run with passing evidence passes the review gate.
        self.assertEqual(self.simulate("review-full", happy())["stages"], ["full-gate"])
        self.assertEqual(self.stored()["reports"]["full-gate"]["status"], "done")

    def refused_at(self, workflow, stage, cases):
        """Every case is refused at `stage` of `workflow`, and a refusal leaves the stored run as it was."""
        for text, entry in cases:
            with self.subTest(text=text, entry=entry):
                before = self.digest() if self.run_file_exists() else None
                self.assertIn(text, self.simulate(workflow, {**happy(), stage: entry}, code=2))
                self.assertNotIn(stage, self.stored()["reports"])
                if before is not None:
                    self.assertEqual(self.digest(), before)

    def blocked(self, cases):
        """Every case is refused at the delivery gate and leaves the stored run as it was."""
        for text, entry in cases:
            with self.subTest(text=text, evidence=entry["gate"]["evidence"]):
                before = self.digest() if self.run_file_exists() else None
                error = self.simulate("delivery", {**happy(), "check-evidence": entry}, code=2)
                self.assertIn("delivery", error)
                self.assertIn(text, error)
                state = self.stored()
                self.assertEqual(state["reports"], {})
                self.assertNotIn("agent_calls", state)
                if before is not None:
                    self.assertEqual(self.digest(), before)
        # Control: the same stored run with passing evidence is delivered.
        self.assertEqual(self.simulate("delivery", happy())["stages"], ["check-evidence", "checkpoint"])

    def run_file_exists(self):
        runs = self.env.home / "runs"
        return runs.exists() and self.run_file().exists()


class HostAcceptanceTest(unittest.TestCase):
    """`ReferenceHost` over a state folder outside the project, as the CLI host uses it."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.state, self.project = base / "state", base / "project"
        self.state.mkdir()
        self.project.mkdir()

    def host(self, revision):
        return ReferenceHost(self.state, self.project, revision)

    def test_call_limits_and_fix_rounds_persist_across_processes(self):
        # Process 1 (DA-023): the engine counts each accepted stage and pauses at a boundary.
        host = self.host(REV[0])
        host.begin_composition("run-1", BRANCH, "feature")
        script = {**happy(), "full-gate": {"status": "blocked", "evidence": [], "next_action": "fix"}}
        for _ in ("mediate", "plan", "implement-slice"):
            Simulator(host, script, SCOPES).run()
            host.advance_workflow(ORCH)
        Simulator(host, script, SCOPES).run()  # review-full: the gate is blocked
        fixed = self.host(REV[1])
        fixed.start_fix_round(ORCH, "review")
        Simulator(fixed, happy(), SCOPES).run()  # review-delta
        fixed.advance_workflow(ORCH)
        # Process 2: a fresh interpreter reads only the stored state.
        code = """
import json, sys
sys.path.insert(0, sys.argv[1])
from reference_host import ReferenceHost
from runtime import TrustedContext
host = ReferenceHost(sys.argv[2], sys.argv[3], sys.argv[4])
state = host.run_state()
seen = {k: state.get(k) for k in ("workflow", "paused", "agent_calls", "fix_rounds")}
try:
    host.requests({}, {})
    seen["held"] = None
except ValueError as error:
    seen["held"] = str(error)
host.resume_session(TrustedContext("orchestrator"))
state = host.run_state()
seen["resumed"] = {k: state.get(k) for k in ("paused", "agent_calls", "fix_rounds")}
seen["open"] = [r["id"] for r in host.requests({}, {})]
print(json.dumps(seen))
"""
        run = subprocess.run([sys.executable, "-I", "-c", code, str(ROOT / "core/scripts"), str(self.state),
                              str(self.project), REV[1]], capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        seen = json.loads(run.stdout)
        self.assertEqual((seen["workflow"], seen["agent_calls"], seen["fix_rounds"]), ("delivery", 19, {"review": 1}))
        self.assertIn("session call budget", seen["paused"])
        self.assertIn("run is paused", seen["held"])
        self.assertEqual(seen["resumed"], {"paused": None, "agent_calls": None, "fix_rounds": {"review": 1}})
        self.assertEqual(seen["open"], ["check-evidence"])

    def test_only_an_authentic_approval_for_the_current_revision_releases_a_must_exception(self):
        key = b"k" * 32
        host = self.host(REV[0])
        host.begin(engine.workflow_state("run-1", BRANCH, REV[0], "delivery"))
        (stage,) = [s for s in engine.load_workflow("delivery")["stages"] if s["id"] == "check-evidence"]
        report = dict(revision=REV[0], status="done", evidence=list(stage["evidence"]), next_action="continue")

        def approval(**changes):
            value = {**dict(rule="API-1", decision="DA-900", maintainer="maintainer", repository="owner/project",
                            revision=REV[0], reason="synthetic exception"), **changes}
            return {**value, "signature": hmac.new(key, approval_payload(value), hashlib.sha256).hexdigest()}

        def complete(*approvals, approval_key=key, maintainers=("maintainer",), exceptions=("API-1",)):
            context = json.loads(json.dumps(gate(findings=[MUST], must_exceptions=list(exceptions),
                                                 approvals=list(approvals))["gate"])
                                 .replace("@revision", REV[0]).replace("@branch", BRANCH))
            return host.complete("check-evidence", ORCH, report, trusted_evidence=dict.fromkeys(stage["evidence"], True),
                                 gate_context={**context, "approval_key": approval_key,
                                               "maintainers": list(maintainers)})

        forged = {**approval(), "signature": "0" * 64}
        cases = [((), {}), ((approval(revision=REV[1]),), {}), ((approval(rule="API-2"),), {}),
                 ((approval(maintainer="someone"),), {}), ((forged,), {}),
                 ((approval(),), {"approval_key": key.decode()}),  # a key read from JSON is text
                 ((approval(),), {"approval_key": None}), ((approval(),), {"maintainers": ()})]
        for approvals, changes in cases:
            with self.subTest(approvals=approvals, changes=changes):
                before = state_read(self.state, "run")[1]
                with self.assertRaisesRegex(ValueError, UNAPPROVED):
                    complete(*approvals, **changes)
                self.assertEqual(state_read(self.state, "run")[1], before)
        # The exception is exact: an authentic approval of an exception for another rule leaves API-1 open.
        before = state_read(self.state, "run")[1]
        with self.assertRaisesRegex(ValueError, "open MUST finding: F2"):
            complete(approval(rule="API-2"), exceptions=("API-2",))
        self.assertEqual(state_read(self.state, "run")[1], before)
        complete(approval())  # control: the authentic approval releases the exception
        self.assertEqual(host.run_state()["reports"]["check-evidence"]["status"], "done")

    def unchanged(self, call, error, text):
        """`call` is refused with `error` matching `text`, and the stored run stays as it was."""
        before = state_read(self.state, "run")[1]
        with self.assertRaisesRegex(error, text):
            call()
        self.assertEqual(state_read(self.state, "run")[1], before)

    def test_after_a_restart_the_host_reopens_only_an_incomplete_stage_of_its_revision(self):
        """Resume after a restart: each step uses a new `ReferenceHost` on the same state folder."""
        self.host(REV[0]).begin_composition("run-1", BRANCH, "code-review")
        blocked = {"status": "blocked", "evidence": [], "next_action": "fix"}
        Simulator(self.host(REV[0]), {**happy(), "full-gate": blocked}, SCOPES).run()
        for call, error, text in (
                (lambda: self.host(REV[0]).resume_stage("assess-change", ORCH), PermissionError, "incomplete stage"),
                (lambda: self.host(REV[0]).resume_stage("full-gate", TrustedContext("reviewer")), PermissionError,
                 "orchestrator"),
                (lambda: self.host(REV[1]).resume_stage("full-gate", ORCH), ValueError,
                 "does not match the trusted revision")):
            with self.subTest(text=text):
                self.unchanged(call, error, text)
        self.host(REV[0]).resume_stage("full-gate", ORCH)
        state = Simulator(self.host(REV[0]), happy(), SCOPES).run_composition(ORCH)
        self.assertTrue(state["completed"])
        self.assertEqual(state["reports"]["full-gate"]["status"], "done")

    def test_a_run_blocked_by_an_exhausted_fix_budget_refuses_every_resume_after_a_restart(self):
        self.host(REV[0]).begin_composition("run-1", BRANCH, "code-review")
        blocked = {"status": "blocked", "evidence": [], "next_action": "fix"}
        Simulator(self.host(REV[0]), {**happy(), "full-gate": blocked}, SCOPES).run_composition(ORCH)
        for number in (1, 2):
            self.host(REV[number]).start_fix_round(ORCH, "review")
            Simulator(self.host(REV[number]), {**happy(), "delta-gate": blocked}, SCOPES).run_composition(ORCH)
        with self.assertRaisesRegex(ValueError, "review fix rounds are exhausted"):
            self.host(REV[3]).start_fix_round(ORCH, "review")
        restarted = self.host(REV[2])  # the blocked run keeps the revision of its last round
        self.assertIn("review fix rounds are exhausted", restarted.run_state()["blocker"])
        for name, call in (("reopen the stage", lambda: restarted.resume_stage("delta-gate", ORCH)),
                           ("new session", lambda: restarted.resume_session(ORCH)),
                           ("advance", lambda: restarted.advance_workflow(ORCH)),
                           ("CI round", lambda: self.host(REV[3]).start_fix_round(ORCH, "ci"))):
            with self.subTest(name=name):
                self.unchanged(call, ValueError, "run is blocked")


GH_STUB = "#!/bin/sh\n[ -f \"$(dirname \"$0\")/authenticated\" ] && echo 'synthetic stub: logged in' && exit 0\nexit 1\n"
GH_STUB_CMD = ('@echo off\r\nif exist "%~dp0authenticated" (echo synthetic stub: logged in& exit /b 0)\r\n'
               "exit /b 1\r\n")
DATE = "2026-12-12"
PUSH_CI = ["on: push\n"]
FLAKY = dict(conclusion="failure", failure_summary="runner lost network")


def red(revision):
    return dict(conclusion="failure", head_sha=revision, failure_summary="assertion failed in test_export")


class HostStartTest(unittest.TestCase):
    """`ReferenceHost.begin_run`, `begin_task_run` and `ci_result`: the host start path (DA-025, DA-026, DA-027).

    The project is a synthetic Git repository with a GitHub-shaped `origin` URL and epics below
    `docs/epics/`. A synthetic `gh` stub on PATH stands for the GitHub CLI: it answers `gh auth
    status` from a marker file. The stub is not evidence of a real GitHub login. Nothing is installed.
    """

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.state, self.project, self.stub = base / "state", base / "project", base / "bin"
        for folder in (self.state, self.project, self.stub):
            folder.mkdir()
        (self.stub / "gh").write_text(GH_STUB, encoding="utf-8", newline="\n")
        (self.stub / "gh").chmod(0o755)
        (self.stub / "gh.cmd").write_text(GH_STUB_CMD, encoding="utf-8", newline="")
        (self.stub / "authenticated").write_text("", encoding="utf-8")
        path = mock.patch.dict(os.environ, {"PATH": str(self.stub) + os.pathsep + os.environ.get("PATH", "")})
        path.start()
        self.addCleanup(path.stop)
        epics = self.project / "docs" / "epics"
        for state, slug, text in (
                ("done", "zero", "# Zero\n\n- [x] done\n"),
                ("backlog", "two", "# Two\nDepends on: one\n\n- [ ] export\n"),
                ("backlog", "one", "# One\nDepends on: zero\n\n- [ ] import\n- [x] model\n")):
            (epics / state).mkdir(parents=True, exist_ok=True)
            (epics / state / (slug + ".md")).write_text(text, encoding="utf-8", newline="\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")
        self.git("remote", "add", "origin", "https://github.com/example/project.git")
        self.head = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.project), "-c", "user.name=t", "-c",
                               "user.email=t@example.invalid", "-c", "core.autocrlf=false", *args],
                              check=True, capture_output=True, text=True).stdout

    def host(self, revision=None):
        return ReferenceHost(self.state, self.project, revision or self.head)

    def start(self, **changes):
        return self.host().begin_run(ORCH, "run-1", **{**dict(
            date=DATE, default_branch="main", composition="feature", workflows=PUSH_CI), **changes})

    def stored(self):
        return state_read(self.state, "run")[1]

    def refused(self, start, text):
        before = self.stored()
        with self.assertRaisesRegex(ValueError, text):
            start()
        self.assertEqual(self.stored(), before)

    def test_a_run_starts_only_through_the_host_start_checks(self):
        self.refused(lambda: self.start(names=("missing",)), "no epic matches 'missing'")
        (self.project / "notes.txt").write_text("not committed", encoding="utf-8")
        self.refused(self.start, "working tree has changes")
        (self.project / "notes.txt").unlink()
        (self.stub / "authenticated").unlink()
        self.refused(self.start, "not authenticated")
        (self.stub / "authenticated").write_text("", encoding="utf-8")
        self.git("remote", "set-url", "origin", "https://example.invalid/project.git")
        self.refused(self.start, "no GitHub remote")
        self.git("remote", "remove", "origin")
        self.refused(self.start, "no GitHub remote")
        self.git("remote", "add", "origin", "git@github.com:example/project.git")
        with self.assertRaises(PermissionError):
            self.host().begin_run(TrustedContext("developer"), "run-1", date=DATE, default_branch="main",
                                  composition="feature", workflows=PUSH_CI)
        self.assertIsNone(self.stored())

        plan = self.start()
        self.assertEqual(plan, {"epics": ["one", "two"], "skipped": [], "nothing_pending": []})
        state = self.host().run_state()
        self.assertEqual((state["branch"], state["revision"], state["composition"], state["ci"]),
                         ("flow/2026-12-12", self.head, {"name": "feature", "index": 0},
                          {"mode": "push", "may_have_no_run": False}))
        self.refused(self.start, "a stored run is not complete")

        # A session that already made agent calls starts no run, unless the request says to run here.
        state_write(self.state, {**state, "agent_calls": 3, "completed": True}, self.stored(), "run")
        self.refused(self.start, "already carries agent calls")
        self.assertEqual(self.start(run_here=True)["epics"], ["one", "two"])
        self.assertNotIn("agent_calls", self.host().run_state())

    def test_the_clone_configuration_cannot_hide_an_untracked_file(self):
        self.git("config", "status.showUntrackedFiles", "no")
        (self.project / "notes.txt").write_text("not committed", encoding="utf-8")
        self.assertEqual(self.git("status", "--porcelain"), "")  # plain git status hides the file
        self.refused(self.start, "working tree has changes")

    def test_the_host_does_not_run_the_fsmonitor_program_of_the_clone(self):
        hook = self.stub.parent / "fsmonitor.sh"
        marker = self.stub.parent / "marker"
        hook.write_text('#!/bin/sh\necho ran > "$(dirname "$0")/marker"\nexit 1\n', encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        self.git("config", "core.fsmonitor", hook.as_posix())
        self.git("status", "--porcelain")  # control: plain git status runs the program
        if not marker.exists():
            self.skipTest("this Git does not run a core.fsmonitor program")
        marker.unlink()
        self.assertEqual(self.start()["epics"], ["one", "two"])
        self.assertFalse(marker.exists())

    def test_the_host_gives_git_no_git_variable_and_no_token(self):
        seen = []

        def record(argv, **options):
            seen.append((argv[1:], options["env"]))
            origin = "https://github.com/example/project.git\n" if "get-url" in argv else ""
            return subprocess.CompletedProcess(argv, 0, origin, "")

        planted = {"GIT_DIR": "elsewhere", "GIT_CONFIG_PARAMETERS": "'core.fsmonitor=x'", "GH_TOKEN": "synthetic"}
        with mock.patch.dict(os.environ, planted), mock.patch("reference_host.subprocess.run", record):
            self.start()
        git = [env for argv, env in seen if argv[:2] == ["-c", "core.fsmonitor=false"]]
        gh = [env for argv, env in seen if argv[:2] == ["auth", "status"]]
        self.assertEqual((len(git), len(gh)), (2, 1))
        for env in git + gh:
            self.assertFalse({"GIT_DIR", "GIT_CONFIG_PARAMETERS"} & set(env))
            self.assertIn("PATH", env)
        self.assertNotIn("GH_TOKEN", git[0])
        self.assertEqual(gh[0]["GH_TOKEN"], "synthetic")
        with self.assertRaisesRegex(ValueError, "only with -c core.fsmonitor=false"):
            self.host()._host_command(["git", "status", "--porcelain"])

    def test_a_task_run_starts_through_the_host(self):
        start = lambda task: self.host().begin_task_run(ORCH, "run-1", task=task, date=DATE,
                                                       default_branch="main", workflows=PUSH_CI)
        self.refused(lambda: start("  "), "needs the task text")
        (self.project / "notes.txt").write_text("not committed", encoding="utf-8")
        self.refused(lambda: start("Export the orders as CSV"), "working tree has changes")
        (self.project / "notes.txt").unlink()
        start("Export the orders as CSV")
        state = self.host().run_state()
        self.assertEqual((state["task"], state["composition"]["name"], state["branch"]),
                         ("Export the orders as CSV", "task", "flow/2026-12-12"))

    def delivered(self, revision=None):
        """A started feature run of the fixture, played to its delivery gate with scripted stages."""
        if revision is None:
            self.start()
        return Simulator(self.host(revision), happy(), SCOPES).run_composition(ORCH)

    def test_the_ci_result_of_the_run_revision_decides_through_the_host(self):
        self.assertTrue(self.delivered()["completed"])
        flaky = {**FLAKY, "head_sha": self.head}
        self.assertEqual(self.host().ci_result(ORCH, flaky)["action"], "rerun-failed")
        # A new host on the same state folder (a restart) reads the stored counter and decision.
        restarted = self.host()
        self.assertEqual((restarted.run_state()["ci_reruns"], restarted.run_state()["ci_decision"]["action"]),
                         (1, "rerun-failed"))
        self.assertEqual(restarted.ci_result(ORCH, flaky)["action"], "fix-round")
        self.assertEqual(self.host().run_state()["ci_decision"],
                         {"revision": self.head, "action": "fix-round",
                          "reason": "failure counts against the fix budget"})
        for number in (1, 2):
            self.host(REV[number]).start_fix_round(ORCH, "ci")
            state = self.host(REV[number]).run_state()
            self.assertNotIn("ci_decision", state)  # the round consumed the decision
            self.assertEqual(state["composition"]["detour"], "ci")
            self.assertTrue(self.delivered(REV[number])["completed"])
            self.assertEqual(self.host(REV[number]).ci_result(ORCH, red(REV[number]))["action"], "fix-round")
        self.assertEqual(self.host(REV[2]).run_state()["fix_rounds"], {"ci": 2})  # no review round counted
        with self.assertRaisesRegex(ValueError, "ci fix rounds are exhausted"):
            self.host(REV[3]).start_fix_round(ORCH, "ci")

    def test_a_simulated_ci_result_starts_no_ci_round_on_a_real_host(self):
        self.delivered()
        decision = Simulator(self.host(), {"ci": red("@revision")}, SCOPES).ci_result(ORCH)
        self.assertEqual((decision["action"], decision["simulated"]), ("fix-round", True))
        self.assertTrue(self.host().run_state()["ci_decision"]["simulated"])
        self.refused(lambda: self.host(REV[1]).start_fix_round(ORCH, "ci"), "simulated CI result is not CI evidence")
        # A real failed CI result for the same revision replaces the simulated decision and permits the round.
        self.assertEqual(self.host().ci_result(ORCH, red(self.head))["action"], "fix-round")
        self.assertNotIn("simulated", self.host().run_state()["ci_decision"])
        self.host(REV[1]).start_fix_round(ORCH, "ci")
        self.assertEqual(self.host(REV[1]).run_state()["fix_rounds"], {"ci": 1})

    def test_a_ci_round_needs_a_ci_fix_round_decision(self):
        self.delivered()
        fix = lambda: self.host(REV[1]).start_fix_round(ORCH, "ci")
        self.refused(fix, "needs a failed CI result")
        for run, action in ((None, "report"), ({**FLAKY, "head_sha": REV[5], "conclusion": "success"}, "report"),
                            (dict(conclusion="success", head_sha=self.head), "continue"),
                            ({**FLAKY, "head_sha": self.head}, "rerun-failed")):
            with self.subTest(run=run):
                decision = self.host().ci_result(ORCH, run)
                self.assertEqual(decision["action"], action)
                if action == "report":
                    self.assertIn("no run for this commit", decision["reason"])
                self.refused(fix, "needs a failed CI result")
        self.assertEqual(self.host().ci_result(ORCH, red(self.head))["action"], "fix-round")
        fix()
        self.assertTrue(self.delivered(REV[1])["completed"])
        # A red result of the older revision is stale for the corrected run: no CI round.
        self.assertEqual(self.host(REV[1]).ci_result(ORCH, red(self.head))["action"], "report")
        self.refused(lambda: self.host(REV[2]).start_fix_round(ORCH, "ci"), "needs a failed CI result")
        # A stored fix-round decision of an older revision does not permit a round for the current one.
        state = self.host(REV[1]).run_state()
        older = {"revision": self.head, "action": "fix-round", "reason": "failure counts against the fix budget"}
        state_write(self.state, {**state, "ci_decision": older}, self.stored(), "run")
        self.refused(lambda: self.host(REV[2]).start_fix_round(ORCH, "ci"), "needs a failed CI result")
        # A round consumes the decision: a second round needs a new failed CI result.
        self.assertEqual(self.host(REV[1]).ci_result(ORCH, red(REV[1]))["action"], "fix-round")
        self.host(REV[2]).start_fix_round(ORCH, "ci")
        self.assertNotIn("ci_decision", self.host(REV[2]).run_state())
        self.refused(lambda: self.host(REV[3]).start_fix_round(ORCH, "ci"), "needs a failed CI result")


if __name__ == "__main__":
    unittest.main()
