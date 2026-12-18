"""Valid, current and compared assessments in /v2-spec (F-01 to F-03, F-05)."""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_delivery as delivery
import test_native_workflow as native

SPEC = "specs/001-greeting/spec.md"
NOTICE = "The subagent ended without delivering a report through SubagentHandback, so no report was delivered."


def block(value):
    return "Assessment.\n\n```json\n" + json.dumps(value) + "\n```"


class ValidityTest(delivery.DeliveryCase):
    def test_reports_that_are_not_assessments_are_refused_with_a_reason(self):
        self.spec_run()
        self.stop("architect")
        cases = {"missing": None, "blank": "  \n", "prose": "Looks fine.", "notice": NOTICE,
                 "bad json": "```json\n{\"assessment\": \n```",
                 "no items": block({"assessment": {"outcome": "findings", "items": []}}),
                 "blank item": block({"assessment": {"outcome": "findings", "items": ["  "]}}),
                 "no reason": block({"assessment": {"outcome": "no-findings", "reason": " "}}),
                 "other outcome": block({"assessment": {"outcome": "ok"}})}
        for name, message in cases.items():
            with self.subTest(name=name):
                ids = self.launch("analyst", turn=name)
                self.stopped(ids, message)
                self.result(ids)
                self.assertIn("v2-analyst", self.needs())
                self.assertIn("v2-analyst", self.flow_refused("next"))
                self.assertEqual(self.state()["phase"], "assess")
        self.assertIn("assessment", self.needs())  # the reason names what is missing

    def test_a_justified_no_findings_result_is_valid(self):
        self.spec_run()
        for role in ("analyst", "architect"):
            self.stop(role, block({"assessment": {"outcome": "no-findings", "reason": "One constant."}}))
        self.assertEqual(self.flow("next")["phase"], "mediate")

    def test_two_completions_of_one_role_leave_the_other_required(self):
        self.spec_run()
        self.stop("analyst")
        self.stop("analyst")
        self.assertIn("v2-architect", self.flow_refused("next"))


if __name__ == "__main__":
    unittest.main()


class InputBindingTest(delivery.DeliveryCase):
    """REQ-003, REQ-011: evidence belongs to the inputs of its launch and is not lost silently."""

    def edit_spec(self, old, new):
        path = self.root / SPEC
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")

    def spec_run(self):
        super().spec_run()
        self.write(SPEC, native.reduced_spec("001-greeting"))

    def history(self):
        return [row["event"] for row in self.state().get("history", [])]

    def assessed(self):
        self.spec_run()
        self.stop("analyst")
        self.stop("architect")

    def test_attach_after_both_assessments_counts_neither(self):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.typed("v2-spec", "Greet the caller")
        self.stop("analyst")
        self.stop("architect")
        self.flow("attach", "001-greeting")
        self.assertIn("v2-analyst", self.needs())
        self.assertIn("v2-architect", self.flow_refused("next"))
        self.assertEqual([p.name for p in (self.root / "specs").iterdir()], ["001-greeting"])

    def test_a_changed_baseline_invalidates_the_assessments(self):
        self.assessed()
        self.edit_spec("Status: Draft", "Status: Draft")
        self.assertNotIn("v2-analyst", self.needs())
        self.edit_spec("One function.", "Two functions.")
        self.assertIn("v2-analyst", self.flow_refused("next"))
        self.assertIn("changed", self.needs())

    def test_a_change_while_an_assessor_runs_rejects_its_report(self):
        self.spec_run()
        self.stop("architect")
        ids = self.launch("analyst", background=True)
        self.edit_spec("One function.", "Two functions.")
        self.hand_back(ids, native.assessment("about one function"))
        self.delivered(ids)
        self.assertIn("v2-analyst", self.flow_refused("next"))
        self.assertIn("rejected", self.history())
        self.assertNotIn("analyst", self.state().get("assessments", {}))

    def test_results_of_an_earlier_run_do_not_count(self):
        self.assessed()
        self.typed("v2-stop", "abort")
        self.typed("v2-spec", "Greet the caller")
        self.flow("attach", "001-greeting")
        self.assertIn("v2-analyst", self.flow_refused("next"))

    def test_an_invalid_later_report_keeps_the_accepted_one(self):
        self.assessed()
        before = self.state()["assessments"]["analyst"]["digest"]
        ids = self.launch("analyst", turn="p2")
        self.stopped(ids, "")
        self.result(ids)
        self.assertEqual(self.state()["assessments"]["analyst"]["digest"], before)
        self.assertIn("rejected", self.history())
        self.assertEqual(self.flow("next")["phase"], "mediate")

    def test_duplicate_events_change_nothing(self):
        self.spec_run()
        ids = self.launch("analyst", background=True)
        text = native.assessment()
        for _ in range(2):
            self.hand_back(ids, text)
            self.delivered(ids)
            self.flow("status")
            self.stopped(ids, None, mode="auto")
        first = self.state()
        self.stopped(ids, None, mode="auto")
        self.result(ids, status="async_launched")
        self.flow("status")
        self.assertEqual(self.state(), first)
        self.assertEqual([r["role"] for r in first["roles"]], ["analyst"])

    def test_a_replacement_is_recorded(self):
        self.assessed()
        self.stop("analyst", native.assessment("a second view"))
        self.assertIn("replaced", self.history())
        self.assertNotIn("a second view", json.dumps(self.state()["history"]))  # no report text

    def test_a_record_of_2_0_0_does_not_satisfy_a_gate(self):
        self.assessed()
        state = self.state()
        state["assessments"] = {r: {"agent_id": "old", "lines": [], "digest": "0" * 64}
                                for r in ("analyst", "architect")}
        state["phase"] = "mediate"
        (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
        self.assertIn("v2-analyst", self.flow_refused("next"))


class ReviewIntegrityTest(delivery.DeliveryCase):
    def change(self):
        self.write("src/greet.py", "def hello():\n    return 'hi'  # changed\n")

    def test_a_change_during_review_keeps_findings_and_no_approval(self):
        for role in ("reviewer", "security"):
            with self.subTest(role=role):
                self.review_run()
                if role == "security":
                    self.flow("select", "security", "handles input")
                ids = self.launch(role, background=True)
                self.change()
                report = native.review([native.finding("F-9")]) if role == "reviewer" else native.review(
                    [native.finding("S-9")])
                self.hand_back(ids, report)
                self.delivered(ids)
                self.assertIn("open", [f["status"] for f in json.loads(json.dumps(
                    self.flow("diff")["open_findings"]))])
                self.assertIn("v2-reviewer", self.flow_refused("next"))
                self.typed("v2-stop", "abort")

    def test_protected_findings_survive_later_reports(self):
        self.review_run()
        self.flow("select", "security", "handles input")
        self.stop("reviewer", native.review([native.finding("F-1", level="must", severity="high")]))
        self.stop("security", native.review([native.finding("S-1", level="should", severity="low")]))
        self.stop("reviewer", native.review([]))  # omits both
        self.stop("reviewer", native.review([native.finding("F-1", level="may", severity="low"),
                                             native.finding("S-1", level="may", severity="low")]))  # lowers
        self.stop("security", native.review([native.finding("F-1", level="advisory", severity="low",
                                                            status="closed")]))  # reuses the id
        rows = {f["id"]: f for f in self.state()["review"]["findings"]}
        self.assertEqual((rows["F-1"]["status"], rows["F-1"]["level"], rows["F-1"]["severity"]),
                         ("open", "must", "high"))
        self.assertEqual((rows["S-1"]["status"], rows["S-1"]["level"]), ("open", "should"))
        self.assertIn("lowering refused", self.history_text())
        # The reviewer still closes a finding with an explicit status.
        self.stop("reviewer", native.review([native.finding("F-1", status="closed")]))
        self.assertEqual(self.state()["review"]["findings"][0]["status"], "closed")

    def history_text(self):
        return json.dumps(self.state().get("history", []))

    def test_an_undelivered_security_result_blocks_the_review_gate(self):
        self.review_run()
        self.stop("reviewer", native.review())
        self.flow("select", "security", "handles input")
        ids = self.launch("security")
        self.hand_back(ids, native.review([native.finding("S-1")]))
        self.result(ids, handback="withheld")
        self.assertIn("v2-security", self.flow_refused("next"))
        again = self.launch("security", turn="p2")
        self.stopped(again, native.review([]))
        self.result(again)
        self.assertEqual(self.flow("next")["status"], "completed")

    def test_a_pending_security_invocation_blocks(self):
        self.review_run()
        self.stop("reviewer", native.review())
        self.flow("select", "security", "handles input")
        self.launch("security", background=True)
        self.assertIn("v2-security", self.flow_refused("next"))


class MediationTest(delivery.DeliveryCase):
    """F-02, REQ-004, REQ-007."""
    def spec_run(self):
        super().spec_run()
        self.write(SPEC, native.reduced_spec("001-greeting"))

    def mediate(self):
        self.spec_run()
        self.stop("analyst")
        self.stop("architect")
        self.assertEqual(self.flow("next")["phase"], "mediate")

    def comparison(self, *, result="consensus", decision="Keep one greeting.", reports=None, questions=None):
        value = {"version": 1, "reports": reports or self.flow("status")["assessments"],
                 "questions": questions if questions is not None else
                 [{"id": "Q1", "result": result, "decision": decision}]}
        self.write("specs/001-greeting/mediation.json", json.dumps(value))
        return "specs/001-greeting/mediation.json"

    def test_mediation_needs_a_linked_and_resolved_comparison(self):
        self.mediate()
        self.assertIn("compare", self.flow_refused("next"))
        for case in ({"result": "open"}, {"decision": " "}, {"questions": []},
                     {"reports": {"analyst": "0" * 12, "architect": "0" * 12}}):
            with self.subTest(case=case):
                self.flow_refused("compare", self.comparison(**case))
                self.assertIn("compare", self.flow_refused("next"))
        self.flow("compare", self.comparison(result="resolved"))
        state = self.flow("next")
        self.assertEqual((state["phase"], self.state()["counters"]["mediation"]), ("draft", 0))
        self.assertNotIn("approve", json.dumps(self.state().get("comparison")))

    def test_a_comparison_of_other_reports_no_longer_counts(self):
        self.mediate()
        self.flow("compare", self.comparison())
        self.flow("reassess")
        self.stop("analyst", native.assessment("another view"))
        self.stop("architect")
        self.flow("next")
        self.assertIn("compare", self.flow_refused("next"))
        self.flow("compare", self.comparison())
        state = self.state()
        state["assessments"]["analyst"]["digest"] = "f" * 64  # the named report was replaced
        (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
        self.assertIn("compare", self.flow_refused("next"))

    def test_the_orchestrator_may_run_compare_and_reassess(self):
        self.mediate()
        for action in ("compare specs/001-greeting/mediation.json", "reassess"):
            self.assertIsNone(self.tool("Bash", command="ai-dev flow " + action))
            self.assertIsNotNone(self.tool("Bash", role="v2-analyst", command="ai-dev flow " + action))

    def test_an_old_checkpoint_in_mediate_recovers_and_keeps_draft_and_counters(self):
        self.mediate()
        self.flow("round", "mediation")
        draft = (self.root / SPEC).read_bytes()
        state = self.state()
        state["assessments"] = {r: {"agent_id": "old", "lines": [], "digest": "0" * 64}
                                for r in ("analyst", "architect")}
        del state["tickets"]
        (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
        self.typed("v2-stop")
        self.typed("v2-resume")
        self.assertIn("reassess", self.flow_refused("next"))
        status = self.flow("reassess")
        self.assertEqual((status["phase"], self.state()["counters"]["mediation"]), ("assess", 1))
        self.assertEqual((self.root / SPEC).read_bytes(), draft)
        self.assertIn("v2-analyst", self.flow_refused("next"))

    def test_an_old_checkpoint_past_mediation_cannot_advance(self):
        for phase in ("draft", "approval"):
            with self.subTest(phase=phase):
                self.typed("v2-spec", "Greet the caller")
                if not self.state().get("spec_id"):
                    if (self.root / SPEC).exists():
                        self.flow("attach", "001-greeting")
                    else:
                        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
                self.write(SPEC, native.reduced_spec("001-greeting"))
                state = self.state()
                state["assessments"] = {r: {"agent_id": "old", "lines": [], "digest": "0" * 64}
                                        for r in ("analyst", "architect")}
                state["phase"] = phase
                (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
                self.assertIn("reassess", self.flow_refused("next"))
                self.assertEqual(self.flow("reassess")["phase"], "assess")
                self.typed("v2-stop", "abort")

    def test_drafting_after_mediation_keeps_the_records(self):
        self.mediate()
        self.flow("compare", self.comparison())
        self.flow("next")
        self.write(SPEC, native.reduced_spec("001-greeting", criterion="Given x, when y, then z."))
        self.assertEqual(self.flow("next")["phase"], "approval")

    def test_reassess_is_only_for_the_assessment_phases(self):
        self.typed("v2-task", native.REQUEST)
        self.assertIn("specification", self.flow_refused("reassess"))


class GuidanceTest(delivery.DeliveryCase):
    def test_an_unattached_run_names_creation_and_attachment(self):
        self.typed("v2-spec", "Greet the caller")
        status = self.flow("status")
        for text in (" | ".join(status["needs"]), status["next"], self.flow_refused("next")):
            self.assertIn("spec new", text)
            self.assertIn("flow attach", text)
