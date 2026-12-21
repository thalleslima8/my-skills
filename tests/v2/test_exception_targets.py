"""C6-A (specification 009): the target of an exception command is resolved before it is recorded.

Native-contract evidence: hook events and the `ai-dev flow` CLI, with scripted role results.
No model runs here and no harness is driven.
"""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_native_workflow import Project, finding, review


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


if __name__ == "__main__":
    unittest.main()
