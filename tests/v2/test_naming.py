"""Naming convention and reference integrity of the shipped components.

No language detection: technical terms and multilingual fixtures must not fail.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEBAB = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
ALIASES = {"arquiteto": "architect"}
# Commands of the harness or of another tool that shipped text can name.
EXTERNAL = {"clear", "compact", "init"}
# Names that a file quotes as examples of commands in a consumer project.
EXAMPLES = {"plugins/workflow/skills/migrate-legacy-claude/SKILL.md": {"dev", "test"}}


def text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def frontmatter_name(path):
    found = re.match(r"---\n.*?^name: *(\S+)$.*?\n---\n", text(path), re.S | re.M)
    return found and found.group(1)


def components():
    """Yield (path, name) for each shipped skill, agent and command."""
    for base in ("plugins", "core/skills", "core/extensions"):
        for path in (ROOT / base).rglob("SKILL.md"):
            yield path, path.parent.name
    for path in (ROOT / "plugins").rglob("*.md"):
        if path.parent.name in ("agents", "commands"):
            yield path, path.stem
    for base in ("core/agents", "core/workflows"):
        for path in (ROOT / base).glob("*.json"):
            yield path, path.stem


class NamingTest(unittest.TestCase):
    def test_names_are_kebab_case_and_match_the_declared_name(self):
        for path, name in components():
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertIsNotNone(KEBAB.fullmatch(name))
                if path.suffix == ".md" and path.parent.name != "commands":
                    self.assertEqual(frontmatter_name(path), name)

    def test_a_deprecated_alias_has_the_body_of_its_canonical_file(self):
        for kind in ("agents", "commands"):
            for old, new in ALIASES.items():
                with self.subTest(kind=kind, alias=old):
                    base = ROOT / "plugins/workflow" / kind
                    self.assertEqual(text(base / f"{old}.md").split("\n---\n", 1)[1],
                                     text(base / f"{new}.md").split("\n---\n", 1)[1])

    def test_each_slash_command_in_a_shipped_prompt_exists(self):
        known = {name for path, name in components()
                 if path.parent.name == "commands" or path.name == "SKILL.md"}
        # The adapter adds the v2- prefix to entries, skills and roles (adapters/render.py).
        entries = json.loads(text(ROOT / "core/workflows/entries.json"))["entries"]
        known |= {f"v2-{name}" for name in [*entries, "approve", "stop"]}
        known |= {f"v2-{name}" for _, name in components()}
        command = re.compile(r"`/([a-z][a-z0-9-]*)[` ]")
        for base in ("plugins", "core"):
            for path in (ROOT / base).rglob("*.md"):
                where = path.relative_to(ROOT).as_posix()
                for name in command.findall(text(path)):
                    with self.subTest(path=where, command=name):
                        self.assertIn(name, known | EXTERNAL | EXAMPLES.get(where, set()))


if __name__ == "__main__":
    unittest.main()
