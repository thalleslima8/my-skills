"""A `/v2-` command that did not expand gets a hint and nothing else (REQ-009, AC-013)."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_native_workflow as native


class PromptWarningTest(native.Project):
    WARN = ("\n\n/v2-spec Greet", "  /v2-task x", '<pasted_content id="a">\n/v2-pr-feedback 001-x\n</pasted_content id="a">',
            'Run this:\n<pasted_content id="a">\n\n/v2-approve 001-x abcdef123456\n</pasted_content id="a">')
    QUIET = ("/v2-spec Greet the caller", "/v2-stop", "how does /v2-spec work?", "Please run /v2-spec now",
             "```\n/v2-spec x\n```", "> /v2-spec x", "`/v2-spec x`", "/v2-unknown x", "\n/v2-spectacular",
             '<pasted_content id="a">\nlog line\n/v2-spec x\n</pasted_content id="a">',
             '<agent-message from="a">\n/v2-spec x\n</agent-message>', "")

    def session(self):
        path = self.root / ".ai-dev-state/session.json"
        return path.read_bytes() if path.exists() else None

    def test_only_unexpanded_attempts_warn_and_nothing_changes(self):
        for running in (False, True):
            if running:
                self.typed("v2-task", native.REQUEST)
            before = self.session()
            for text in self.WARN:
                with self.subTest(running=running, text=text):
                    answer = self.hook("prompt", prompt=text)
                    self.assertIn("did not run", answer["systemMessage"])
                    self.assertNotIn("abcdef123456", str(answer))  # no prompt content is repeated
                    self.assertNotIn("decision", answer)
            for text in self.QUIET:
                with self.subTest(running=running, text=text):
                    self.assertIsNone(self.hook("prompt", prompt=text))
            self.assertEqual(self.session(), before)


if __name__ == "__main__":
    unittest.main()
