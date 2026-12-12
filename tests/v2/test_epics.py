import os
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

    def test_the_epics_of_a_run_are_read_with_title_dependencies_and_pending_items(self):
        (self.root / "docs/epics/done").mkdir()
        (self.root / "docs/epics/done/e0.md").write_text("# Done one\n- [x] a\n", encoding="utf-8")
        (self.root / "docs/epics/backlog/e2.md").write_text(
            "# E2 — export\n\nDepends on: `e1`, e0, e1\n\n- [ ] a\n  * [ ] b\n- [x] c\n", encoding="utf-8")
        (self.root / "docs/epics/backlog/e3.md").write_text("No heading\nDepends on: none\n", encoding="utf-8")
        found = {e["slug"]: e for e in epics.read_epics(self.root)}
        self.assertEqual(found["e2"], {"slug": "e2", "title": "E2 — export", "path": "docs/epics/backlog/e2.md",
                                       "state": "backlog", "depends_on": ["e1", "e0"], "pending": 2})
        self.assertEqual((found["e1"]["depends_on"], found["e1"]["pending"]), ([], 0))
        self.assertEqual((found["e3"]["title"], found["e3"]["depends_on"]), ("e3", []))
        self.assertEqual(found["e0"]["state"], "done")
        (self.root / "docs/epics/backlog/Bad Name.md").write_text("# x\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not a safe, regular text file"):
            epics.read_epics(self.root)
        self.assertEqual(epics.read_epics(self.root / "missing"), [])

    def test_every_written_form_of_the_dependency_line_is_read(self):
        forms = ("Depends on: e0", "**Depends on:** e0", "**Depends on**: e0", "- Depends on: e0",
                 "* **Depends on:** `e0`", "DEPENDS ON: e0", "depends on: e0")
        for form in forms:
            with self.subTest(form=form):
                (self.root / "docs/epics/backlog/e2.md").write_text(f"# E2\n\n{form}\n", encoding="utf-8")
                found = {e["slug"]: e for e in epics.read_epics(self.root)}
                self.assertEqual(found["e2"]["depends_on"], ["e0"])
        (self.root / "docs/epics/backlog/e2.md").write_text("# E2\n\n**Depends on:** none\n", encoding="utf-8")
        self.assertEqual({e["slug"]: e for e in epics.read_epics(self.root)}["e2"]["depends_on"], [])

    def test_an_epic_over_the_read_limit_is_refused(self):
        (self.root / "docs/epics/backlog/e2.md").write_bytes(b"x" * epics.MAX_EPIC_BYTES)
        self.assertEqual(len(epics.read_epics(self.root)), 2)
        (self.root / "docs/epics/backlog/e2.md").write_bytes(b"x" * (epics.MAX_EPIC_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "read limit"):
            epics.read_epics(self.root)

    def link_folder(self, link, target):
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)

    def test_a_link_as_a_parent_folder_of_the_epics_is_refused(self):
        for parent in ("docs", "docs/epics"):
            with self.subTest(parent=parent), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
                project, outside = Path(temp) / "project", Path(temp) / "outside"
                (outside / "epics/backlog").mkdir(parents=True)
                (outside / "epics/backlog/e9.md").write_text("# Outside\n", encoding="utf-8")
                link = project / parent
                link.parent.mkdir(parents=True)
                self.link_folder(link, outside if parent == "docs" else outside / "epics")
                with self.assertRaisesRegex(ValueError, "symbolic links and junctions"):
                    epics.read_epics(project)


if __name__ == "__main__":
    unittest.main()
