from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts"), str(ROOT / "tests/v2")]
from cli.ai_dev import canonical, managed_digest
from runtime import migration_safe_path
from support import Cli


class CliTest(unittest.TestCase):
    VERSION = "2.0.0-dev"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.env = Cli().setup_home(self)
        self.env.publish(self.VERSION)
        self.env.trust(self.VERSION)

    def cmd(self, *args, exit_code=0, release=True):
        extra = ["--version", self.VERSION, "--source", self.env.source] if (
            release and args[0] in {"init", "migrate"}) else []
        code, out, err = self.env.run_cli(*args, *extra, "--root", str(self.project))
        self.assertEqual(code, exit_code, out + err)
        return json.loads(out) if exit_code == 0 else err

    def snapshot(self):
        return {p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*") if p.is_file()}

    def test_init_check_and_doctor(self):
        self.cmd("init")
        self.assertEqual(self.cmd("check")["managed_files"], 20)
        self.assertTrue(self.cmd("doctor")["installed"])
        self.assertEqual(sorted(p.name for p in (self.project / ".ai-dev").iterdir()),
                         ["config.json", "lock.json", "rollback.json"])

    def test_migrate_dry_run_and_apply_preserve_legacy(self):
        legacy = self.project / ".claude/commands/flow.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(b"old flow")
        (self.project / "AGENTS.md").write_bytes(b"project rule")
        before = self.snapshot()
        dry = self.cmd("migrate", "--dry-run")
        self.assertTrue(dry["changes"])
        self.assertEqual(self.snapshot(), before)
        self.cmd("migrate")
        self.assertTrue(all(self.snapshot()[p] == v for p, v in before.items()))
        self.cmd("rollback")
        for p, v in before.items():
            self.assertEqual(self.snapshot()[p], v)

    def test_adapter_add_rollback_and_check(self):
        self.cmd("init")
        self.cmd("adapter", "add", "github-copilot")
        self.assertEqual(self.cmd("check")["managed_files"], 28)
        self.cmd("rollback")
        self.assertEqual(self.cmd("check")["adapters"], ["claude-code"])

    def test_upgrade_preview_never_modifies_and_idempotent(self):
        self.cmd("init")
        before = self.snapshot()
        self.assertEqual(self.cmd("upgrade", "--dry-run")["changes"], [])
        self.assertEqual(self.cmd("upgrade")["changes"], [])
        self.assertEqual(self.snapshot(), before)

    def test_configuration_change_is_applied_by_upgrade_and_undone_by_rollback(self):
        self.cmd("init")
        config = self.project / ".ai-dev/config.json"
        doc = json.loads(config.read_text())
        doc["adapters"] = ["claude-code", "github-copilot"]
        config.write_text(json.dumps(doc))
        before = self.snapshot()
        self.assertEqual(self.cmd("check", exit_code=2).count("differ"), 1)
        self.assertTrue(self.cmd("upgrade", "--dry-run")["changes"])
        self.assertEqual(self.snapshot(), before)
        self.cmd("upgrade")
        self.assertEqual(self.cmd("check")["managed_files"], 28)
        self.cmd("rollback")
        after = self.snapshot()
        self.assertEqual({k: v for k, v in after.items()},
                         {k: v for k, v in before.items() if k != ".ai-dev/rollback.json"} | {
                             k: v for k, v in after.items() if k == ".ai-dev/rollback.json"})
        self.assertNotIn(".ai-dev/rollback.json", after)

    def test_refuses_collision_and_managed_drift(self):
        p = self.project / ".claude/agents/v2-reviewer.md"
        p.parent.mkdir(parents=True)
        p.write_text("unmanaged")
        self.assertIn("unmanaged", self.cmd("init", exit_code=2))
        p.unlink()
        self.cmd("init")
        p.write_text("changed")
        self.assertIn("changed", self.cmd("upgrade", exit_code=2))
        self.assertIn("changed file", self.cmd("rollback", exit_code=2))
        self.assertEqual(p.read_text(), "changed")

    def symlink(self, link, target, *, directory):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except OSError as error:
            # CI sets this variable so an unavailable symlink fails there.
            if getattr(error, "winerror", None) != 1314 or os.environ.get("AI_DEV_REQUIRE_SYMLINKS"):
                raise
            self.skipTest("NOT VALIDATED: no privilege to create symlinks (WinError 1314)")

    def refuses_redirect(self, create):
        with tempfile.TemporaryDirectory() as outside:
            create(self.project / ".claude", Path(outside))
            self.assertIn("symbolic", self.cmd("init", exit_code=2))
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_symlink_target_is_never_followed(self):
        self.refuses_redirect(lambda link, out: self.symlink(link, out, directory=True))

    @unittest.skipUnless(os.name == "nt", "junctions exist only on Windows")
    def test_junction_target_is_never_followed(self):
        import _winapi
        self.refuses_redirect(lambda link, out: _winapi.CreateJunction(str(out), str(link)))

    @unittest.skipUnless(os.name == "nt", "junctions exist only on Windows")
    def test_nested_junction_and_junction_root_are_refused(self):
        import _winapi
        with tempfile.TemporaryDirectory() as outside:
            (self.project / ".claude").mkdir()
            _winapi.CreateJunction(outside, str(self.project / ".claude/agents"))
            self.assertIn("symbolic", self.cmd("init", exit_code=2))
            self.assertEqual(list(Path(outside).iterdir()), [])
            linked_root = self.project / "linked-root"
            _winapi.CreateJunction(outside, str(linked_root))
            with self.assertRaisesRegex(ValueError, "trusted directory"):
                migration_safe_path(linked_root, "AGENTS.md")

    def test_traversal_is_refused(self):
        for bad in ("../x", "a/../../x", "/x", "C:/x", "a\\x", ""):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                migration_safe_path(self.project, bad)

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.project), "-c", "user.name=fixture",
                        "-c", "user.email=fixture@example.invalid", *args],
                       check=True, capture_output=True)

    def fresh_crlf_checkout(self):
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "true")
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        for name in self.snapshot():
            if not name.startswith(".git/"):
                (self.project / name).unlink()
        self.git("checkout", "-q", "--", ".")
        asset = (self.project / ".claude/agents/v2-reviewer.md").read_bytes()
        self.assertIn(b"\r\n", asset)

    def test_autocrlf_checkout_passes_check_upgrade_and_rollback(self):
        self.cmd("init")
        self.fresh_crlf_checkout()
        self.assertEqual(self.cmd("check")["managed_files"], 20)
        self.assertEqual(self.cmd("upgrade")["changes"], [])
        self.cmd("adapter", "add", "github-copilot")
        self.assertEqual(self.cmd("check")["managed_files"], 28)
        self.cmd("rollback")
        self.assertEqual(self.cmd("check")["managed_files"], 20)

    def test_rollback_after_autocrlf_checkout(self):
        self.cmd("init")
        self.fresh_crlf_checkout()
        self.cmd("rollback")
        self.assertFalse((self.project / ".claude/agents/v2-reviewer.md").exists())

    def test_real_edit_fails_after_autocrlf_checkout(self):
        self.cmd("init")
        self.fresh_crlf_checkout()
        asset = self.project / ".claude/agents/v2-reviewer.md"
        asset.write_bytes(asset.read_bytes() + b"local edit\r\n")
        self.assertIn("drift", self.cmd("check", exit_code=2))
        self.assertIn("changed", self.cmd("upgrade", exit_code=2))
        self.assertIn("changed file", self.cmd("rollback", exit_code=2))

    def test_binary_content_is_not_normalized(self):
        for binary in (b"a\0\r\nb", b"\xff\r\n"):
            self.assertEqual(canonical(binary), binary)
            self.assertNotEqual(managed_digest(binary), managed_digest(binary.replace(b"\r\n", b"\n")))
        self.assertNotEqual(managed_digest(b"a\rb"), managed_digest(b"a\nb"))
        self.cmd("init")
        asset = self.project / ".claude/agents/v2-reviewer.md"
        asset.write_bytes(asset.read_bytes().replace(b"\n", b"\r\n") + b"\0")
        self.assertIn("drift", self.cmd("check", exit_code=2))
