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
