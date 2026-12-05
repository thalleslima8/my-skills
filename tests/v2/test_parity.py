from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "core/scripts")]
import parity


class ParityTest(unittest.TestCase):
    def test_matrix_is_traceable_and_current(self):
        rows = parity.load()
        self.assertEqual(parity.errors(rows), [])
        self.assertEqual((ROOT / "docs/v2/parity.md").read_text(encoding="utf-8"),
                         parity.render(rows))
