from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
from cli import ai_dev, launcher
from support import Cli
from test_compositions import happy

VERSION = "2.0.0-dev"


class LaunchPlanTest(unittest.TestCase):
    """DA-022: the final plan, not the constants that build it, gives a session no Git path."""
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.plan = launcher.launch_plan(role="developer", project=base / "project", state_dir=base / "state",
                                         revision="e" * 40, scope=["README.md"], broker_script=base / "broker.py")

    def changed(self, **changes):
        return dict(self.plan, **changes)

    def test_the_plan_passes_and_allows_only_the_broker_tools(self):
        self.assertEqual(launcher.launch_errors(self.plan), [])
        self.assertEqual(self.plan["vcs"], "host-only")

    def test_a_plan_with_a_git_path_is_refused(self):
        argv = self.plan["argv"]
        at = argv.index("--allowedTools") + 1
        tools = argv.index("--tools") + 1
        mcp = json.loads(self.plan["files"]["mcp.json"])
        mcp["mcpServers"]["git"] = {"command": "git-mcp"}
        for plan in (
                self.changed(argv=argv[:at] + [argv[at] + ",Bash"] + argv[at + 1:]),
                self.changed(argv=argv[:at] + ["Bash(git:*)"] + argv[at + 1:]),
                self.changed(argv=argv[:tools] + ["Bash"] + argv[tools + 1:]),
                self.changed(argv=argv + ["--dangerously-skip-permissions"]),
                self.changed(argv=argv + ["--allowedTools", "Bash"]),
                self.changed(argv=argv + ["--settings", "settings.json"]),
                self.changed(argv=[a for a in argv if a != "--strict-mcp-config"]),
                self.changed(files={**self.plan["files"], "mcp.json": json.dumps(mcp)}),
                self.changed(files={**self.plan["files"], "settings.json": "{}"}),
                self.changed(vcs="session")):
            with self.subTest(plan=plan["argv"][1:], files=sorted(plan["files"])):
                self.assertTrue(launcher.launch_errors(plan))

    def test_the_mcp_config_path_and_the_broker_server_are_the_planned_ones(self):
        argv = self.plan["argv"]
        at = argv.index("--mcp-config") + 1

        def server(**changes):
            mcp = json.loads(self.plan["files"]["mcp.json"])
            mcp["mcpServers"]["broker"].update(changes)
            return self.changed(files={**self.plan["files"], "mcp.json": json.dumps(mcp)})

        broker = json.loads(self.plan["files"]["mcp.json"])["mcpServers"]["broker"]
        for plan in (self.changed(argv=argv[:at] + ["other/mcp.json"] + argv[at + 1:]),
                     server(command="bash"), server(args=["-c", "git push"]),
                     server(args=[broker["args"][0], "other/broker.json"]), server(env={"GIT_DIR": "x"}),
                     self.changed(state_dir=self.plan["cwd"]), self.changed(state_dir=None)):
            with self.subTest(plan=plan["argv"][at], files=plan["files"]["mcp.json"]):
                self.assertTrue(launcher.launch_errors(plan))

    def test_the_broker_config_names_the_planned_folders_and_a_scope_inside_the_project(self):
        def broker(**changes):
            document = dict(json.loads(self.plan["files"]["broker.json"]), **changes)
            return self.changed(files={**self.plan["files"], "broker.json": json.dumps(document)})

        for plan in (broker(scope=["../outside.txt"]), broker(scope=["/etc/passwd"]), broker(scope=["C:/x.txt"]),
                     broker(scope=[".git/config"]), broker(scope=["sub/.GIT/hooks/pre-commit"]),
                     broker(scope=["a\\b.txt"]), broker(scope=["./a.txt"]), broker(scope=[]), broker(scope="README.md"),
                     broker(project="elsewhere"), broker(state="elsewhere"), broker(role=""), broker(extra=1),
                     self.changed(files={**self.plan["files"], "broker.json": "not json"})):
            with self.subTest(broker=plan["files"]["broker.json"]):
                self.assertTrue(launcher.launch_errors(plan))
        self.assertEqual(launcher.launch_errors(broker(scope=["README.md", "src/a.py"])), [])
        with self.assertRaisesRegex(ValueError, "scope entry"):
            launcher.launch_plan(role="developer", project=self.plan["cwd"], state_dir=self.plan["state_dir"],
                                 revision="e" * 40, scope=["../x"], broker_script=self.plan["broker_script"])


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
        # No Git path in a session: broker tools only, Git through the host.
        self.assertEqual(argv[argv.index("--allowedTools") + 1].split(","), list(launcher.BROKER_TOOLS))
        self.assertEqual(plan["vcs"], "host-only")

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

    def simulate_delivery(self, code=0):
        script = self.env.base / "script.json"
        script.write_text(json.dumps(happy()))
        return self.cli("run", "delivery", "--simulate", str(script), code=code)

    def workflow(self, text, name="ci.yml"):
        folder = self.root / ".github" / "workflows"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
        return path

    def stored_run(self):
        (runs,) = (self.env.home / "runs").iterdir()
        return json.loads((runs / ".ai-dev-state" / "run.json").read_text(encoding="utf-8"))

    def test_each_invocation_reads_the_ci_mode_from_the_workflow_files_again(self):
        self.initialize()
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")  # the pull request filter needs it
        path = self.workflow("on:\n  push:\n    branches: ['flow/**']\n")
        self.assertEqual(self.simulate_delivery()["ci"], {"mode": "push", "may_have_no_run": False})
        self.workflow("on:\n  pull_request:\n    branches: [main]\n    paths: ['src/**']\n")
        self.assertEqual(self.simulate_delivery()["ci"], {"mode": "pull-request", "may_have_no_run": True})
        self.assertEqual(self.stored_run()["ci"], {"mode": "pull-request", "may_have_no_run": True})
        path.unlink()
        self.workflow("on: push\n", name="notes.txt")  # only .yml and .yaml files are workflows
        self.assertEqual(self.simulate_delivery()["ci"]["mode"], "none")
        self.assertEqual(self.stored_run()["ci"]["mode"], "none")

    def test_the_ci_mode_uses_the_default_branch_that_the_clone_records(self):
        self.initialize()
        self.workflow("on:\n  pull_request:\n    branches: [master]\n", name="ci.yaml")
        # No origin/HEAD: the host does not guess `main`, so the mode is unknown, never a false `none`.
        self.assertEqual(self.simulate_delivery()["ci"], {"mode": "unknown", "may_have_no_run": True})
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
        self.assertEqual(self.simulate_delivery()["ci"]["mode"], "pull-request")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        self.assertEqual(self.simulate_delivery()["ci"]["mode"], "none")

    def test_the_workflow_folder_limits_stop_the_run_before_any_state(self):
        self.initialize()
        folder = self.root / ".github" / "workflows"
        (folder / "dir.yml").mkdir(parents=True)  # a directory with a workflow name
        self.assertIn("not a regular file", self.simulate_delivery(code=2))
        (folder / "dir.yml").rmdir()
        for n in range(ai_dev.MAX_WORKFLOWS + 1):
            self.workflow("on: workflow_dispatch\n", name="w%03d.yml" % n)
        self.assertIn("over the read limit", self.simulate_delivery(code=2))
        self.assertFalse((self.env.home / "runs").exists())

    def test_a_linked_workflow_folder_stops_the_run(self):
        self.initialize()
        target = self.env.base / "outside"
        target.mkdir()
        (target / "ci.yml").write_text("on: push\n", encoding="utf-8")
        (self.root / ".github").mkdir()
        try:
            (self.root / ".github" / "workflows").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("this host cannot create symbolic links")
        self.assertIn("not a link", self.simulate_delivery(code=2))
        self.assertFalse((self.env.home / "runs").exists())

    def test_a_workflow_file_the_host_cannot_read_safely_stops_the_run_before_any_state(self):
        self.initialize()
        cases = (("x" * (ai_dev.MAX_WORKFLOW_BYTES + 1), "read limit"), (b"on: push\n\xff", "UTF-8"))
        for content, text in cases:
            with self.subTest(text=text):
                path = self.workflow(content)
                self.assertIn(text, self.simulate_delivery(code=2))
                path.unlink()
        self.assertFalse((self.env.home / "runs").exists())
        target = self.env.base / "outside.yml"
        target.write_text("on: push\n", encoding="utf-8")
        try:
            (self.root / ".github" / "workflows" / "linked.yml").symlink_to(target)
        except OSError:
            self.skipTest("this host cannot create symbolic links")
        self.assertIn("not a regular file", self.simulate_delivery(code=2))


if __name__ == "__main__":
    unittest.main()
