from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "core/scripts")]
import parity
import runtime as rt


def schema_text(name):
    return json.dumps(json.loads((rt.CORE / "schemas" / name).read_text())).lower()


class ParityTest(unittest.TestCase):
    def test_matrix_is_traceable_and_current(self):
        rows = parity.load()
        self.assertEqual(parity.errors(rows), [])
        self.assertEqual((ROOT / "docs/v2/parity.md").read_text(encoding="utf-8"),
                         parity.render(rows))


class LegacyGapTest(unittest.TestCase):
    """Legacy obligations that the v2 contracts do not record yet.

    expectedFailure keeps each gap visible. These are contract probes, not
    behavior evaluations. Replace each with a behavior test when E13 or E14
    implements the obligation.
    """

    @unittest.expectedFailure
    def test_REV_11_evidence_records_should_level_violations(self):
        self.assertIn('"should"', schema_text("evidence.json"))

    @unittest.expectedFailure
    def test_REV_16_run_records_fix_rounds(self):
        self.assertIn("fix_rounds", schema_text("run.json"))

    @unittest.expectedFailure
    def test_IMPL_01_report_records_tool_calls(self):
        self.assertIn("tool_calls", schema_text("stage-report.json"))

    @unittest.expectedFailure
    def test_TEST_01_evidence_records_failure_classification(self):
        self.assertIn("classification", schema_text("evidence.json"))
