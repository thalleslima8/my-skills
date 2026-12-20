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
# design-an-interface has one section that applies only with the v1 plugin and says so once.
V1_SECTIONS = {"core/extensions/design-an-interface/SKILL.md"}
# docs/v2/defect-backlog.md D-19.
KNOWN_UNRESOLVED = {"grill-me"}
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

    def test_a_deprecated_alias_differs_only_in_name_and_description(self):
        def significant(path, old, new):
            head, body = text(path).split("\n---\n", 1)
            kept = [line for line in head.split("\n") if not line.startswith(("name:", "description:"))]
            return kept, body

        for kind in ("agents", "commands"):
            for old, new in ALIASES.items():
                with self.subTest(kind=kind, alias=old):
                    base = ROOT / "plugins/workflow" / kind
                    self.assertEqual(significant(base / f"{old}.md", old, new), significant(base / f"{new}.md", old, new))

    def test_each_slash_command_exists_in_its_surface(self):
        v1 = {name for path, name in components()
              if "plugins" in path.parts and (path.parent.name == "commands" or path.name == "SKILL.md")}
        # The adapter adds the v2- prefix to entries, skills, extensions and roles (adapters/render.py).
        entries = json.loads(text(ROOT / "core/workflows/entries.json"))["entries"]
        v2 = {f"v2-{name}" for name in [*entries, "approve", "stop"]}
        v2 |= {f"v2-{name}" for path, name in components() if "core" in path.parts}
        command = re.compile(r"`/([a-z][a-z0-9-]*)[` ]")
        for base in ("plugins", "core"):
            for path in (ROOT / base).rglob("*.md"):
                where = path.relative_to(ROOT).as_posix()
                for line in text(path).split("\n"):
                    for name in command.findall(line):
                        known = (v1 if base == "plugins" else v2) | EXTERNAL | EXAMPLES.get(where, set())
                        # Shared text can name a v1 command when it says that it is a v1 command.
                        if base == "core" and ("v1" in line or "legacy" in line or where in V1_SECTIONS):
                            known |= v1
                        if base == "core":
                            known |= KNOWN_UNRESOLVED
                        with self.subTest(path=where, command=name):
                            self.assertIn(name, known)

    def test_each_agent_call_in_a_plugin_names_an_agent_that_exists(self):
        agents = {path.stem for path in (ROOT / "plugins/workflow/agents").glob("*.md")}
        known = agents | {f"workflow:{name}" for name in agents} | {"general-purpose"}
        calls = re.compile(r'subagent_type: *("[^)\n,]*)')
        for path in (ROOT / "plugins").rglob("*.md"):
            for found in calls.findall(text(path)):
                for name in re.findall(r'"([^"]+)"', found):
                    with self.subTest(path=path.relative_to(ROOT).as_posix(), agent=name):
                        self.assertIn(name, known)

    def test_the_mediators_are_called_by_their_qualified_name(self):
        # A project agent with the same name takes the short name.
        short = re.compile(r'subagent_type:[^)\n]*"(architect|analyst|arquiteto)"')
        for path in (ROOT / "plugins").rglob("*.md"):
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertIsNone(short.search(text(path)))


if __name__ == "__main__":
    unittest.main()
