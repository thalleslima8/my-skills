"""Structural checks and lifecycle of specification folders."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import specs

GOOD = """# Sample

Spec: 001-sample
Kind: reduced
Status: Draft

## Objectives

Do one thing.

## Scope

One module.

## Scope paths

- src/**

## Requirements

- REQ-001 [MUST]: When an order is paid, the system shall send a receipt.
- REQ-002 [MUST]: If the address is empty, then the system shall reject the order.
- REQ-003 [MAY]: Where a logo exists, the system shall print it.

## Acceptance

- AC-001 [MUST] (REQ-001): Given a paid order, when it closes, then a receipt is sent.

### AC-002 [MUST] (REQ-002)

```gherkin
Given an empty address
When the order is placed
Then it is rejected
```

## Open questions

- none
"""


class ParseTest(unittest.TestCase):
    def errors(self, text):
        return "; ".join(specs.parse(text)["errors"])

    def test_valid_reduced_specification(self):
        result = specs.parse(GOOD)
        self.assertEqual(result["errors"], [])
        self.assertEqual(sorted(result["requirements"]), ["REQ-001", "REQ-002", "REQ-003"])
        self.assertEqual(result["scope_paths"], ["src/**"])
        self.assertEqual(result["open_questions"], [])

    def test_invalid_specifications_are_rejected(self):
        for change, message in (
                (("REQ-002 [MUST]", "REQ-001 [MUST]"), "duplicate requirement"),
                (("(REQ-002)", "(REQ-009)"), "unknown requirement"),
                (("(REQ-002)", "(REQ-001)"), "REQ-002 [MUST] has no mandatory acceptance"),
                (("the system shall send", "the system sends"), "not in an EARS form"),
                (("empty, then the system", "empty, the system"), "needs 'then'"),
                (("then a receipt is sent", "a receipt is sent"), "no Then step"),
                (("- src/**", "- ../secret"), "scope path"),
                (("- src/**", "- **"), "scope path"),
                (("## Open questions", "## Notes"), "missing section"),
                (("Kind: reduced", "Kind: other"), "Kind"),
                (("Kind: reduced", "Kind: full"), "missing section")):
            with self.subTest(message=message):
                self.assertIn(message, self.errors(GOOD.replace(*change)))

    def test_a_must_requirement_needs_a_must_criterion(self):
        self.assertIn("REQ-001 [MUST] has no mandatory acceptance",
                      self.errors(GOOD.replace("- AC-001 [MUST]", "- AC-001 [MAY]")))

    def test_open_questions(self):
        for line, count in (("- none", 0), ("- none. Taken from the request.", 0), ("- Nenhuma.", 0),
                            ("- Which currency?", 1), ("- none of the currencies is chosen", 1)):
            with self.subTest(line=line):
                self.assertEqual(len(specs.parse(GOOD.replace("- none", line))["open_questions"]), count)

    def test_portuguese_requirement_and_steps(self):
        text = GOOD.replace("When an order is paid, the system shall send a receipt.",
                            "Quando um pedido for pago, o sistema deve enviar o recibo.").replace(
            "Given a paid order, when it closes, then a receipt is sent.",
            "Dado um pedido pago, quando fechar, então o recibo é enviado.")
        self.assertEqual(specs.parse(text)["errors"], [])

    def test_digest_covers_the_baseline_only(self):
        base = specs.baseline_digest(GOOD)
        for text in (GOOD.replace("Status: Draft", "Status: Approved"), GOOD + "\n## Evidence\n\npass\n",
                     GOOD + "\n## Plan\n\nslice\n"):
            self.assertEqual(specs.baseline_digest(text), base)
        for change in (("send a receipt", "send two receipts"), ("then it is", "then it is not"),
                       ("Then it is rejected", "Then it is accepted"), ("- src/**", "- lib/**")):
            with self.subTest(change=change):
                text = GOOD.replace(*change)
                if text != GOOD:
                    self.assertNotEqual(specs.baseline_digest(text), base)


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_create_both_kinds_and_number_them(self):
        templates = ROOT / "core/templates"
        self.assertEqual(specs.create(self.root, "first", "full", templates), "001-first")
        self.assertEqual(specs.create(self.root, "second", "reduced", templates), "002-second")
        self.assertEqual(sorted(p.name for p in (self.root / "specs/001-first").iterdir()),
                         sorted(specs.FULL_FILES))
        for spec_id in ("001-first", "002-second"):
            result = specs.check(self.root, spec_id)
            self.assertNotIn("missing section", "; ".join(result["errors"]))
            self.assertTrue(result["open_questions"], "a template is never approvable as it is")

    def test_transitions_and_stale_writes(self):
        specs.create(self.root, "one", "reduced", ROOT / "core/templates")
        with self.assertRaisesRegex(ValueError, "does not allow"):
            specs.set_status(self.root, "001-one", "Approved")
        specs.set_status(self.root, "001-one", "Refining", expected="Draft")
        with self.assertRaisesRegex(ValueError, "stale"):
            specs.set_status(self.root, "001-one", "Approved", expected="Draft")
        for state in ("Approved", "Implementing", "Validating", "Completed"):
            self.assertEqual(specs.set_status(self.root, "001-one", state), state)
        self.assertIn("Status: Completed", specs.read_spec(self.root, "001-one"))

    def test_identifiers_cannot_leave_the_specs_folder(self):
        for name in ("../x", "001-a/../..", "a"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                specs.read_spec(self.root, name)


if __name__ == "__main__":
    unittest.main()
