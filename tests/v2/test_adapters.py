from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "adapters"))
from render import render, hooks, AGENTS, CLAUDE_TOOLS, ENTRIES


class AdapterTest(unittest.TestCase):
    def test_providers_share_identical_skill_assets(self):
        claude = render(["claude-code"])
        copilot = render(["github-copilot"])
        both = render(["github-copilot", "claude-code"])
        self.assertEqual(both, {**claude, **copilot})
        self.assertEqual(both, render(["claude-code", "github-copilot"]))

    def test_eight_roles_seven_entries_two_controls_and_no_collision(self):
        files = render(["claude-code"])
        self.assertEqual(sorted(p for p in files if p.startswith(".claude/agents/")),
                         sorted(f".claude/agents/v2-{name}.md" for name in AGENTS))
        typed = {p.split("/")[2] for p, b in files.items()
                 if p.endswith("/SKILL.md") and b"disable-model-invocation: true" in b.split(b"---")[1]}
        self.assertEqual(typed, {"v2-" + name for name in ENTRIES + ("approve", "stop")})
        self.assertEqual(len(ENTRIES), 7)
        self.assertEqual(render(["claude-code"]), files)

    def test_generated_references_resolve_and_no_procedure_is_copied(self):
        files = render(["claude-code"])
        for path, content in files.items():
            for target in re.findall(rb"`(\.claude/[A-Za-z0-9_./-]+\.md)`", content):
                self.assertIn(target.decode(), files, path)
        definitions = json.loads((ROOT / "core/workflows/entries.json").read_text())["entries"]
        for entry in definitions.values():
            for phase in entry["phases"]:
                for skill in phase["skills"]:
                    self.assertIn(f".claude/skills/v2-{skill}/SKILL.md", files)
        entry = files[".claude/skills/v2-feature/SKILL.md"].decode()
        self.assertNotIn(definitions["feature"]["phases"][0]["do"], entry)

    def test_role_tools_and_provider_limits(self):
        files = render(["claude-code", "github-copilot"])
        for name in AGENTS:
            header = files[f".claude/agents/v2-{name}.md"].decode().split("---")[1]
            self.assertIn("tools: " + CLAUDE_TOOLS[name], header.splitlines())
            self.assertEqual("Agent" in CLAUDE_TOOLS[name], name == "orchestrator")
            profile = files[f".github/agents/v2-{name}.agent.md"].decode()
            self.assertIn('tools: ["read", "search"]', profile)
            self.assertIn("UNVALIDATED", profile)
            self.assertIn("Never merge", profile)
        for name in ("analyst", "security"):
            self.assertNotIn("Write", CLAUDE_TOOLS[name])
            self.assertNotIn("Bash", CLAUDE_TOOLS[name])

    def test_models_and_extensions_come_from_the_project(self):
        files = render(["claude-code"], config={"models": {"developer": "sonnet"}, "extensions": ["humanizer"]})
        self.assertIn(b"model: sonnet", files[".claude/agents/v2-developer.md"])
        self.assertNotIn(b"model:", files[".claude/agents/v2-reviewer.md"])
        self.assertIn(".claude/skills/v2-humanizer/SKILL.md", files)
        self.assertNotIn(".claude/skills/v2-humanizer/SKILL.md", render(["claude-code"]))
        with self.assertRaises(ValueError):
            render(["claude-code"], config={"extensions": ["missing"]})

    def test_hooks_exist_for_claude_code_only(self):
        self.assertEqual(hooks(["github-copilot"]), {})
        found = hooks(["claude-code"])
        self.assertEqual(sorted(found), ["PostToolUse", "PreToolUse", "SubagentStart", "SubagentStop", "UserPromptExpansion", "UserPromptSubmit"])
        for entries in found.values():
            for entry in entries:
                for row in entry["hooks"]:
                    self.assertTrue(row["command"].startswith("ai-dev hook "))

    def test_generated_skill_name_matches_folder_and_leaves_legacy_alone(self):
        for path, content in render(["github-copilot"]).items():
            self.assertIn("v2-", path)
            if path.endswith("SKILL.md"):
                self.assertIn("name: " + Path(path).parent.name, content.decode().splitlines())
        with self.assertRaises(ValueError):
            render(["unknown"])
