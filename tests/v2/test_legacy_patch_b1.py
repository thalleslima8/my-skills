from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "docs/v2/proposals/b1-migrate-legacy-claude.patch"
SKILL = "plugins/workflow/skills/migrate-legacy-claude"
FIXTURES = ROOT / "tests/v2/fixtures/templates"


class ProposedMigrationPatchTest(unittest.TestCase):
    """B1: the protected change is a patch until the maintainer approves it."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.tree = Path(temp.name)
        shutil.copytree(ROOT / SKILL, cls.tree / SKILL)
        for path in (cls.tree / SKILL).rglob("*"):
            if path.is_file():
                path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
        patch = cls.tree / "b1.patch"
        patch.write_bytes(PATCH.read_bytes().replace(b"\r\n", b"\n"))
        if not (cls.tree / SKILL / "scripts/instruction_layout.py").exists():
            run = subprocess.run(["git", "apply", str(patch)], cwd=cls.tree, capture_output=True,
                                 text=True)
            if run.returncode:
                raise AssertionError("the proposed patch does not apply: " + run.stderr)
        cls.script = cls.tree / SKILL / "scripts/instruction_layout.py"

    def resolve(self, directory):
        run = subprocess.run([sys.executable, "-B", str(self.script), str(directory)],
                             capture_output=True, text=True)
        return run.returncode, run.stdout.strip()

    def project(self, **files):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for name, content in files.items():
            (Path(temp.name) / (name + ".md")).write_text(content, encoding="utf-8")
        return temp.name

    def test_current_and_proposed_template_layouts(self):
        self.assertEqual(self.resolve(FIXTURES / "single"), (0, "CLAUDE.md"))
        self.assertEqual(self.resolve(FIXTURES / "split"), (0, "AGENTS.md"))
        self.assertEqual(self.resolve(self.project()), (0, "none"))

    def test_missing_or_conflicting_files_fail(self):
        for files in ({"CLAUDE": "@AGENTS.md\n"}, {"AGENTS": "x"},
                      {"CLAUDE": "rules\n", "AGENTS": "x"},
                      {"CLAUDE": "<!--\n@AGENTS.md\n-->\n", "AGENTS": "x"},
                      {"CLAUDE": "```\n@AGENTS.md\n```\n", "AGENTS": "x"}):
            with self.subTest(files=files):
                self.assertEqual(self.resolve(self.project(**files))[0], 2)

    def test_resolution_is_repeatable_and_writes_nothing(self):
        directory = Path(self.project(CLAUDE="@AGENTS.md\n", AGENTS="x"))
        before = {p.name: p.read_bytes() for p in directory.iterdir()}
        self.assertEqual(self.resolve(directory), self.resolve(directory))
        self.assertEqual({p.name: p.read_bytes() for p in directory.iterdir()}, before)

    def test_skill_pins_one_revision_for_both_files(self):
        text = (self.tree / SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("fetch every file from that same commit", text)
        self.assertIn("never write the same rule in both", text)
