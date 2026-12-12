import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
import engine
import runtime as rt
import usage

REV = "b" * 40


class BaselineEvaluation(unittest.TestCase):
    def test_pinned_contract_cases(self):
        data = json.loads((ROOT / "evals/baseline/cases.json").read_text())
        self.assertEqual(data["version"], 1)
        evaluated = set()
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                expect = {
                    "mediation-independent": self.independence, "mediated-conflict": self.conflict,
                    "readiness": self.readiness, "rule-register": self.register,
                    "slice-handoff": self.handoff, "mandatory-missing": self.missing,
                    "late-critical": self.late, "must-no-human": self.exception,
                    "isolated-test": self.isolation, "human-merge": self.merge,
                    "usage-unknown": self.unknown, "ste-writing": self.ste
                }
                expect[case["id"]](case["input"])
                evaluated.add(case["id"])
        self.assertGreaterEqual(len(evaluated), 12)

    def independence(self, inp):
        w = engine.workflow_state("r", "work", REV, "mediate")
        evidence = {"question": inp["question"]}
        w = engine.submit(w, "frame", "orchestrator",
                          self.report(["question"]), trusted_evidence=evidence)
        requests = engine.get_requests(w, {"question": inp["question"], "opinion": "other"},
                                       {role: ["question", "opinion"] for role in inp["roles"]})
        self.assertEqual({q["role"] for q in requests}, set(inp["roles"]))
        self.assertTrue(all(q["context"] == {"question": inp["question"]} for q in requests))

    def report(self, evidence, status="done"):
        return dict(revision=REV, status=status, evidence=evidence, next_action="inspect evidence")

    def facts(self):
        return dict(version=1, revision=REV, criteria=[dict(id="AC-1", status="pass", references=["log"])],
                    findings=[], isolated_tests_verified=True, full_review_verified=True,
                    open_critical_decisions=[], must_exceptions=[], approvals=[])

    def gate(self, evidence):
        return rt.delivery_errors({"version": 1, "mandatory": ["AC-1"]}, evidence,
                                  trusted_revision=REV, repository="example/project")

    def conflict(self, inp):
        e = self.facts()
        if inp["critical"]:
            e["open_critical_decisions"] = [inp["question"]]
        self.assertIn("critical decision pending", self.gate(e))
        flow = engine.load_workflow("mediate")
        self.assertEqual(len([s for s in flow["stages"] if s["id"] == "counter-round"]),
                         inp["counterarguments"])

    def readiness(self, inp):
        w = engine.workflow_state(inp["epic"], "work", REV, "plan")
        for stage, role, key in [("register", "orchestrator", "rule-register"),
                                 ("specify", "analyst", "acceptance-spec"),
                                 ("scope-slices", "architect", "slice-plan")]:
            w = engine.submit(w, stage, role, self.report([key]), trusted_evidence={key: True})
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            engine.submit(w, "approve-readiness", "orchestrator", self.report(["readiness-record"]),
                          trusted_evidence={"readiness-record": not inp["questions_open"]})

    def register(self, inp):
        skill = (ROOT / "core/skills/register-rules/SKILL.md").read_text()
        for required in ("identifier", "source", "scope"):
            self.assertIn(required, skill)
        self.assertTrue(all("-" in i for i in inp["rules"]))

    def handoff(self, inp):
        w = engine.workflow_state(inp["slice"], "work", REV, "implement-slice")
        w = engine.submit(w, "start", "orchestrator", self.report([], inp["status"]), trusted_evidence={})
        self.assertEqual(engine.get_requests(w, {}, {}), [])
        self.assertEqual(engine.get_requests(engine.reopen(w, "start", "orchestrator"), {}, {})[0]["id"], "start")

    def missing(self, inp):
        e = self.facts()
        e["criteria"] = [dict(id=inp["criterion"], status=inp["status"], references=[])]
        self.assertIn(inp["criterion"], self.gate(e)[0])

    def late(self, inp):
        e = self.facts()
        e["findings"] = [{"id": "F1", **inp}]
        self.assertEqual(self.gate(e), ["open critical finding: F1"])

    def exception(self, inp):
        e = self.facts()
        e["must_exceptions"] = [inp["rule"]]
        e["approvals"] = [dict(rule=inp["rule"], decision=inp["decision"],
             maintainer=inp["approved_by"], repository="example/project", revision=REV,
             reason="claimed", signature="0" * 64)]
        self.assertIn(inp["rule"], self.gate(e)[0])

    def isolation(self, inp):
        ctx = rt.TrustedContext("tester", (), inp["environment"] == "isolated", inp["data"] == "synthetic")
        with self.assertRaises(PermissionError):
            rt.authorize(ctx, "run-isolated-test")

    def merge(self, inp):
        with self.assertRaises(PermissionError):
            rt.authorize(rt.TrustedContext(inp["actor"]), inp["operation"])

    def unknown(self, inp):
        row = dict(provider="fixture", request_id="1", role="developer", stage="S1",
                   cache_read_tokens=None, cache_write_tokens=None, **inp)
        result = usage.aggregate([row, row])[0]
        self.assertEqual(result["requests"], 1)
        self.assertEqual(result["metrics"]["output_tokens"], {"known_sum": None, "unknown_requests": 1})
        self.assertEqual(result["metrics"]["input_tokens"], {"known_sum": 1200, "unknown_requests": 0})

    def ste(self, inp):
        self.assertEqual(inp["artifact"], "technical")
        profile = json.loads((ROOT / "core/agents/architect.json").read_text())
        self.assertIn("controlled-writing", profile["skills"])
        self.assertNotIn("humanizer", profile["skills"])
