import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
import engine
import flowpolicy

REV = "a" * 40


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.state = engine.workflow_state("run-1", "feature/work", REV, "mediate")

    def complete(self, stage, role, evidence, **kwargs):
        self.state = engine.submit(self.state, stage, role,
                                   dict(revision=REV, status="done", evidence=list(evidence), next_action=""),
                                   trusted_evidence=evidence, **kwargs)

    def test_initial_specialist_responses_are_not_shared(self):
        self.complete("frame", "orchestrator", {"question": True})
        self.complete("analyst-initial", "analyst", {"analyst-initial-opinion": True})
        context = {"question": "Q1", "analyst-initial-opinion": "confidential", "scope": "S1"}
        request = engine.get_requests(self.state, context, {"architect": ["question", "scope"]})[0]
        self.assertEqual(request["id"], "architect-initial")
        self.assertNotIn("analyst-initial-opinion", json.dumps(request))
        self.complete("architect-initial", "architect", {"architect-initial-opinion": True})
        self.assertEqual(engine.get_requests(self.state, {}, {})[0]["id"], "compare")

    def test_invalid_role_or_missing_evidence_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.complete("frame", "reviewer", {"question": True})
        with self.assertRaises(ValueError):
            self.complete("frame", "orchestrator", {})

    def test_handoff_does_not_complete_stage(self):
        self.state = engine.submit(self.state, "frame", "orchestrator",
                                   dict(revision=REV, status="handoff", evidence=[], next_action="resume"),
                                   trusted_evidence={})
        self.assertEqual(engine.get_requests(self.state, {}, {}), [])
        self.state = engine.reopen(self.state, "frame", "orchestrator")
        self.assertEqual(engine.get_requests(self.state, {}, {})[0]["id"], "frame")

    def test_counter_round_is_bounded(self):
        self.complete("frame", "orchestrator", {"question": True})
        self.complete("analyst-initial", "analyst", {"analyst-initial-opinion": True})
        self.complete("architect-initial", "architect", {"architect-initial-opinion": True})
        self.complete("compare", "orchestrator", {"independence-evidence": True, "comparison": True})
        with self.assertRaisesRegex(ValueError, "at most one"):
            self.complete("counter-round", "orchestrator", {"counter-round-disposition": 2})

    def test_gate_cannot_advance_without_validated_facts(self):
        self.state = engine.workflow_state("run-1", "flow/2026-12-06", REV, "delivery")
        with self.assertRaisesRegex(ValueError, "trusted delivery"):
            self.complete("check-evidence", "orchestrator", {"final-gate": True})
        context = dict(repository="owner/repo", requirements={"version": 1, "mandatory": ["AC-1"]},
           evidence=dict(version=1, revision=REV, criteria=[], findings=[], isolated_tests_verified=True,
                         full_review_verified=True, open_critical_decisions=[], must_exceptions=[], approvals=[]))
        with self.assertRaisesRegex(ValueError, "workspace facts"):
            self.complete("check-evidence", "orchestrator", {"final-gate": True}, gate_context=context)
        context["policy"] = dict(branch="flow/2026-12-06", head=REV, porcelain="", default_branch="main",
                                 commit_message="feat(core): add the delivery", decisions=[], deviations=[],
                                 pull_requests=[], complete=True, description=chr(10).join(flowpolicy.SECTIONS))
        with self.assertRaisesRegex(ValueError, "mandatory criterion"):
            self.complete("check-evidence", "orchestrator", {"final-gate": True}, gate_context=context)
        context["evidence"]["criteria"] = [dict(id="AC-1", status="pass", references=["verified.json"])]
        self.complete("check-evidence", "orchestrator", {"final-gate": True}, gate_context=context)
        self.assertEqual(engine.get_requests(self.state, {}, {})[0]["id"], "checkpoint")
