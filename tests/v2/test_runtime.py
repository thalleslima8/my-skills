import copy
import hashlib
import hmac
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
import runtime as rt

REV = "a" * 40
KEY = b"s" * 32


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        self.req = {"version": 1, "mandatory": ["AC-1"]}
        self.evidence = {"version": 1, "revision": REV, "criteria": [
            {"id": "AC-1", "status": "pass", "references": ["tests/isolated.json"]}
        ], "findings": [], "isolated_tests_verified": True, "full_review_verified": True,
             "open_critical_decisions": [], "must_exceptions": [], "approvals": []}

    def errors(self):
        return rt.delivery_errors(self.req, self.evidence, trusted_revision=REV,
                                  repository="owner/project", approval_key=KEY, maintainers={"owner"})

    def test_valid_delivery(self):
        self.assertEqual(self.errors(), [])

    def test_block_missing_criterion_and_late_critical(self):
        self.evidence["criteria"] = []
        self.evidence["findings"] = [{"id": "F1", "severity": "critical", "status": "open", "late": True}]
        self.assertEqual(len(self.errors()), 2)

    def test_block_stale_run_pending_decision_and_unverified_isolation(self):
        self.evidence.update(revision="b" * 40, open_critical_decisions=["Q1"], isolated_tests_verified=False)
        self.assertEqual(len(self.errors()), 3)

    def test_must_exception_requires_signed_human_approval(self):
        self.evidence["must_exceptions"] = ["API-030"]
        raw = dict(rule="API-030", decision="DA-012", maintainer="owner", repository="owner/project",
                   revision=REV, reason="approved for this revision", signature="0" * 64)
        self.evidence["approvals"] = [raw]
        self.assertEqual(len(self.errors()), 1)
        raw["signature"] = hmac.new(KEY, rt.approval_payload(raw), hashlib.sha256).hexdigest()
        self.assertEqual(self.errors(), [])
        raw["reason"] = "tampered"
        self.assertEqual(len(self.errors()), 1)

    def test_isolation_and_role_runtime_enforcement(self):
        with tempfile.TemporaryDirectory() as t:
            seen = []
            handlers = {"run-isolated-test": lambda _: seen.append("ran")}
            with self.assertRaises(PermissionError):
                rt.Broker(t, rt.TrustedContext("tester"), handlers).invoke("run-isolated-test")
            self.assertEqual(seen, [])
            rt.Broker(t, rt.TrustedContext("tester", (), True, True), handlers).invoke("run-isolated-test")
            self.assertEqual(seen, ["ran"])
            for action in ("merge", "raw-shell", "approve-must-exception"):
                with self.assertRaises(PermissionError):
                    rt.Broker(t, rt.TrustedContext("orchestrator"), {}).invoke(action)

    def test_scope_and_path_are_both_enforced(self):
        with tempfile.TemporaryDirectory() as t:
            broker = rt.Broker(t, rt.TrustedContext("developer", ("../outside", "product.py")),
                               {"write-product-scope": lambda p: p})
            with self.assertRaises(PermissionError):
                broker.invoke("write-product-scope", relative_path="other.py")
            with self.assertRaises(ValueError):
                broker.invoke("write-product-scope", relative_path="../outside")
            self.assertEqual(broker.invoke("write-product-scope", relative_path="product.py"), Path(t) / "product.py")

    def test_atomic_state_revision_and_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            value = dict(version=1, branch="feature/work", revision=REV, workflow="implement-slice",
                         completed=["start"], next_stage="implement", critical_decisions=[], evidence=[])
            digest = rt.state_write(t, value, None)
            self.assertEqual(rt.resume(t, value["branch"], REV), (value, digest))
            with self.assertRaises(ValueError):
                rt.state_write(t, value, None)
            with self.assertRaises(ValueError):
                rt.resume(t, value["branch"], "b" * 40)

    def test_mediation_parallel_initial_conditions(self):
        flow = json.loads((ROOT / "core/workflows/mediate.json").read_text())
        stages = rt.ready_stages(flow, ["frame"])
        self.assertEqual({row["id"] for row in stages}, {"analyst-initial", "architect-initial"})
        with self.assertRaises(ValueError):
            rt.ready_stages(flow, ["compare"])

    def test_unknown_usage_is_not_zero(self):
        value = dict(provider="example", request_id="1", role="tester", stage="test",
                     input_tokens=1200, cache_read_tokens=None, cache_write_tokens=None, output_tokens=None)
        rt.schema_check("usage", value)
        broken = copy.deepcopy(value)
        broken["input_tokens"] = -1
        with self.assertRaises(ValueError):
            rt.schema_check("usage", broken)


if __name__ == "__main__":
    unittest.main()
