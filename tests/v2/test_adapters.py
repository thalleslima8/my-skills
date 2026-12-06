from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "adapters"))
from render import render, AGENTS


class AdapterTest(unittest.TestCase):
    def test_providers_share_identical_skill_assets(self):
        claude = render(["claude-code"])
        copilot = render(["github-copilot"])
        both = render(["github-copilot", "claude-code"])
        self.assertEqual(both, {**claude, **copilot})
        self.assertEqual(both, render(["claude-code", "github-copilot"]))
        self.assertEqual(len(both), 12 + 2 * len(AGENTS))

    def test_profiles_deny_write_shell_and_network_by_tool_allowlist(self):
        for path, content in render(["claude-code", "github-copilot"]).items():
            if "/agents/" in path:
                header = content.decode().split("---")[1]
                expected = ("tools: Read, Grep, Glob" if path.startswith(".claude/")
                            else 'tools: ["read", "search"]')
                self.assertIn(expected, header.splitlines())

    def test_generated_skill_name_matches_folder_and_leaves_legacy_alone(self):
        for path, content in render(["github-copilot"]).items():
            self.assertIn("v2-", path)
            if path.endswith("SKILL.md"):
                self.assertIn("name: " + Path(path).parent.name, content.decode().splitlines())
        with self.assertRaises(ValueError):
            render(["unknown"])
