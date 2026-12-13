from pathlib import Path
from unittest import mock
import copy
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
from cli import ai_dev, distribution as dist, project
from support import Cli, make_release

CORE = ROOT / "core"
OLD, NEW = "2.0.0-dev", "2.1.0"


class ProjectContractTest(unittest.TestCase):
    """Schemas, semantic rules and the command contract; no release needed."""

    def config(self, **changes):
        doc = project.default_config("https://example.invalid/x", "2.1.0", ["claude-code"])
        doc.update(changes)
        return doc

    def test_default_config_is_valid_and_commands_are_undefined(self):
        doc = project.validate_config(self.config(), CORE)
        self.assertEqual(doc["commands"], dict.fromkeys(project.COMMANDS))
        with self.assertRaisesRegex(ValueError, "not defined.*commands.test"):
            project.command_argv(doc, "test")

    def test_defined_command_is_structured_argv_with_defaults(self):
        doc = self.config()
        doc["commands"]["test"] = {"argv": ["python", "-m", "unittest"]}
        project.validate_config(doc, CORE)
        self.assertEqual(project.command_argv(doc, "test"),
                         {"argv": ["python", "-m", "unittest"], "cwd": ".", "timeout_seconds": 600})

    def test_commands_cannot_name_a_shell_or_escape_the_project(self):
        for command in ({"argv": ["bash", "-c", "make"]}, {"argv": ["C:\\Windows\\System32\\cmd.exe", "/c", "x"]},
                        {"argv": ["pwsh", "-Command", "x"]}, {"argv": ["make"], "cwd": "../x"},
                        {"argv": ["make"], "cwd": "/abs"}, {"argv": []}, {"argv": ["make"], "shell": True},
                        {"argv": ["make"], "timeout_seconds": 7200}, "make test"):
            doc = self.config()
            doc["commands"]["build"] = command
            with self.subTest(command=command), self.assertRaises(ValueError):
                project.validate_config(doc, CORE)

    def test_project_config_cannot_relax_policy(self):
        for path, value in ((("quality", "full_review"), False), (("quality", "delta_review"), False),
                            (("quality", "max_fix_rounds"), 3), (("approvals", "allow"), ["merge"]),
                            (("approvals", "require_human"), ["not-an-operation"]),
                            (("extensions",), ["plugin"]), (("workflow", "autonomy"), "unattended")):
            doc = self.config()
            target = doc
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                project.validate_config(doc, CORE)

    def test_ranges_credentials_and_unknown_fields_are_rejected(self):
        for change in (lambda d: d["framework"].update(version="^2.1"),
                       lambda d: d["framework"].update(version="latest"),
                       lambda d: d["framework"].update(source="https://u:pw@example.invalid/x"),
                       lambda d: d["framework"].update(source="git://example.invalid/x"),
                       lambda d: d.update(unknown=1), lambda d: d["adapters"].append("claude-code"),
                       lambda d: d.pop("commands")):
            doc = self.config()
            change(doc)
            with self.subTest(change=change), self.assertRaises(ValueError):
                project.validate_config(doc, CORE)

    def test_lock_must_be_sorted_and_complete(self):
        lock = {"format": 1, "source": "https://example.invalid/x", "version": "2.1.0",
                "commit": "a" * 40, "content_sha256": "b" * 64, "adapters": ["claude-code"],
                "adapter_versions": {"claude-code": "2.1.0"}, "extensions": [],
                "files": [{"path": "a", "sha256": "c" * 64}, {"path": "b", "sha256": "d" * 64}]}
        project.validate_lock(lock, CORE)
        for change in (lambda d: d["files"].reverse(), lambda d: d.pop("commit"),
                       lambda d: d.update(commit="v2"), lambda d: d.update(extra=1)):
            broken = copy.deepcopy(lock)
            change(broken)
            with self.subTest(change=change), self.assertRaises(ValueError):
                project.validate_lock(broken, CORE)


class ProjectLifecycleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = Cli().setup_home(self)
        self.env.publish(OLD, fresh=True)
        make_release(self.env.repo, NEW, marker="newer")
        self.env.trust(OLD)

    def project(self, name="p"):
        path = self.root / name
        path.mkdir(exist_ok=True)
        return path

    def run_ok(self, root, *args):
        code, out, err = self.env.run_cli(*args, "--root", str(root))
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def run_fail(self, root, *args):
        code, out, err = self.env.run_cli(*args, "--root", str(root))
        self.assertEqual(code, 2, out)
        return err

    def init(self, root, version=OLD):
        return self.run_ok(root, "init", "--version", version, "--source", self.env.source)

    def test_init_needs_a_cached_trusted_version_and_does_not_use_the_network(self):
        root = self.project()
        with mock.patch.object(dist, "acquire", side_effect=AssertionError("network used")):
            self.assertIn("ai-dev fetch 2.1.0", self.run_fail(
                root, "init", "--version", NEW, "--source", self.env.source))
            self.init(root)
        self.assertEqual(sorted(p.name for p in root.iterdir() if p.is_file()), ["AGENTS.md"])

    def test_lock_records_the_pin_and_check_works_offline(self):
        root = self.project()
        self.init(root)
        lock = json.loads((root / ".ai-dev/lock.json").read_text())
        pin = dist.cached_pin(self.env.source, OLD)
        self.assertEqual((lock["commit"], lock["content_sha256"], lock["version"]),
                         (pin["commit"], pin["content_sha256"], OLD))
        self.assertEqual(lock["adapter_versions"], {"claude-code": OLD})
        config = json.loads((root / ".ai-dev/config.json").read_text())
        self.assertEqual(config["commands"]["test"], None)
        with mock.patch.object(dist, "acquire", side_effect=AssertionError("network used")):
            self.assertEqual(self.run_ok(root, "check")["commit"], pin["commit"])
            self.assertIn("not defined", self.run_fail(root, "command", "test"))

    def test_command_reads_the_configured_argv(self):
        root = self.project()
        self.init(root)
        path = root / ".ai-dev/config.json"
        doc = json.loads(path.read_text())
        doc["commands"]["test"] = {"argv": ["python", "-m", "unittest"], "cwd": "tests"}
        path.write_text(json.dumps(doc))
        self.assertEqual(self.run_ok(root, "command", "test")["cwd"], "tests")

    def test_check_refuses_a_tampered_cache_lock_or_pin(self):
        root = self.project()
        self.init(root)
        lock_path = root / ".ai-dev/lock.json"
        original = lock_path.read_bytes()
        lock = json.loads(original)
        lock["commit"] = "0" * 40
        lock_path.write_text(json.dumps(lock))
        self.assertIn("trusted pin", self.run_fail(root, "check"))
        lock_path.write_bytes(original)
        cached = dist.verify_cached(lock["content_sha256"])
        (cached / "core/injected.py").write_text("print('x')")
        self.assertIn("does not match", self.run_fail(root, "check"))

    def test_two_projects_use_different_versions_at_the_same_time(self):
        first, second = self.project("a"), self.project("b")
        self.init(first)
        self.env.trust(NEW)
        self.init(second, NEW)
        self.assertEqual(self.run_ok(first, "check")["version"], OLD)
        self.assertEqual(self.run_ok(second, "check")["version"], NEW)
        self.assertEqual(self.run_ok(first, "check")["version"], OLD)

    def test_upgrade_dry_run_is_offline_and_real_upgrade_fetches_explicitly(self):
        root = self.project()
        self.init(root)
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.assertIn("ai-dev fetch 2.1.0", self.run_fail(
            root, "upgrade", "--to", NEW, "--dry-run"))
        with mock.patch.object(ai_dev, "terminal_confirmation", return_value=lambda *a: True):
            changes = self.run_ok(root, "upgrade", "--to", NEW)["changes"]
        self.assertIn(".ai-dev/lock.json", [c["path"] for c in changes])
        self.assertEqual(json.loads((root / ".ai-dev/lock.json").read_text())["version"], NEW)
        self.assertEqual(self.run_ok(root, "check")["version"], NEW)
        self.run_ok(root, "rollback")
        after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.assertEqual({k: v for k, v in after.items() if k.name != "rollback.json"},
                         {k: v for k, v in before.items() if k.name != "rollback.json"})
        self.assertEqual(self.run_ok(root, "check")["version"], OLD)

    def test_upgrade_without_confirmation_refuses_and_changes_nothing(self):
        root = self.project()
        self.init(root)
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        with mock.patch.object(ai_dev, "terminal_confirmation", return_value=None):
            self.assertIn("no trusted pin", self.run_fail(root, "upgrade", "--to", NEW))
        self.assertEqual({p: p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
        self.assertFalse((root / ".ai-dev/busy").exists())

    def test_format_1_manifest_migrates_atomically_and_rolls_back(self):
        root = self.project()
        shared = self.env.repo
        fw = ai_dev.framework(project.default_config(self.env.source, OLD, ["claude-code"]),
                              network=False)
        rendered = fw["render"](["claude-code"])
        for name, data in rendered.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(data)
        (root / "AGENTS.md").write_text("project rule")
        manifest = {"format": 1, "release": OLD, "adapters": ["claude-code"],
                    "files": {n: ai_dev.managed_digest(d) for n, d in rendered.items()}}
        (root / ".ai-dev").mkdir()
        (root / ".ai-dev/manifest.json").write_text(json.dumps(manifest))
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.assertIn("name the release", self.run_fail(root, "upgrade"))
        self.assertIn("legacy manifest", self.run_fail(root, "check"))
        dry = self.run_ok(root, "upgrade", "--to", OLD, "--source", self.env.source, "--dry-run")
        self.assertEqual({c["path"] for c in dry["changes"]},
                         {".ai-dev/manifest.json", ".ai-dev/config.json", ".ai-dev/lock.json",
                          ".claude/settings.json"})  # a release with native workflows adds its hooks
        self.assertEqual({p: p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
        self.run_ok(root, "upgrade", "--to", OLD, "--source", self.env.source)
        self.assertFalse((root / ".ai-dev/manifest.json").exists())
        self.assertEqual(self.run_ok(root, "check")["version"], OLD)
        self.run_ok(root, "rollback")
        after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.assertEqual(after, before)
        self.assertEqual((root / "AGENTS.md").read_text(), "project rule")
        self.assertTrue(shared.exists())

    def test_interrupted_transaction_blocks_writes_and_is_reported(self):
        root = self.project()
        self.init(root)
        (root / ".ai-dev/transaction.json").write_text("{}")
        self.assertTrue(self.run_ok(root, "doctor")["interrupted_transaction"])
        self.assertIn("interrupted", self.run_fail(root, "upgrade"))


if __name__ == "__main__":
    unittest.main()
