from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
import engine
import runtime as rt

REV = "d" * 40


class FindingGateTest(unittest.TestCase):
    def gate(self, **changes):
        evidence = dict(version=1, revision=REV,
                        criteria=[dict(id="AC-1", status="pass", references=["log"])],
                        findings=[], isolated_tests_verified=True, full_review_verified=True,
                        open_critical_decisions=[], must_exceptions=[], approvals=[])
        evidence.update(changes)
        return rt.delivery_errors({"version": 1, "mandatory": ["AC-1"]}, evidence,
                                  trusted_revision=REV, repository="example/project")

    def finding(self, **changes):
        return {"id": "F1", "severity": "medium", "status": "open", "late": False, **changes}

    def test_should_blocks_unless_the_architect_accepts_a_deviation(self):
        for row in (self.finding(), self.finding(level="should")):
            self.assertEqual(self.gate(findings=[row]), ["open SHOULD finding: F1"])
        accepted = self.finding(level="should",
                                deviation={"accepted_by": "architect", "reason": "fixture"})
        self.assertEqual(self.gate(findings=[accepted]), [])
        with self.assertRaises(ValueError):
            self.gate(findings=[self.finding(deviation={"accepted_by": "developer",
                                                        "reason": "self"})])

    def test_must_blocks_even_when_late_or_with_a_deviation(self):
        row = self.finding(level="must", rule="API-1", late=True,
                           deviation={"accepted_by": "architect", "reason": "not allowed"})
        self.assertEqual(self.gate(findings=[row]), ["open MUST finding: F1"])
        unsigned = self.gate(findings=[row], must_exceptions=["API-1"])
        self.assertEqual(len(unsigned), 1)
        self.assertIn("authenticated human approval", unsigned[0])

    def test_may_advisory_and_late_should_do_not_block(self):
        for row in (self.finding(level="may"), self.finding(level="advisory"),
                    self.finding(level="should", late=True)):
            self.assertEqual(self.gate(findings=[row]), [])

    def test_failure_classification_is_enforced_when_reported(self):
        row = {"test": "t", "classification": "B", "resolved": True}
        self.assertIn("lacks a decision", self.gate(test_failures=[row])[0])
        self.assertEqual(self.gate(test_failures=[{**row, "decision": "DA-001"}]), [])
        self.assertIn("not resolved",
                      self.gate(test_failures=[{"test": "t", "classification": "C"}])[0])


class RunBudgetTest(unittest.TestCase):
    def test_third_fix_round_stops_and_counts_are_separate(self):
        state = engine.workflow_state("r", "work", REV, "review-delta")
        for _ in range(2):
            state = engine.record_fix_round(state, "review", "orchestrator")
        with self.assertRaisesRegex(ValueError, "exhausted"):
            engine.record_fix_round(state, "review", "orchestrator")
        self.assertEqual(engine.record_fix_round(state, "ci", "orchestrator")["fix_rounds"],
                         {"review": 2, "ci": 1})
        with self.assertRaises(PermissionError):
            engine.record_fix_round(state, "ci", "developer")

    def test_report_records_tool_calls(self):
        report = dict(revision=REV, status="handoff", evidence=[], next_action="x", tool_calls=60)
        rt.schema_check("stage-report", report)
        with self.assertRaises(ValueError):
            rt.schema_check("stage-report", {**report, "tool_calls": -1})
