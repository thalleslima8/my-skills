"""Optional procedure extensions: grill-me, domain-modeling, design-an-interface, loop-me,
controlled-writing-flags (H4 follow-up for GRILL, DOM, IFACE, LOOP and STE obligations).

Procedure text is a prompt. Tests prove the text is the legacy text, with its license, and
check the parts that code can check: the round format and the mechanical STE flags.
Whether a model follows the procedure is NOT verified here.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "core/extensions"
LEGACY = ROOT / "plugins/workflow/skills"
sys.path[:0] = [str(EXT / "grill-me/scripts"), str(EXT / "controlled-writing-flags/scripts")]
import check_round  # noqa: E402
import check_ste  # noqa: E402


def norm(path):
    return Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")


class VerbatimPortTest(unittest.TestCase):
    def test_procedure_text_and_licenses_equal_the_legacy_files(self):
        for name in ("grill-me", "domain-modeling", "design-an-interface", "loop-me"):
            for legacy in (LEGACY / name).iterdir():
                with self.subTest(name=name, file=legacy.name):
                    self.assertEqual(norm(EXT / name / legacy.name), norm(legacy))

    def test_anchors_of_the_ported_obligations_are_present(self):
        anchors = {
            "grill-me": ["give your recommended answer", "Ask the user to confirm the summary"],
            "domain-modeling": ["Challenge against the glossary", "Update GLOSSARY.md inline", "link the two both ways"],
            "design-an-interface": ["Here \"interface\" means", "Spawn 3 or 4", "Compare the designs in prose",
                                    "let the user decide", "Design only"],
            "loop-me": ["stateful grilling session"],
        }
        for name, items in anchors.items():
            text = norm(EXT / name / "SKILL.md")
            for anchor in items:
                with self.subTest(name=name, anchor=anchor):
                    self.assertIn(anchor, text)

    def test_the_flag_skill_keeps_every_legacy_flag_row_and_limit(self):
        legacy = norm(LEGACY / "ste-writing/SKILL.md")
        ported = "".join(norm(p) for p in [EXT / "controlled-writing-flags/SKILL.md",
                                           *sorted((EXT / "controlled-writing-flags/references").glob("*.md"))])
        rows = [l for l in legacy.split("\n") if l.startswith("| V") or l.startswith("- **")]
        self.assertGreaterEqual(len(rows), 24)
        for row in rows:
            self.assertIn(row, ported)
        self.assertLess(len(norm(EXT / "controlled-writing-flags/SKILL.md").splitlines()), 70)


class RoundFormatTest(unittest.TestCase):
    GOOD = ("❓ **Q1** - **Scope**: what?\n\n➡️ Do A.\n\n---\n\n"
            "❓ **Q2** - **Order**: when?\n\n➡️ Do B.\n")

    def test_a_complete_round_passes(self):
        self.assertEqual(check_round.problems(self.GOOD), [])

    def test_a_question_without_a_recommendation_or_a_numbering_gap_fails(self):
        self.assertEqual(check_round.problems(self.GOOD.replace("➡️ Do B.", "")),
                         ["Q2 needs exactly one recommended answer"])
        self.assertTrue(check_round.problems(self.GOOD.replace("**Q2**", "**Q3**")))
        self.assertEqual(check_round.problems("just prose"), ["no question found"])

    def test_the_command_line_reports_the_exit_code(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder, "bad.md")
            bad.write_text("❓ **Q1** - **x**: y\n", encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", str(EXT / "grill-me/scripts/check_round.py"), str(bad)],
                                 capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(run.returncode, 1)
            self.assertIn("Q1", run.stdout)


class SteFlagsTest(unittest.TestCase):
    def flags(self, text, language="en"):
        return {flag for _, flag, _, _ in check_ste.check(text, language)}

    def test_english_flags(self):
        self.assertIn("V1", self.flags("Utilize the CLI to start the job."))
        self.assertIn("V2", self.flags("The service has been refactored."))
        self.assertIn("V8", self.flags("Set up the environment first."))
        self.assertIn("V9", self.flags("You perform validation of the input."))
        self.assertIn("V10", self.flags("Stop the job; start it again."))
        self.assertIn("V11", self.flags("This might possibly fail."))
        self.assertIn("V12", self.flags("The robust tool is seamless."))
        self.assertIn("V7", self.flags(" ".join(["word"] * 30) + "."))

    def test_clean_text_and_skipped_regions_pass(self):
        self.assertEqual(self.flags("Run the tests. Read the log."), set())
        text = "---\nname: x\n---\nRun `utilize --set-up` now.\n\n```\nUtilize the robust thing; has been done\n```\n"
        self.assertEqual(self.flags(text), set())
        self.assertEqual(self.flags("See https://example.org/utilize-robust now."), set())

    def test_procedure_lines_use_the_shorter_limit(self):
        twenty_two = " ".join(["word"] * 22)
        self.assertIn("V7", self.flags(f"1. {twenty_two}."))
        self.assertNotIn("V7", self.flags(f"{twenty_two}."))

    def test_paragraphs_over_six_sentences_are_flagged(self):
        self.assertIn("PARA", self.flags(" ".join(["Run it."] * 7)))
        self.assertNotIn("PARA", self.flags(" ".join(["Run it."] * 6)))

    def test_portuguese_flags(self):
        self.assertIn("V1", self.flags("Utilize a CLI para iniciar.", "pt"))
        self.assertIn("V8", self.flags("Dê uma olhada no log, ou dar uma olhada depois.", "pt"))
        self.assertIn("V9", self.flags("Vamos realizar a validação de entrada.", "pt"))
        self.assertIn("V12", self.flags("A ferramenta é poderosa e simples.", "pt"))
        self.assertIn("V12", self.flags("A ferramenta é simples.", "pt"))
        self.assertIn("V2", self.flags("O serviço tinha instalado a cópia.", "pt"))
        self.assertEqual(self.flags("Execute o script. Leia o log.", "pt"), set())

    def test_diff_mode_reports_only_the_prose_that_changed(self):
        old = "The robust tool utilizes it.\n\nRun the tests.\n"
        new = "The robust tool utilizes it.\n\nRun the tests. Utilize the log.\n"
        problems = check_ste.check(new, "en", check_ste.changed_lines(old, new))
        self.assertEqual({p[0] for p in problems}, {3})
        self.assertEqual(check_ste.check(new, "en", check_ste.changed_lines(new, new)), [])

    def test_the_command_line_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder, "a.md"), Path(folder, "b.md")
            a.write_text("Run the tests.\n", encoding="utf-8")
            b.write_text("Run the tests.\nUtilize the log.\n", encoding="utf-8")
            script = str(EXT / "controlled-writing-flags/scripts/check_ste.py")
            run = lambda *args: subprocess.run([sys.executable, "-B", script, *args], capture_output=True,
                                               text=True, encoding="utf-8")
            self.assertEqual(run("check", str(a)).returncode, 0)
            self.assertEqual(run("diff", str(a), str(b)).returncode, 1)
            self.assertEqual(run("diff", str(b), str(b)).returncode, 0)


if __name__ == "__main__":
    unittest.main()
