from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
from support import Cli
from test_compositions import happy

VERSION = "2.0.0-dev"


class RunCommandTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        self.env = Cli().setup_home(self)
        self.env.publish(VERSION)
        self.env.trust(VERSION)

    def cli(self, *args, code=0):
        got, out, err = self.env.run_cli(*args, "--root", str(self.root))
        self.assertEqual(got, code, out + err)
        return json.loads(out) if code == 0 else err

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        *args], check=True, capture_output=True)

    def initialize(self, commit=True):
        self.cli("init", "--version", VERSION, "--source", self.env.source)
        if commit:
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "fixture")

    def test_every_capability_is_disabled_by_default_and_doctor_shows_it(self):
        self.initialize()
        capabilities = self.cli("doctor")["capabilities"]
        self.assertEqual(set(capabilities.values()), {"disabled"})
        self.assertEqual(set(capabilities), {"native-broker", "docker-runner", "approval-signing"})
        (self.env.home / "capabilities.json").write_text(json.dumps({"native-broker": "yes"}))
        self.assertIn("invalid capabilities", self.cli("doctor", code=2))

    def test_native_run_is_refused_and_the_dry_run_plan_has_no_bypass_flag(self):
        self.initialize()
        self.assertIn("disabled", self.cli("run", "delivery", code=2))
        plan = self.cli("run", "delivery", "--dry-run")["launch_plan"]
        argv = plan["argv"]
        for flag, value in (("--setting-sources", ""), ("--tools", ""), ("--permission-mode", "dontAsk")):
            self.assertEqual(argv[argv.index(flag) + 1], value)
        self.assertIn("--strict-mcp-config", argv)
        self.assertFalse(any("dangerously" in a or "bypass" in a.lower() for a in argv))
        self.assertEqual(plan["files"], ["broker.json", "mcp.json"])
        self.assertTrue(plan["one_session_per_role"])

    def test_run_needs_an_initialized_project_with_a_revision(self):
        self.assertIn("not initialized", self.cli("run", "delivery", code=2))
        self.initialize(commit=False)
        self.assertIn("Git revision", self.cli("run", "delivery", "--dry-run", code=2))

    def test_simulated_run_uses_the_pinned_engine_and_resumes_from_stored_state(self):
        self.initialize()
        script = self.env.base / "script.json"
        data = happy()
        for name in ("check-evidence",):
            data[name]["gate"]["evidence"]["revision"] = "@revision"
        script.write_text(json.dumps(data))
        first = self.cli("run", "delivery", "--simulate", str(script))
        self.assertEqual(first["stages"], ["check-evidence", "checkpoint"])
        self.assertEqual(self.cli("run", "delivery", "--simulate", str(script))["stages"], [])
        runs = list((self.env.home / "runs").iterdir())
        self.assertEqual(len(runs), 1)
        self.assertFalse(runs[0].resolve().is_relative_to(self.root.resolve()))

    def test_simulation_cannot_pass_a_blocked_gate(self):
        self.initialize()
        data = happy()
        data["check-evidence"]["gate"]["evidence"]["criteria"] = []
        script = self.env.base / "script.json"
        script.write_text(json.dumps(data))
        self.assertIn("mandatory criterion", self.cli("run", "delivery", "--simulate", str(script), code=2))


if __name__ == "__main__":
    unittest.main()
