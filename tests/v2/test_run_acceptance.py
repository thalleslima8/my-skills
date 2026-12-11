"""E12 acceptance through the real engine interfaces, not through isolated policy functions.

Each case drives the engine through `ai-dev run --simulate` (the CLI host with the pinned core) or
through `ReferenceHost` over the run state on disk. The engine, not the harness, counts calls and
pauses. The scripted stage results and every fixture are synthetic.
"""
from pathlib import Path
import hashlib
import hmac
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
import engine
from reference_host import ReferenceHost
from runtime import TrustedContext, approval_payload, state_read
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

        def complete(*approvals, approval_key=key, maintainers=("maintainer",)):
            context = json.loads(json.dumps(gate(findings=[MUST], must_exceptions=["API-1"],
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
        complete(approval())  # control: the authentic approval releases the exception
        self.assertEqual(host.run_state()["reports"]["check-evidence"]["status"], "done")


if __name__ == "__main__":
    unittest.main()
