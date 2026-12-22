"""Valid, current and compared assessments in /v2-spec (F-01 to F-03, F-05)."""
from pathlib import Path
import itertools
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


class InvocationGateTest(delivery.DeliveryCase):
    """R5, AC-028: an earlier report never stands in for an invocation that is pending or did not count."""
    ROLES = ("reviewer", "security")

    def ready(self, role):
        """A review run with accepted evidence of every role that the gate reads."""
        self.review_run()
        if role == "security":
            self.flow("select", "security", "handles input")
        self.stop("reviewer", native.review())
        if role == "security":
            self.stop("security", native.review())
        self.assertEqual(self.flow("status")["needs"], [])

    def clean(self):
        self.typed("v2-stop", "abort")

    def withhold(self, ids):
        self.hand_back(ids, native.review([native.finding("W-1")]))
        self.result(ids, handback="withheld")

    def accept(self, ids, report=None):
        self.hand_back(ids, report or native.review())
        self.sent_back(ids)

    def test_a_later_withheld_invocation_blocks_and_keeps_the_earlier_evidence(self):
        for role in self.ROLES:
            for turn in ("p1", "p2"):
                with self.subTest(role=role, turn=turn):
                    self.ready(role)
                    before = self.state()["review"]
                    self.withhold(self.launch(role, turn=turn))
                    self.assertIn("v2-" + role, self.needs())
                    self.assertIn("v2-" + role, self.flow_refused("next"))
                    self.assertEqual(self.state()["review"], before)  # kept for audit
                    self.assertIn("withheld", json.dumps(self.state()["history"]))
                    self.accept(self.launch(role, turn=turn))  # a retry after the rejection
                    self.assertEqual(self.flow("next")["status"], "completed")

    def test_every_launch_of_one_prompt_must_settle(self):
        for role in self.ROLES:
            with self.subTest(role=role):
                self.ready(role)
                first = self.launch(role, background=True, turn="p2")
                self.accept(self.launch(role, turn="p2"))
                self.assertIn("v2-" + role, self.needs())
                self.assertIn("v2-" + role, self.flow_refused("next"))
                self.hand_back(first, native.review())
                self.delivered(first)
                self.assertEqual(self.flow("next")["status"], "completed")

    def test_a_parallel_success_does_not_replace_a_rejected_launch(self):
        for role in self.ROLES:
            for order in ("rejected first", "accepted first"):
                with self.subTest(role=role, order=order):
                    self.ready(role)
                    first = self.launch(role, turn="p2")
                    second = self.launch(role, turn="p2")
                    if order == "rejected first":
                        self.withhold(first)
                        self.accept(second)
                    else:
                        self.accept(second)
                        self.withhold(first)
                    self.assertIn("v2-" + role, self.flow_refused("next"))
                    self.accept(self.launch(role, turn="p2"))
                    self.assertEqual(self.flow("next")["status"], "completed")

    def test_a_later_prompt_supersedes_and_a_late_superseded_report_approves_nothing(self):
        for role in self.ROLES:
            with self.subTest(role=role):
                self.ready(role)
                old = self.launch(role, background=True, turn="p2")
                self.hand_back(old, native.review([native.finding("L-1")]))  # sent, not yet confirmed
                self.accept(self.launch(role, turn="p3"))
                self.assertEqual(self.flow("status")["needs"], [])
                self.delivered(old)
                self.assertIn("L-1", self.flow("status")["open_findings"])  # its finding is kept
                self.clean()

    def test_a_delivery_gate_reads_the_invocations_too(self):
        self.to_review()
        self.stop("reviewer", native.review())
        self.assertEqual(self.flow("next")["phase"], "deliver")
        self.withhold(self.launch("reviewer", turn="p2"))
        self.assertIn("v2-reviewer", self.flow_refused("deliver"))
        self.assertIn("v2-reviewer", self.needs())


class FindingIdentityTest(delivery.DeliveryCase):
    """R6, AC-021: an ID stands for one rule at one location."""
    def setUp(self):
        super().setUp()
        self.review_run()
        self.flow("select", "security", "handles input")

    def row(self, name="F1", *, rule="R1", location="x.py:1", **kwargs):
        return {**native.finding(name, location=location, **kwargs), "rule": rule}

    def report(self, role, *rows):
        self.stop(role, native.review(list(rows)))

    def rows(self):
        return {f["id"]: (f["rule"], f["location"], f["status"], f["severity"], f["level"])
                for f in self.state()["review"]["findings"]}

    ORIGINAL = ("R1", "x.py:1", "open", "critical", "must")

    def test_the_closure_of_another_finding_with_the_same_id_closes_nothing(self):
        for role in ("security", "reviewer"):
            self.report(role, self.row(severity="critical"))
            for other in ({"rule": "R2", "location": "y.py:2"}, {"rule": "R2"}, {"location": "y.py:2"}):
                with self.subTest(raised_by=role, **other):
                    self.report("reviewer", self.row(status="closed", **other))
                    self.assertEqual(self.rows(), {"F1": self.ORIGINAL})
            self.assertIn("closure refused", json.dumps(self.state()["history"]))

    def test_a_reused_id_makes_a_second_finding(self):
        for first, second in (("security", "reviewer"), ("reviewer", "security"), ("reviewer", "reviewer"),
                              ("security", "security")):
            with self.subTest(first=first, second=second):
                state = self.state()
                state.pop("review", None)
                (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
                self.report(first, self.row(severity="critical"))
                reuse = self.row(rule="R2", location="y.py:2", level="may", severity="low")
                for _ in range(2):  # a repeated report does not add a third one
                    self.report(second, reuse)
                    self.assertEqual(self.rows(), {
                        "F1": self.ORIGINAL, f"F1-{second}": ("R2", "y.py:2", "open", "low", "may")})

    def test_the_original_is_not_lowered_and_its_origin_stays(self):
        self.report("security", self.row(severity="critical"))
        for role in ("reviewer", "security"):
            self.report(role, self.row(level="may", severity="low"))
        self.assertEqual(self.rows(), {"F1": self.ORIGINAL})
        self.assertEqual(self.state()["review"]["findings"][0]["raised_by"], "security")

    def test_the_reviewer_closes_the_original_by_its_full_identity(self):
        self.report("security", self.row(severity="critical"))
        self.report("reviewer", self.row(rule="R2", location="y.py:2"))
        self.report("security", self.row(status="closed"))  # not authorized
        self.assertEqual(self.rows()["F1"], self.ORIGINAL)
        self.report("reviewer", self.row(severity="critical", status="closed"))
        self.assertEqual(self.rows()["F1"][2], "closed")
        self.assertEqual(self.rows()["F1-reviewer"][2], "open")
        self.report("reviewer", self.row("F1-reviewer", rule="R2", location="y.py:2", status="closed"))
        self.assertEqual(self.rows()["F1-reviewer"][2], "closed")


class ParallelReviewTest(delivery.DeliveryCase):
    """AC-032: between parallel evaluations of one content the worst result stays, in any delivery order."""
    RANK = {"pass": 0, "missing": 1, "fail": 2}

    def answer(self, criteria=(), findings=()):
        rows = [{"id": name, "status": status, "reference": reference} for name, status, reference in criteria]
        return "Reviewed.\n\n```json\n" + json.dumps(
            {"review": {"findings": list(findings), "criteria": rows}}) + "\n```"

    def deliver_parallel(self, reports, order, *, turn="p1", roles=None):
        """Launch all first, then deliver in `order`: every launch overlaps every other one."""
        roles = roles or ["reviewer"] * len(reports)
        launched = [self.launch(role, turn=turn) for role in roles]
        for index in order:
            self.stopped(launched[index], reports[index])
            self.result(launched[index])

    def criterion(self, name="AC-001"):
        return self.state()["review"]["criteria"][name]["status"]

    def fresh(self):
        self.typed("v2-stop", "abort")
        (self.root / ".ai-dev-state/session.json").unlink()
        self.typed("v2-review", "main")

    def test_every_pair_and_order_keeps_the_worst_result(self):
        self.review_run()
        for first, second in itertools.product(self.RANK, repeat=2):
            for order in ((0, 1), (1, 0)):
                with self.subTest(first=first, second=second, order=order):
                    self.fresh()
                    self.deliver_parallel([self.answer([("AC-001", s, "src/greet.py:1")]) for s in (first, second)],
                                          order)
                    self.assertEqual(self.criterion(), max(first, second, key=self.RANK.get))

    def test_three_reviewers_in_every_order(self):
        self.review_run()
        reports = [self.answer([("AC-001", s, "src/greet.py:1")]) for s in ("pass", "fail", "missing")]
        for order in itertools.permutations(range(3)):
            with self.subTest(order=order):
                self.fresh()
                self.deliver_parallel(reports, order)
                self.assertEqual(self.criterion(), "fail")

    def test_each_criterion_is_combined_alone_and_an_omitted_one_is_not_erased(self):
        self.review_run()
        reports = [self.answer([("AC-001", "fail", "a"), ("AC-002", "pass", "a")]),
                   self.answer([("AC-002", "missing", "b")])]
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                self.fresh()
                self.deliver_parallel(reports, order)
                self.assertEqual((self.criterion("AC-001"), self.criterion("AC-002")), ("fail", "missing"))

    def test_a_pass_without_a_reference_is_weaker_than_a_pass_with_one(self):
        """The delivery gate reads it as missing."""
        self.review_run()
        reports = [self.answer([("AC-001", "pass", "")]), self.answer([("AC-001", "pass", "src/greet.py:1")])]
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                self.fresh()
                self.deliver_parallel(reports, order)
                self.assertEqual(self.state()["review"]["criteria"]["AC-001"]["reference"], "")

    def test_duplicate_rows_of_one_report_keep_the_worst(self):
        self.review_run()
        for rows in (("fail", "pass"), ("pass", "fail")):
            with self.subTest(rows=rows):
                self.fresh()
                self.stop("reviewer", self.answer([("AC-001", s, "a") for s in rows]))
                self.assertEqual(self.criterion(), "fail")

    def test_every_result_stays_in_the_history(self):
        self.review_run()
        self.deliver_parallel([self.answer([("AC-001", s, "a")]) for s in ("fail", "pass")], (0, 1))
        rows = [row["reason"] for row in self.state()["history"] if row["event"] == "criteria"]
        self.assertEqual(rows, ["AC-001=fail", "AC-001=pass"])

    def test_a_parallel_review_closes_nothing_that_another_one_keeps_open(self):
        self.review_run()
        reports = [self.answer(findings=[native.finding("F-1", level="should", severity=s, status=status)])
                   for s, status in (("high", "open"), ("low", "closed"))]
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                self.fresh()
                self.deliver_parallel(reports, order)
                row = self.state()["review"]["findings"][0]
                self.assertEqual((row["status"], row["severity"]), ("open", "high"))

    def test_parallel_reviews_do_not_lower_one_another(self):
        self.review_run()
        reports = [self.answer(findings=[native.finding("F-1", level=level, severity=severity)])
                   for level, severity in (("should", "low"), ("may", "high"))]
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                self.fresh()
                self.deliver_parallel(reports, order)
                row = self.state()["review"]["findings"][0]
                self.assertEqual((row["level"], row["severity"]), ("should", "high"))

    def test_the_second_delivery_does_not_make_a_finding_late(self):
        """Both reviews look at the same delta, so the order does not decide what blocks."""
        self.review_run()
        self.flow("select", "security", "handles input")
        reports = [self.answer(findings=[native.finding(name, level="should")]) for name in ("F-1", "F-2")]
        for round_, roles in enumerate((["reviewer", "reviewer"], ["reviewer", "security"])):
            for order in ((0, 1), (1, 0)):
                with self.subTest(roles=roles, order=order):
                    self.fresh()
                    self.flow("select", "security", "handles input")
                    self.stop("reviewer", self.answer())
                    self.stop("security", self.answer())
                    self.write("src/greet.py", f"def hello():\n    return 'hi'  # {round_}{order}\n")
                    self.deliver_parallel(reports, order, turn="p2", roles=roles)
                    self.assertEqual([f["late"] for f in self.state()["review"]["findings"]], [False, False])

    def test_a_review_of_corrected_content_resolves_the_failure(self):
        self.review_run()
        failed = [self.answer([("AC-001", s, "a")], [native.finding("F-1")] if s == "fail" else [])
                  for s in ("fail", "pass")]
        for turn in ("p1", "p2"):
            with self.subTest(turn=turn):
                self.fresh()
                self.deliver_parallel(failed, (0, 1))
                self.write("src/greet.py", f"def hello():\n    return 'hi'  # fixed {turn}\n")
                self.stop_in(turn, self.answer([("AC-001", "pass", "a")], [native.finding("F-1", status="closed")]))
                self.assertEqual(self.criterion(), "pass")
                self.assertEqual(self.state()["review"]["findings"][0]["status"], "closed")

    def test_a_review_launched_after_a_result_replaces_it(self):
        """It is not parallel: the orchestrator had the earlier result when it launched this one."""
        self.review_run()
        finding = native.finding("F-1", level="should", severity="low")
        self.stop("reviewer", self.answer([("AC-001", "missing", "a")], [finding]))
        self.stop("reviewer", self.answer([("AC-001", "pass", "a")], [{**finding, "status": "closed"}]))
        self.assertEqual(self.criterion(), "pass")
        self.assertEqual(self.state()["review"]["findings"][0]["status"], "closed")

    def test_a_mixed_chain_gives_one_result_in_both_orders(self):
        """C starts after A was recorded and while B still runs: C replaces A, never B."""
        self.review_run()
        for order in ("B then C", "C then B"):
            with self.subTest(order=order):
                self.fresh()
                first, second = self.launch("reviewer"), self.launch("reviewer")
                self.finish(first, self.answer([("AC-001", "fail", "a")], [native.finding("F-1", level="should")]))
                third = self.launch("reviewer")
                rows = {"B": (second, self.answer([("AC-001", "missing", "a")],
                                                  [native.finding("F-1", level="should", severity="medium")])),
                        "C": (third, self.answer([("AC-001", "pass", "a")],
                                                 [native.finding("F-1", level="may", severity="low",
                                                                 status="closed")]))}
                for name in order.split(" then "):
                    self.finish(*rows[name])
                finding = self.state()["review"]["findings"][0]
                self.assertEqual(self.criterion(), "missing")
                self.assertEqual((finding["status"], finding["level"], finding["severity"]),
                                 ("open", "should", "medium"))

    def finish(self, ids, message):
        self.stopped(ids, message)
        self.result(ids)

    def stop_in(self, turn, message):
        ids = self.launch("reviewer", turn=turn)
        self.stopped(ids, message)
        self.result(ids)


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
        self.assertEqual(self.flow("next")["phase"], "spec-review")  # spec 004: a reduced one needs no review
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
