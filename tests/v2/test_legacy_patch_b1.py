from pathlib import Path
from unittest import mock
import hashlib
import importlib.util
import os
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
        subprocess.run(["git", "init", "-q"], cwd=cls.tree, check=True)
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

    def module(self):
        spec = importlib.util.spec_from_file_location("instruction_layout", self.script)
        module = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def test_imports_inside_markdown_code_and_comments_are_inactive(self):
        for text in ("    @AGENTS.md\n", "\t@AGENTS.md\n", "~~~\n@AGENTS.md\n~~~\n",
                     "````\n```\n@AGENTS.md\n````\n", "  ```md\n@AGENTS.md\n  ```\n",
                     "<!-- a\n@AGENTS.md\nb -->\n", "use `@AGENTS.md` here\n"):
            with self.subTest(text=text):
                self.assertEqual(self.resolve(self.project(CLAUDE=text)), (0, "CLAUDE.md"))
        for text in ("a `<!--` span\n@AGENTS.md\n", "~~~\nx\n~~~\n@./AGENTS.md  \n",
                     "<!-- x --> y\n@AGENTS.md\n"):
            with self.subTest(text=text):
                self.assertEqual(self.resolve(self.project(CLAUDE=text, AGENTS="x")),
                                 (0, "AGENTS.md"))

    def test_unclosed_blocks_and_other_import_forms_stop(self):
        for text in ("```\n@AGENTS.md\n", "<!--\n@AGENTS.md\n", "````\n```\n",
                     "  @AGENTS.md\n", "See @AGENTS.md first.\n", "> @./AGENTS.md\n",
                     "<!-- x --> @AGENTS.md\n"):
            for files in ({"CLAUDE": text}, {"CLAUDE": text, "AGENTS": "x"}):
                with self.subTest(files=files):
                    self.assertEqual(self.resolve(self.project(**files))[0], 2)

    def test_inaccessible_or_non_regular_files_are_not_absent(self):
        module = self.module()
        folder = Path(self.project())
        (folder / "CLAUDE.md").mkdir()
        with self.assertRaisesRegex(ValueError, "regular"):
            module.instruction_file(folder)
        with mock.patch.object(module.os, "lstat", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                module.instruction_file(self.project())

    def test_linked_instruction_files_stop(self):
        directory = Path(self.project(CLAUDE="@AGENTS.md\n", real="x"))
        try:
            os.symlink(directory / "real.md", directory / "AGENTS.md")
        except OSError:
            if os.environ.get("AI_DEV_REQUIRE_SYMLINKS"):
                raise
            self.skipTest("symlinks need privilege on this host")
        self.assertEqual(self.resolve(directory)[0], 2)

    def test_template_files_come_from_one_commit(self):
        module = self.module()
        commit = "a" * 40
        missing = (1, b"", "gh: Not Found (HTTP 404)")
        split = {"CLAUDE.md": (0, b"@AGENTS.md\n", ""), "AGENTS.md": (0, b"x", "")}
        single = {"CLAUDE.md": (0, b"rules\n", ""), "AGENTS.md": missing}

        def fetch(files, head=(0, commit.encode(), "")):
            calls = []

            def api(path, accept):
                calls.append(path)
                if path.endswith("/commits/HEAD"):
                    return head
                self.assertTrue(path.endswith("?ref=" + commit), path)
                return files[path.split("/")[-1].split("?")[0]]

            result = module.fetch_template(self.project(), api)
            self.assertEqual(len(calls), 3)
            return result

        self.assertEqual(fetch(split), (commit, "AGENTS.md"))
        self.assertEqual(fetch(single), (commit, "CLAUDE.md"))
        failures = (
            {**single, "AGENTS.md": (1, b"", "gh: Bad credentials (HTTP 401)")},
            {**single, "AGENTS.md": (1, b"", "error connecting to api.github.com")},
            {**split, "CLAUDE.md": missing},
            {**split, "CLAUDE.md": (0, b"no import\n", "")},
            {**split, "AGENTS.md": missing},
        )
        for files in failures:
            with self.subTest(files=files), self.assertRaises(ValueError):
                fetch(files)
        with self.assertRaisesRegex(ValueError, "resolve"):
            fetch(split, head=(1, b"", "HTTP 404"))
        with self.assertRaisesRegex(ValueError, "empty"):
            module.fetch_template(self.project(old="x"), None)

    def test_starter_layouts_pinned_at_b0c78fb(self):
        expected = {"old": (0, "CLAUDE.md"), "new": (0, "AGENTS.md"), "agents-only": 2, "no-import": 2,
                    "missing-agents": 2}
        for name, want in expected.items():
            with self.subTest(layout=name):
                got = self.resolve(FIXTURES / "starter" / name)
                self.assertEqual(got if isinstance(want, tuple) else got[0], want)

    def test_unsupported_mention_stops_even_next_to_the_exact_import(self):
        text = "@AGENTS.md\n\nAlso read @./AGENTS.md here.\n"
        self.assertEqual(self.resolve(self.project(CLAUDE=text, AGENTS="x"))[0], 2)
        self.assertEqual(self.resolve(self.project(CLAUDE="@AGENTS.md\n", AGENTS="x"))[0], 0)

    def test_nested_claude_file_that_names_agents_is_ambiguous(self):
        directory = Path(self.project(CLAUDE="rules\n"))
        (directory / ".claude").mkdir()
        (directory / ".claude/CLAUDE.md").write_text("See @AGENTS.md\n", encoding="utf-8")
        self.assertEqual(self.resolve(directory)[0], 2)
        (directory / ".claude/CLAUDE.md").write_text("Local notes only\n", encoding="utf-8")
        self.assertEqual(self.resolve(directory), (0, "CLAUDE.md"))

    def test_redirected_root_is_refused(self):
        module = self.module()
        directory = Path(self.project(CLAUDE="rules\n"))
        if os.name == "nt":
            import _winapi
            link = directory.parent / (directory.name + "-junction")
            _winapi.CreateJunction(str(directory), str(link))
            self.addCleanup(os.rmdir, link)
        else:
            link = directory.parent / (directory.name + "-link")
            os.symlink(directory, link)
            self.addCleanup(os.unlink, link)
        with self.assertRaisesRegex(ValueError, "is a link"):
            module.instruction_file(link)
        child = directory / "sub"
        child.mkdir()
        (child / "CLAUDE.md").write_text("x", encoding="utf-8")
        self.assertEqual(module.instruction_file(child), "CLAUDE.md")

    def test_skill_text_states_the_migration_limits(self):
        text = (self.tree / SKILL / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("never write the same rule in both", "Never copy a credential value",
                       "CREATED.txt", "no rollback command", "--template <empty directory>"):
            self.assertIn(phrase, text)
        self.assertNotIn("Copy only local/test-environment credentials", text)

    def test_parity_migration_anchors_survive_and_documented_digests_match(self):
        text = (self.tree / SKILL / "SKILL.md").read_text(encoding="utf-8")
        for row in (ROOT / "evals/parity/obligations.txt").read_text(encoding="utf-8").splitlines():
            if row.startswith("MIG-"):
                self.assertIn(row.split("|")[2], text)
        document = PATCH.with_suffix(".md").read_text(encoding="utf-8")
        for name in ("SKILL.md", "scripts/instruction_layout.py"):
            data = (self.tree / SKILL / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertIn(hashlib.sha256(data).hexdigest(), document)
