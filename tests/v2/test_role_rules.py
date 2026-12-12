from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import engine
import epics
import runtime as rt


def allowed(context, operation, path=None):
    try:
        rt.authorize(context, operation, path)
        return True
    except PermissionError:
        return False


class RoleRuleTest(unittest.TestCase):
    def test_the_analyst_judges_the_domain_and_never_reads_source_code(self):
        analyst = rt.TrustedContext("analyst")
        self.assertTrue(allowed(analyst, "read-context", "docs/epics/backlog/e1.md"))
        self.assertTrue(allowed(analyst, "read-context"))
        for path in ("src/service.py", "app/Handler.CS", "web/app.tsx", "db/schema.sql"):
            with self.subTest(path=path):
                self.assertFalse(allowed(analyst, "read-context", path))
        self.assertTrue(allowed(rt.TrustedContext("architect"), "read-context", "src/service.py"))

    def test_no_paid_component_without_a_verified_approval(self):
        self.assertFalse(allowed(rt.TrustedContext("architect"), "adopt-paid-component"))
        self.assertTrue(allowed(rt.TrustedContext("architect", approvals=("adopt-paid-component",)),
                                "adopt-paid-component"))
        self.assertFalse(allowed(rt.TrustedContext("developer", approvals=("adopt-paid-component",)),
                                 "adopt-paid-component"))

    def test_investigation_mode_changes_nothing(self):
        scope = ("product.py",)
        work = rt.TrustedContext("developer", scope)
        investigate = rt.TrustedContext("developer", scope, mode="investigate", fix_confirmed=True)
        self.assertTrue(allowed(work, "write-product-scope", "product.py"))
        self.assertFalse(allowed(investigate, "write-product-scope", "product.py"))
        self.assertFalse(allowed(investigate, "apply-fix"))
        self.assertTrue(allowed(investigate, "read-context"))
        self.assertTrue(allowed(investigate, "record-evidence"))

    def test_a_fix_needs_the_users_confirmation(self):
        self.assertFalse(allowed(rt.TrustedContext("developer"), "apply-fix"))
        self.assertTrue(allowed(rt.TrustedContext("developer", fix_confirmed=True), "apply-fix"))
        self.assertFalse(allowed(rt.TrustedContext("tester", fix_confirmed=True), "apply-fix"))

    def test_an_epic_is_formalized_only_with_the_users_consent(self):
        with tempfile.TemporaryDirectory() as folder:
            for consent in (False, None, "yes"):
                with self.assertRaises(PermissionError):
                    epics.create_epic(folder, "e1", "# E1\n", user_consent=consent)
            self.assertFalse(list(Path(folder).rglob("*.md")))
            path = epics.create_epic(folder, "e1", "# E1\n", user_consent=True)
            self.assertEqual((Path(folder) / path).read_text(encoding="utf-8"), "# E1\n")


    def test_a_technical_decision_needs_a_test_strategy(self):
        revision = "a" * 40
        state = engine.workflow_state("run-1", "flow/2026-12-08", revision, "mediate")
        stages = [s for s in engine.load_workflow("mediate")["stages"] if s["id"] != "record-decision"]
        state["reports"] = {s["id"]: dict(revision=revision, status="done", evidence=s["evidence"],
                                          next_action="continue") for s in stages}
        report = dict(revision=revision, status="done", evidence=["decision-register"], next_action="continue")
        strategy = dict(tests="the export endpoint", contract="CSV columns and order", mocks="the clock only",
                        prevents="a renamed column that breaks importers")

        def record(*decisions, register=None):
            register = {"version": 1, "decisions": list(decisions)} if register is None else register
            return engine.submit(state, "record-decision", "orchestrator", report,
                                 trusted_evidence={"decision-register": register})

        accepted = record(dict(id="DA-001", kind="technical", settled_by="consensus", test_strategy=strategy),
                          dict(id="DA-002", kind="business", settled_by="user"))
        self.assertEqual(accepted["reports"]["record-decision"]["status"], "done")
        with self.assertRaisesRegex(ValueError, "needs a test strategy: DA-003"):
            record(dict(id="DA-003", kind="technical", settled_by="consensus"))
        for decision in (dict(id="DA-004", kind="technical", settled_by="consensus",
                              test_strategy={**strategy, "mocks": ""}),
                         dict(id="ADR-5", kind="business", settled_by="user"),
                         dict(id="DA-006", kind="technical", settled_by="consensus",
                              test_strategy={k: v for k, v in strategy.items() if k != "prevents"}),
                         dict(id="DA-007", kind="technical", settled_by="consensus",
                              test_strategy={**strategy, "tests": " \t\n"}),
                         dict(id="DA-008", kind="business", settled_by="  ")):
            with self.subTest(decision=decision), self.assertRaisesRegex(ValueError, "decision register"):
                record(decision)
        for register in (True, {"version": 1, "decisions": []}):
            with self.subTest(register=register), self.assertRaisesRegex(ValueError, "decision register"):
                record(register=register)
        with self.assertRaisesRegex(ValueError, "duplicate decision: DA-001"):
            record(dict(id="DA-001", kind="business", settled_by="user"),
                   dict(id="DA-001", kind="technical", settled_by="consensus", test_strategy=strategy))


if __name__ == "__main__":
    unittest.main()
