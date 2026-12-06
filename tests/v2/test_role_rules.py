from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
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


if __name__ == "__main__":
    unittest.main()
