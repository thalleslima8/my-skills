from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import epics


class EpicBookkeepingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "docs/epics/backlog").mkdir(parents=True)
        (self.root / "docs/epics/backlog/e1.md").write_text("# E1\n", encoding="utf-8")
        (self.root / "docs/README.md").write_text("- [E1](epics/backlog/e1.md)\n", encoding="utf-8")

    def test_an_epic_moves_between_states_and_the_index_follows(self):
        result = epics.move_epic(self.root, "e1", "backlog", "in-progress")
        self.assertTrue(result["index_updated"])
        self.assertFalse((self.root / "docs/epics/backlog/e1.md").exists())
        self.assertTrue((self.root / "docs/epics/in-progress/e1.md").is_file())
        self.assertIn("epics/in-progress/e1.md", (self.root / "docs/README.md").read_text(encoding="utf-8"))
        epics.move_epic(self.root, "e1", "in-progress", "done")
        self.assertIn("epics/done/e1.md", (self.root / "docs/README.md").read_text(encoding="utf-8"))

    def test_a_move_without_an_index_still_works_and_bad_moves_are_refused(self):
        (self.root / "docs/README.md").unlink()
        self.assertFalse(epics.move_epic(self.root, "e1", "backlog", "done")["index_updated"])
        for args in (("e1", "backlog", "backlog"), ("e1", "done", "nowhere"), ("../x", "backlog", "done"),
                     ("missing", "backlog", "done")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                epics.move_epic(self.root, *args)

    def test_a_shared_brief_is_written_once(self):
        first = epics.write_shared_brief(self.root, "run-1", "question", "Decide X.")
        self.assertEqual(first, ".flow/run-1/briefs/question.md")
        self.assertEqual(epics.write_shared_brief(self.root, "run-1", "question", "Decide X."), first)
        with self.assertRaisesRegex(ValueError, "written once"):
            epics.write_shared_brief(self.root, "run-1", "question", "Decide Y.")
        with self.assertRaises(ValueError):
            epics.write_shared_brief(self.root, "run-1", "../escape", "x")


if __name__ == "__main__":
    unittest.main()
