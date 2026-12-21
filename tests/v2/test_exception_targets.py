"""C6-A (specification 009): the target of an exception command is resolved before it is recorded.

Native-contract evidence: hook events and the `ai-dev flow` CLI, with scripted role results.
No model runs here and no harness is driven.
"""
from pathlib import Path
import json
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_native_workflow import REQUEST, Project, finding, reduced_spec, review


class Exceptions(Project):
    def records(self):
        folder = self.env.home / "approvals"
        rows = []
        for path in folder.glob("*.json") if folder.is_dir() else ():
            rows += json.loads(path.read_text(encoding="utf-8"))
        return [row for row in rows if row["type"] == "exception"]

    def approve(self, text):
        return self.typed("v2-approve", "exception " + text)

    def assertRefused(self, answer, *words):
        self.assertEqual(answer.get("decision"), "block", answer)
        for word in words:
            self.assertIn(word, answer["reason"])

    def assertRecorded(self, answer):
        self.assertIn("approved an exception", answer["hookSpecificOutput"]["additionalContext"])

    def strip_targets(self):
        """Make the records look as a 2.0.1 record: no target types or contexts. Disposable home only."""
        for path in (self.env.home / "approvals").glob("*.json"):
            rows = json.loads(path.read_text(encoding="utf-8"))
            for row in rows:
                row.pop("targets", None)
            path.write_text(json.dumps(rows, indent=2, sort_keys=True), encoding="utf-8")

    def workflow(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "scripts"))
        import workflow
        return workflow

    def exceptions(self):
        return self.flow("status")["exceptions"]

    def failing(self, body="def hello():\n    return 'no'\n"):
        """A run with an unclassified test failure."""
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement(body)
        self.flow("next")
        self.assertFalse(self.flow("verify")["passed"])

    def triage(self, comments):
        self.write("specs/001-greeting/triage.json", json.dumps({"fix_request": comments}))
        self.flow("triage", "specs/001-greeting/triage.json")

    def feedback(self, comments):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting"))
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.commit("docs: spec")
        self.typed("v2-pr-feedback", "001-greeting")
        self.triage(comments)


def comment(name, rule, level="must", kind="contradicts-standard"):
    return {"id": name, "kind": kind, "rule": rule, "level": level}


class Edge19Reproduction(Exceptions):
    """EDGE-19: on 2.0.1 the command records an approval that no gate consumes."""

    def test_criterion_id_exception_is_refused_and_records_nothing(self):
        self.to_review()
        self.stop("reviewer", review(status="fail"))
        self.assertRefused(self.approve("AC-001 accepted by the user"), "AC-001", "criterion")
        self.assertEqual(self.records(), [])
        self.assertIn("AC-001", " ".join(self.flow("status")["needs"]))

    def test_unknown_rule_exception_is_refused_and_records_nothing(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.assertRefused(self.approve("NOPE-9 accepted"), "NOPE-9")
        self.assertEqual(self.records(), [])
        self.assertIn("open MUST finding", self.flow_refused("next"))


class Refusals(Exceptions):
    """AC-025: the target is resolved before anything is recorded."""

    def test_malformed_rule_tokens_are_refused(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        for rule in ("A" * 65, "REQ/001", "REQ-001;", "R\u00e9q-1", "REQ_001!"):
            self.assertRefused(self.approve(rule + " accepted"), "malformed")
        self.assertEqual(self.records(), [])

    def test_a_refusal_names_the_gate_and_the_eligible_rules_only(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        answer = self.approve("NOPE-9 accepted")
        self.assertRefused(answer, "nonexistent", "REQ-001", "delivery")
        self.assertNotIn("observed", answer["reason"])
        self.assertNotIn("fix it", answer["reason"])

    def test_a_rule_that_the_command_cannot_take_is_not_suggested(self):
        self.to_review()
        self.stop("reviewer", review([{**finding(), "rule": "REQ/001"}]))
        text = " ".join(self.flow("status")["needs"])
        self.assertNotIn("/v2-approve exception REQ/001", text)
        self.assertRefused(self.approve("REQ/001 accepted"), "malformed")
        self.assertNotIn("REQ/001", self.approve("NOPE-9 accepted")["reason"])

    def test_the_refusal_names_the_gate_that_blocks_not_the_gate_of_the_targets(self):
        self.failing()  # a failure is unclassified; no finding exists
        answer = self.approve("REQ-001 accepted")
        self.assertRefused(answer, "classification of the failed test run", "TEST-B")
        self.assertNotIn("delivery gate", answer["reason"])

    def test_the_refusal_names_every_blocked_gate(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.write("src/greet.py", "def hello():\n    return 'no'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.assertRefused(self.approve("NOPE-9 accepted"), "classification of the failed test run",
                           "delivery gate")

    def test_the_refusal_says_when_no_gate_waits_on_an_exception(self):
        self.to_review()
        self.stop("reviewer", review())
        self.assertRefused(self.approve("NOPE-9 accepted"), "none: no gate waits")

    def test_the_triage_gate_is_named_for_a_comment_rule(self):
        self.feedback([comment("c1", "STD-1")])
        self.assertRefused(self.approve("NOPE-9 accepted"), "comment triage", "STD-1")

    def test_a_comment_rule_that_the_command_cannot_take_is_not_suggested(self):
        self.feedback([comment("c1", "STD/1"), comment("c2", "STD-2")])
        text = " ".join(self.flow("status")["needs"])
        self.assertNotIn("/v2-approve exception STD/1", text)
        self.assertIn("cannot take this rule", text)
        self.assertIn("/v2-approve exception STD-2", text)
        self.assertNotIn("STD/1", self.approve("NOPE-9 accepted")["reason"])

    def test_a_refusal_with_no_eligible_target_says_so(self):
        self.to_review()
        self.stop("reviewer", review())
        self.assertRefused(self.approve("REQ-001 accepted"), "nonexistent", "no eligible")
        self.assertEqual(self.records(), [])

    def test_a_critical_only_rule_is_prohibited(self):
        self.to_review()
        self.stop("reviewer", review([finding(severity="critical")]))
        self.assertRefused(self.approve("REQ-001 accepted"), "prohibited", "critical")
        self.assertEqual(self.records(), [])
        self.assertIn("flow fix review", self.flow_refused("next"))

    def test_a_refusal_writes_no_attempt_and_no_state_change(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        before = self.state()
        self.approve("NOPE-9 accepted")
        self.assertEqual(self.state(), before)
        self.assertFalse((self.env.home / "approvals").exists() and self.records())

    def test_the_command_still_needs_a_reason_and_a_run(self):
        self.assertRefused(self.approve("REQ-001 accepted"), "no active run")
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.assertRefused(self.typed("v2-approve", "exception REQ-001"), "specification ID")

    def test_a_criterion_shares_the_rule_of_an_eligible_finding(self):
        """A criterion ID that equals an eligible rule does not block the eligible target."""
        self.to_review()
        self.stop("reviewer", review([{**finding(), "rule": "AC-001"}], status="pass"))
        self.assertRecorded(self.approve("AC-001 accepted"))
        self.assertEqual(self.exceptions()[0]["types"], ["must-finding"])


class Eligible(Exceptions):
    """AC-026: each existing consumer keeps its effect for its own context."""

    def test_must_finding_record_names_its_type_and_applies_to_the_content(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.assertRecorded(self.approve("REQ-001 accepted for the prototype"))
        row = self.exceptions()[0]
        self.assertEqual((row["rule"], row["types"], row["effect"]), ("REQ-001", ["must-finding"], "applies"))
        self.assertEqual(self.flow("next")["phase"], "deliver")

    def test_a_must_record_loses_its_effect_when_the_content_changes(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.approve("REQ-001 accepted")
        self.write("src/greet.py", "def hello():\n    return 'hi'\n\n# changed\n")
        self.assertIn("no effect", self.exceptions()[0]["effect"])
        self.assertIn("content changed", self.exceptions()[0]["effect"])
        self.assertIn("current content", self.flow_refused("next"))

    def test_a_closed_finding_leaves_a_record_without_effect(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.approve("REQ-001 accepted")
        self.stop("reviewer", review([finding(status="closed")]))
        self.assertIn("finding closed or absent", self.exceptions()[0]["effect"])

    def test_rule_shared_with_a_critical_finding_covers_only_the_noncritical_one(self):
        self.to_review()
        self.stop("reviewer", review([finding("F-1"), finding("F-2", severity="critical")]))
        self.assertRecorded(self.approve("REQ-001 accepted"))
        refusal = self.flow_refused("next")
        self.assertIn("F-2", refusal)
        self.assertIn("flow fix review", refusal)
        self.assertNotIn("F-1", refusal)
        self.assertNotEqual(self.flow("status").get("gate"), "open")

    def test_test_b_record_is_bound_to_its_failure_instance(self):
        self.failing()
        instance = self.state()["failure"]["instance"]
        self.assertRegex(instance, r"^[0-9a-f]{12}$")
        self.assertRecorded(self.approve("TEST-B the rule changed from hi to no"))
        row = self.exceptions()[0]
        self.assertEqual((row["rule"], row["types"], row["effect"]), ("TEST-B", ["test-b"], "applies"))
        self.flow("classify", "B", "the rule changed on purpose")
        self.assertEqual(self.state()["failure"]["classification"], "B")
        self.assertIn("failure classified or absent", self.exceptions()[0]["effect"])

    def test_a_new_failed_verify_invalidates_the_test_b_record(self):
        self.failing()
        first = self.state()["failure"]["instance"]
        self.approve("TEST-B the rule changed from hi to no")
        self.write("src/greet.py", "def hello():\n    return 'again'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.assertNotEqual(self.state()["failure"]["instance"], first)
        self.assertIn("later failure", self.exceptions()[0]["effect"])
        self.assertIn("/v2-approve", self.flow_refused("classify", "B", "the rule changed on purpose"))
        self.approve("TEST-B the rule changed again")
        self.flow("classify", "B", "the rule changed on purpose")

    def test_a_legacy_test_b_record_keeps_run_level_matching_and_gains_nothing(self):
        self.failing()
        self.approve("TEST-B the rule changed from hi to no")
        self.strip_targets()
        row = self.exceptions()[0]
        self.assertEqual((row["types"], row["effect"]), ("legacy, no target type", "applies"))
        self.write("src/greet.py", "def hello():\n    return 'again'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.flow("classify", "B", "the rule changed on purpose")  # run-level, as in 2.0.1

    def test_test_b_made_during_a_legacy_failure_without_an_instance_matches_by_run(self):
        self.failing()
        path = self.root / ".ai-dev-state/session.json"
        value = json.loads(path.read_text())
        del value["failure"]["instance"]  # a failure recorded by 2.0.1; disposable fixture
        path.write_text(json.dumps(value))
        self.assertRecorded(self.approve("TEST-B the rule changed from hi to no"))
        self.assertEqual(self.records()[0]["targets"], {"test-b": None})
        self.assertEqual(self.exceptions()[0]["effect"], "applies")
        self.write("src/greet.py", "def hello():\n    return 'again'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.assertEqual(self.exceptions()[0]["effect"], "applies")  # run-level, never bound later
        self.flow("classify", "B", "the rule changed on purpose")

    def test_a_legacy_record_does_not_cover_a_critical_finding_or_other_content(self):
        self.to_review()
        self.stop("reviewer", review([finding(), finding("F-2", severity="critical")]))
        self.approve("REQ-001 accepted")
        self.strip_targets()
        self.assertEqual(self.exceptions()[0]["effect"], "applies")
        self.assertIn("F-2", self.flow_refused("next"))
        self.write("src/greet.py", "def hello():\n    return 'hi'\n\n# changed\n")
        self.assertIn("content changed", self.exceptions()[0]["effect"])

    def test_triage_record_covers_its_comment_only(self):
        self.feedback([comment("c1", "STD-1"), comment("c2", "STD-2")])
        self.assertRefused(self.approve("STD-9 nobody asked"), "nonexistent", "STD-1", "STD-2")
        self.assertRecorded(self.approve("STD-1 the reviewer asked for it"))
        row = self.exceptions()[0]
        self.assertEqual((row["rule"], row["types"], row["effect"]), ("STD-1", ["triage-must"], "applies"))
        refusal = self.flow_refused("next")
        self.assertIn("STD-2", refusal)
        self.assertNotIn("comment c1", refusal)
        self.approve("STD-2 the reviewer asked for it too")
        self.assertEqual(self.flow("next")["phase"], "implement")

    def test_a_changed_comment_needs_a_new_triage_record(self):
        self.feedback([comment("c1", "STD-1")])
        self.approve("STD-1 the reviewer asked for it")
        self.triage([comment("c3", "STD-1")])
        self.assertIn("c3", self.flow_refused("next"))
        self.assertIn("comment absent or changed", self.exceptions()[0]["effect"])

    def test_a_legacy_triage_record_matches_by_rule(self):
        self.feedback([comment("c1", "STD-1")])
        self.approve("STD-1 the reviewer asked for it")
        self.strip_targets()
        self.triage([comment("c3", "STD-1")])
        self.assertEqual(self.flow("next")["phase"], "implement")

    def test_one_record_names_every_type_that_matches(self):
        self.feedback([comment("c1", "REQ-001")])
        self.assertRecorded(self.approve("REQ-001 accepted"))
        self.assertEqual(self.exceptions()[0]["types"], ["triage-must"])

    def test_one_record_covers_a_finding_and_a_failure_with_the_same_rule(self):
        self.to_review()
        self.stop("reviewer", review([{**finding(), "rule": "TEST-B"}]))
        self.write("src/greet.py", "def hello():\n    return 'no'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.assertRecorded(self.approve("TEST-B accepted"))
        self.assertEqual(self.exceptions()[0]["types"], ["must-finding", "test-b"])
        self.assertEqual(self.exceptions()[0]["effect"], "applies")

    def test_should_comments_and_other_kinds_are_not_eligible(self):
        self.feedback([comment("c1", "STD-1", level="should"), comment("c2", "STD-3", kind="change")])
        self.assertRefused(self.approve("STD-1 accepted"), "nonexistent")
        self.assertRefused(self.approve("STD-3 accepted"), "nonexistent")


class Status(Exceptions):
    def test_status_lists_only_the_records_of_the_active_run(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.approve("REQ-001 accepted")
        self.assertEqual(len(self.exceptions()), 1)
        self.typed("v2-stop", "abort")
        self.typed("v2-task", REQUEST)
        self.assertEqual(self.flow("status")["exceptions"], [])


class CriterionDiagnostics(Exceptions):
    """AC-033: a criterion blocker names its state and the evidence it needs."""

    def needs(self):
        return " | ".join(self.flow("status")["needs"])

    def assertNoExceptionAdvice(self, text):
        self.assertNotIn("/v2-approve exception", text)
        self.assertNotIn("launch v2-reviewer again", text)

    def test_failed_criterion(self):
        self.to_review()
        self.stop("reviewer", review(status="fail"))
        text = self.needs()
        self.assertIn("AC-001", text)
        self.assertIn("fails", text)
        self.assertIn("fix the product", text)
        self.assertNoExceptionAdvice(text)
        self.assertNoExceptionAdvice(self.flow_refused("next"))

    def test_missing_criterion_names_each_cause(self):
        self.to_review()
        self.stop("reviewer", review(status="pass"))
        self.write("src/greet.py", "def hello():\n    return 'hi'\n\n# changed\n")
        text = self.needs()
        self.assertIn("AC-001", text)
        self.assertIn("other content", text)
        self.assertNoExceptionAdvice(text)
        self.flow("verify")
        self.assertIn("reviewer", self.needs())

    def test_missing_criterion_without_a_bound_review(self):
        self.to_review()
        text = self.needs()
        self.assertIn("criterion AC-001 is missing (no bound review)", text)
        self.assertIn("v2-reviewer result", text)
        self.assertNoExceptionAdvice(text)

    def test_missing_criterion_when_the_pass_has_no_reference(self):
        self.to_review()
        value = {"review": {"findings": [], "criteria": [{"id": "AC-001", "status": "pass", "reference": ""}]}}
        self.stop("reviewer", "Reviewed.\n\n```json\n" + json.dumps(value) + "\n```")
        text = self.needs()
        self.assertIn("criterion AC-001 is missing (the review gives the criterion no reference)", text)
        self.assertNoExceptionAdvice(text)

    def test_mixed_blockers_have_their_own_advice(self):
        self.to_review()
        self.stop("reviewer", review([finding("F-1"), finding("F-2", severity="critical")], status="fail"))
        text = self.needs()
        self.assertIn("AC-001", text)
        self.assertIn("F-2", text)
        self.assertIn("/v2-approve exception REQ-001", text)
        for line in self.flow("status")["needs"]:
            if "F-2" in line or "AC-001" in line:
                self.assertNotIn("/v2-approve exception", line)

    def test_a_criterion_change_is_a_specification_amendment(self):
        self.to_review()
        self.stop("reviewer", review(status="fail"))
        self.assertIn("amend", self.needs())


class Concurrency(Exceptions):
    def test_two_writers_do_not_lose_a_record(self):
        """The check and the write share one lock: a slow read in one writer cannot drop the other record."""
        import threading
        import time
        from unittest import mock
        workflow = self.workflow()
        self.to_review()
        self.stop("reviewer", review([finding("F-1"), {**finding("F-2"), "rule": "REQ-002"}]))
        original = workflow.approvals

        def slow(root):
            rows = original(root)
            time.sleep(0.3)
            return rows

        errors = []

        def write(rule):
            try:
                workflow.approve_exception(self.root, rule, "accepted", session_id="s1")
            except Exception as error:  # reported below
                errors.append(error)

        with mock.patch.dict("os.environ", {"AI_DEV_HOME": str(self.env.home)}), \
                mock.patch.object(workflow, "approvals", slow):
            threads = [threading.Thread(target=write, args=(rule,)) for rule in ("REQ-001", "REQ-002")]
            [t.start() for t in threads]
            [t.join() for t in threads]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(r["rule"] for r in self.records()), ["REQ-001", "REQ-002"])


class ConcurrentApprovals(Exceptions):
    """An exception and a specification approval write the same file; neither may drop the other."""

    def race(self, first, second):
        import threading
        import time
        workflow = self.workflow()
        original = workflow.approvals

        def slow(root):
            rows = original(root)
            time.sleep(0.3)
            return rows

        errors = []

        def call(function):
            try:
                function()
            except Exception as error:  # reported below
                errors.append(error)

        with mock.patch.dict("os.environ", {"AI_DEV_HOME": str(self.env.home)}), \
                mock.patch.object(workflow, "approvals", slow):
            threads = [threading.Thread(target=call, args=(f,)) for f in (first(workflow), second(workflow))]
            [t.start() for t in threads]
            [t.join(60) for t in threads]
            self.assertFalse(any(t.is_alive() for t in threads), "deadlock")
        self.assertEqual(errors, [])
        rows = [r for path in (self.env.home / "approvals").glob("*.json") for r in json.loads(path.read_text())]
        return rows

    def test_exception_and_spec_approval_both_survive(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        digest = self.digest()
        rows = self.race(
            lambda w: lambda: w.approve_exception(self.root, "REQ-001", "accepted", session_id="s1"),
            lambda w: lambda: w.approve_spec(self.root, "001-greeting", digest[:12], session_id="s2"))
        self.assertEqual(sorted(r["type"] for r in rows).count("exception"), 1)
        self.assertEqual(sorted(r["type"] for r in rows).count("spec"), 2)  # the run approval and the new one

    def test_spec_approvals_do_not_drop_each_other(self):
        self.to_review()
        digest = self.digest()
        before = len(self.records()) + len([1 for p in (self.env.home / "approvals").glob("*.json")
                                            for r in json.loads(p.read_text()) if r["type"] == "spec"])
        rows = self.race(
            lambda w: lambda: w.approve_spec(self.root, "001-greeting", digest[:12], session_id="a"),
            lambda w: lambda: w.approve_spec(self.root, "001-greeting", digest[:12], session_id="b"))
        self.assertEqual(len([r for r in rows if r["type"] == "spec"]), before + 2)


class NoRelaxedGate(Exceptions):
    def test_a_criterion_failure_still_blocks_whatever_records_exist(self):
        self.to_review()
        self.stop("reviewer", review([finding()], status="fail"))
        self.approve("REQ-001 accepted")
        self.assertIn("AC-001", self.flow_refused("next"))

    def test_a_forged_record_cannot_release_a_critical_finding(self):
        """The independent guard: a record that skipped the command check still does not release it."""
        self.to_review()
        self.stop("reviewer", review([finding("F-1", severity="critical")]))
        workflow = self.workflow()
        with mock.patch.dict("os.environ", {"AI_DEV_HOME": str(self.env.home)}):
            state, _ = workflow.load(self.root)
            workflow._store_approval(self.root, {
                "type": "exception", "rule": "REQ-001", "reason": "forged", "run_id": state["run_id"],
                "content": workflow.sha(json.dumps(workflow.snapshot(self.root, state), sort_keys=True).encode()),
                "session_id": "s1", "targets": {"must-finding": "x"}})
        self.assertIn("flow fix review", self.flow_refused("next"))
        with mock.patch.dict("os.environ", {"AI_DEV_HOME": str(self.env.home)}):
            state, _ = workflow.load(self.root)
            evidence = workflow.delivery_evidence(self.root, state, workflow.load_spec(self.root, state))[1]
        self.assertEqual((evidence["must_exceptions"], evidence["approvals"]), ([], []))


if __name__ == "__main__":
    unittest.main()
