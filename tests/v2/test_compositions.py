from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import engine
import flowpolicy
from reference_host import ReferenceHost
from runtime import TrustedContext
from simulator import Simulator

REV = ["%x" % n * 40 for n in range(1, 8)]
ORCH = TrustedContext("orchestrator")
REQUIREMENTS = {"version": 1, "mandatory": ["AC-1"]}
TASK = "Export the orders as CSV"
DECISIONS = {"version": 1, "decisions": [
    dict(id="DA-001", kind="technical", settled_by="consensus",
         test_strategy=dict(tests="the export endpoint", contract="CSV columns", mocks="the clock",
                            prevents="a missing column")),
    dict(id="DA-002", kind="business", settled_by="user")]}


def evidence(**changes):
    value = dict(version=1, revision="@revision", criteria=[dict(id="AC-1", status="pass", references=["t"])],
                 findings=[], isolated_tests_verified=True, full_review_verified=True,
                 open_critical_decisions=[], must_exceptions=[], approvals=[])
    return {**value, **changes}


BRANCH = "flow/2026-12-06"


def red(revision):
    """A synthetic failed CI run of `revision` with a real (not infrastructure) failure."""
    return dict(conclusion="failure", head_sha=revision, failure_summary="assertion failed in test_export")


def policy(**changes):
    """Trusted facts about the working copy at the delivery gate."""
    facts = dict(branch="@branch", head="@revision", porcelain="", default_branch="main",
                 commit_message="feat(core): add the delivery", decisions=[], deviations=[],
                 pull_requests=[], complete=True, description=chr(10).join(flowpolicy.SECTIONS))
    return {**facts, **changes}


def gate(policy_changes=None, **changes):
    return {"gate": {"repository": "owner/project", "requirements": REQUIREMENTS,
                     "evidence": evidence(**changes), "policy": policy(**(policy_changes or {}))}}


def happy():
    """Scripted results for every stage of every permanent workflow."""
    script = {s["id"]: {} for name in ("mediate", "plan", "implement-slice", "review-full",
                                       "review-delta", "delivery")
              for s in engine.load_workflow(name)["stages"]}
    script["counter-round"] = {"trusted": {"counter-round-disposition": 0}}
    script["record-decision"] = {"trusted": {"decision-register": DECISIONS}}
    script["specify"] = {"trusted": {"acceptance-spec": REQUIREMENTS}}
    script["approve-readiness"] = {"trusted": {"readiness-record": True}}
    script["full-gate"] = gate()
    script["delta-gate"] = gate()
    script["check-evidence"] = gate()
    return script


class CompositionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        for name in ("state", "project"):
            (self.base / name).mkdir()
        self.scopes = {role: ["question", "rules", "scope", "source_refs"]
                       for role in ("analyst", "architect", "orchestrator")}

    def host(self, revision, simulated=False):
        return ReferenceHost(self.base / "state", self.base / "project", revision, simulated=simulated)

    def simulate(self, name, script, revision=REV[0], begin=True):
        host = self.host(revision)
        if begin:
            host.begin_composition("run-1", BRANCH, name, task=TASK if name == "task" else None)
        simulator = Simulator(host, script, self.scopes)
        return host, simulator, simulator.run_composition(ORCH)

    def test_compositions_name_only_permanent_workflows_and_end_in_a_gate(self):
        for name, sequence in engine.load_compositions().items():
            with self.subTest(name=name):
                self.assertTrue(sequence)
                for workflow in sequence:
                    engine.load_workflow(workflow)
                self.assertIn(sequence[-1], {"review-full", "delivery"})
        self.assertEqual(sorted(engine.load_compositions()),
                         ["bug-fix", "code-review", "feature", "pr-feedback", "task"])

    def test_feature_runs_every_workflow_in_order_with_independent_opinions(self):
        script = happy()
        host, simulator, state = self.simulate("feature", script)
        self.assertTrue(state["completed"])
        self.assertEqual(list(state["reports"]), ["check-evidence", "checkpoint"])
        analyst = json.dumps(simulator.seen["analyst-initial"])
        architect = json.dumps(simulator.seen["architect-initial"])
        self.assertNotIn("architect-initial-opinion", analyst)
        self.assertNotIn("analyst-initial-opinion", architect)
        self.assertEqual(simulator.seen["analyst-initial"]["prior"], {"frame": ["question"]})

    def test_other_compositions_complete(self):
        for name in ("bug-fix", "code-review", "pr-feedback", "task"):
            with self.subTest(name=name):
                (self.base / "state" / ".ai-dev-state" / "run.json").unlink(missing_ok=True)
                self.assertTrue(self.simulate(name, happy())[2]["completed"])

    def fresh(self):
        (self.base / "state" / ".ai-dev-state" / "run.json").unlink(missing_ok=True)

    def test_a_task_run_needs_criteria_first_and_the_feature_gate(self):
        host = self.host(REV[0])
        host.begin_composition("run-1", BRANCH, "task", task=TASK)
        simulator = Simulator(host, happy(), self.scopes)
        state = simulator.run_composition(ORCH)
        self.assertTrue(state["completed"])
        self.assertEqual((state["requirements"], state["task"]), (REQUIREMENTS, TASK))
        self.assertEqual(simulator.seen["specify"]["context"], {"question": TASK})
        cases =[("acceptance criteria first", {"specify": {"trusted": {"acceptance-spec": True}}}),
                 ("acceptance criteria first",
                  {"specify": {"trusted": {"acceptance-spec": {"version": 1, "mandatory": []}}}}),
                 ("acceptance criteria the run recorded",
                  {"full-gate": {"gate": {**gate()["gate"], "requirements": {"version": 1, "mandatory": ["AC-9"]}}}}),
                 ("open MUST finding", {"full-gate": gate(findings=[dict(
                     id="F1", severity="medium", status="open", late=False, level="must", rule="API-1")])})]
        for text, change in cases:
            with self.subTest(text=text, change=change):
                self.fresh()
                with self.assertRaisesRegex(ValueError, text):
                    self.simulate("task", {**happy(), **change})

    def test_a_task_run_keeps_its_criteria_through_resume_and_fix_rounds(self):
        script = happy()
        script["specify"] = [{"status": "blocked", "evidence": [], "next_action": "ask"},
                             {"trusted": {"acceptance-spec": REQUIREMENTS}}]
        script["full-gate"] = {"status": "blocked", "evidence": [], "next_action": "fix"}
        host, simulator, state = self.simulate("task", script)
        self.assertEqual((state["workflow"], state["reports"]["specify"]["status"]), ("plan", "blocked"))
        self.assertNotIn("requirements", state)
        with self.assertRaisesRegex(ValueError, "not complete"):
            host.advance_workflow(ORCH)
        restored = self.host(REV[0])  # a new process reads the stored run
        restored.resume_stage("specify", ORCH)
        state = Simulator(restored, script, self.scopes).run_composition(ORCH)
        self.assertEqual((state["workflow"], state["requirements"]), ("review-full", REQUIREMENTS))
        fixed = self.host(REV[1])
        fixed.start_fix_round(ORCH, "review")
        self.assertEqual(fixed.run_state()["requirements"], REQUIREMENTS)
        other = {"gate": {**gate()["gate"], "requirements": {"version": 1, "mandatory": ["AC-9"]}}}
        with self.assertRaisesRegex(ValueError, "acceptance criteria the run recorded"):
            Simulator(fixed, {**happy(), "delta-gate": other}, self.scopes).run_composition(ORCH)
        final = Simulator(fixed, happy(), self.scopes).run_composition(ORCH)
        self.assertTrue(final["completed"])
        self.assertEqual(final["requirements"], REQUIREMENTS)
        # CI fails after delivery: the CI round keeps the criteria, and its gates judge them again.
        self.assertEqual(fixed.ci_result(ORCH, red(REV[1]))["action"], "fix-round")
        ci = self.host(REV[2])
        ci.start_fix_round(ORCH, "ci")
        self.assertEqual((ci.run_state()["composition"]["detour"], ci.run_state()["requirements"]),
                         ("ci", REQUIREMENTS))
        self.assertNotIn("completed", ci.run_state())
        with self.assertRaisesRegex(ValueError, "acceptance criteria the run recorded"):
            Simulator(ci, {**happy(), "delta-gate": other}, self.scopes).run_composition(ORCH)
        with self.assertRaisesRegex(ValueError, "acceptance criteria the run recorded"):
            Simulator(ci, {**happy(), "check-evidence": other}, self.scopes).run_composition(ORCH)
        simulator = Simulator(ci, happy(), self.scopes)
        final = simulator.run_composition(ORCH)
        self.assertEqual(list(simulator.seen), ["check-evidence", "checkpoint"])
        self.assertTrue(final["completed"])
        self.assertEqual((final["requirements"], final["task"], final["fix_rounds"]),
                         (REQUIREMENTS, TASK, {"review": 1, "ci": 1}))

    def test_the_run_stores_criteria_in_the_shape_of_the_requirements_schema(self):
        # The schema validator has no reference between files, so run.json repeats requirements.json.
        schemas = ROOT / "core" / "schemas"
        stored = json.loads((schemas / "run.json").read_text())["properties"]["requirements"]
        requirements = json.loads((schemas / "requirements.json").read_text())
        self.assertEqual(stored, {k: v for k, v in requirements.items() if k != "$schema"})

    def test_blocked_stage_stops_the_composition_and_resume_continues_it(self):
        script = happy()
        script["implement"] = [{"status": "handoff", "evidence": [], "next_action": "continue"}, {}]
        host, simulator, state = self.simulate("feature", script)
        self.assertEqual((state["workflow"], state["reports"]["implement"]["status"]),
                         ("implement-slice", "handoff"))
        restored = self.host(REV[0])  # a new process reads the stored run
        restored.resume_stage("implement", TrustedContext("orchestrator"))
        state = Simulator(restored, script, self.scopes).run_composition(ORCH)
        self.assertTrue(state["completed"])

    def test_advance_needs_the_orchestrator_and_a_finished_workflow(self):
        host = self.host(REV[0])
        host.begin_composition("run-1", BRANCH, "feature")
        with self.assertRaisesRegex(ValueError, "not complete"):
            host.advance_workflow(ORCH)
        with self.assertRaises(PermissionError):
            host.advance_workflow(TrustedContext("developer"))

    def test_review_gate_blocks_then_one_fix_round_reaches_delivery(self):
        script = happy()
        script["full-gate"] = {"status": "blocked", "evidence": [], "next_action": "fix"}
        host, simulator, state = self.simulate("code-review", script)
        self.assertEqual(state["reports"]["full-gate"]["status"], "blocked")
        fixed = self.host(REV[1])
        fixed.start_fix_round(ORCH, "review")
        self.assertEqual(fixed.run_state()["fix_rounds"], {"review": 1})
        final = Simulator(fixed, happy(), self.scopes).run_composition(ORCH)
        self.assertTrue(final["completed"])
        self.assertEqual(final["fix_rounds"], {"review": 1})

    def test_ci_failure_runs_delta_review_and_the_delivery_gate_again(self):
        host, _, state = self.simulate("pr-feedback", happy())
        self.assertTrue(state["completed"])
        failed = self.host(REV[1], simulated=True)  # a scripted CI result permits a round only on a simulated host
        # CI fails after delivery: the stored delivery gate result and a failed CI result permit a CI round.
        stored = failed.run_state()
        self.assertEqual(stored["revision"], REV[0])
        with self.assertRaisesRegex(ValueError, "needs a failed CI result"):
            failed.start_fix_round(ORCH, "ci")
        decision = Simulator(host, {"ci": red("@revision")}, self.scopes).ci_result(ORCH)
        self.assertEqual((decision["action"], decision["simulated"]), ("fix-round", True))
        failed.start_fix_round(ORCH, "ci")
        state = failed.run_state()
        self.assertEqual((state["workflow"], state["composition"]["detour"]), ("review-delta", "ci"))
        final = Simulator(failed, happy(), self.scopes).run_composition(ORCH)
        self.assertTrue(final["completed"])
        self.assertEqual((final["revision"], final["fix_rounds"]), (REV[1], {"ci": 1}))

    def test_retry_budget_is_shared_across_workflows_and_exhaustion_blocks(self):
        script = happy()
        script["full-gate"] = {"status": "blocked", "evidence": [], "next_action": "fix"}
        self.simulate("code-review", script)
        for number in (1, 2):
            fixed = self.host(REV[number])
            fixed.start_fix_round(ORCH, "review")
            blocked = {"status": "blocked", "evidence": [], "next_action": "fix"}
            Simulator(fixed, {**happy(), "delta-gate": blocked}, self.scopes).run_composition(ORCH)
        with self.assertRaisesRegex(ValueError, "exhausted"):
            self.host(REV[3]).start_fix_round(ORCH, "review")
        self.assertIn("exhausted", self.host(REV[3]).run_state()["blocker"])

    def test_exception_without_a_signature_blocks_delivery(self):
        script = happy()
        finding = dict(id="F1", severity="medium", status="open", late=True, level="must", rule="API-1")
        script["full-gate"] = gate(findings=[finding])
        with self.assertRaisesRegex(ValueError, "open MUST finding"):
            self.simulate("code-review", script)


class ContractDocumentTest(unittest.TestCase):
    def test_implemented_contracts_name_real_compositions_and_tests(self):
        text = (ROOT / "docs/v2/workflow-contracts.md").read_text(encoding="utf-8")
        for sequence in engine.load_compositions().values():
            self.assertIn(", ".join(sequence), text)
        import re
        for method in re.findall(r"`test_compositions\.CompositionTest\.(\w+)`", text):
            self.assertTrue(hasattr(CompositionTest, method), method)
        self.assertIn("No ninth role", text)
        self.assertEqual(len(list((ROOT / "core/agents").glob("*.json"))), 8)


if __name__ == "__main__":
    unittest.main()
