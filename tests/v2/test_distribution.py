from pathlib import Path
from unittest import mock
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts")]
from cli import ai_dev, distribution as dist


class DistributionTest(unittest.TestCase):
    """E15 acquisition with a synthetic local repository; no network."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.repo = self.base / "release"
        self.repo.mkdir()
        self.git("init", "-q")
        self.release("1.0.0", "first")
        self.release("1.1.0", "second")
        self.source = self.repo.as_uri()
        for patch in (mock.patch.dict(os.environ, {"AI_DEV_HOME": str(self.base / "home")}),
                      mock.patch.object(dist, "SCHEMES", ("https", "file"))):
            patch.start()
            self.addCleanup(patch.stop)
        self.allow(self.source)

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t",
                        "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", *args],
                       check=True, capture_output=True)

    def release(self, version, text, tag=("tag",)):
        (self.repo / "core").mkdir(exist_ok=True)
        (self.repo / "core/manifest.json").write_text(json.dumps({"version": version}))
        (self.repo / "core/rule.md").write_text(text)
        (self.repo / "outside.txt").write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)
        self.git(*tag, "v" + version)

    def allow(self, *sources):
        (self.base / "home").mkdir(exist_ok=True)
        (self.base / "home/sources.json").write_text(json.dumps({"sources": list(sources)}))

    def yes(self, commit, digest):
        return True

    def test_first_use_needs_confirmation_then_works_offline(self):
        with self.assertRaisesRegex(ValueError, "no trusted pin"):
            dist.fetch(self.source, "1.0.0")
        with self.assertRaisesRegex(ValueError, "no trusted pin"):
            dist.fetch(self.source, "1.0.0", lambda *a: False)
        self.assertFalse((self.base / "home/trust.json").exists())
        self.assertFalse((self.base / "home/cache").exists())
        first = dist.fetch(self.source, "1.0.0", self.yes)
        with mock.patch.object(dist, "acquire", side_effect=AssertionError("network used")):
            again = dist.fetch(self.source, "1.0.0")
        self.assertEqual((again["commit"], again["network"]), (first["commit"], False))
        cached = dist.verify_cached(first["content_sha256"])
        self.assertTrue((cached / "core/rule.md").is_file())
        self.assertFalse((cached / "outside.txt").exists())

    def test_two_versions_are_cached_side_by_side(self):
        pins = [dist.fetch(self.source, v, self.yes) for v in ("1.0.0", "1.1.0")]
        texts = [(dist.verify_cached(p["content_sha256"]) / "core/rule.md").read_text()
                 for p in pins]
        self.assertEqual(texts, ["first", "second"])

    def test_changed_cache_and_moved_tag_are_refused(self):
        pin = dist.fetch(self.source, "1.0.0", self.yes)
        cached = dist.verify_cached(pin["content_sha256"])
        (cached / "core/extra.py").write_text("x")
        with self.assertRaisesRegex(ValueError, "does not match"):
            dist.fetch(self.source, "1.0.0")
        (cached / "core/extra.py").unlink()
        self.release("1.0.0", "moved", tag=("tag", "-f"))
        self.assertFalse(dist.fetch(self.source, "1.0.0")["network"])
        os.rename(cached, cached.with_name("gone"))
        with self.assertRaisesRegex(ValueError, "tag may have moved"):
            dist.fetch(self.source, "1.0.0", self.yes)

    def test_sources_versions_and_manifest_are_checked(self):
        self.allow()
        with self.assertRaisesRegex(ValueError, "allow list"):
            dist.fetch(self.source, "1.0.0", self.yes)
        for source in ("git://example.invalid/x", "https://u@example.invalid/x"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "plain https"):
                dist.check_source(source)
        self.allow(self.source)
        with self.assertRaisesRegex(ValueError, "exact version"):
            dist.fetch(self.source, "latest", self.yes)
        self.git("tag", "v9.0.0")
        with self.assertRaisesRegex(ValueError, "different versions"):
            dist.fetch(self.source, "9.0.0", self.yes)

    def test_links_and_unsafe_paths_are_refused(self):
        blob = subprocess.run(["git", "-C", str(self.repo), "hash-object", "-w", "--stdin"],
                              input=b"rule.md", capture_output=True, check=True).stdout.decode()
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob.strip()},core/link")
        self.git("commit", "-q", "-m", "link")
        self.git("tag", "-f", "v1.1.0")
        with self.assertRaisesRegex(ValueError, "link or submodule"):
            dist.fetch(self.source, "1.1.0", self.yes)
        for names in (["core/../x"], ["core/NUL.txt"], ["core/a."], ["core/a b"], ["docs/x"],
                      ["core/A.md", "core/a.md"], ["core/D/x", "core/d/y"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                dist.check_paths(names)

    def test_command_refuses_first_use_without_a_terminal(self):
        run = subprocess.run(
            [sys.executable, "-B", str(ROOT / "ai-dev"), "fetch", "1.0.0", "--source",
             "https://example.invalid/not-allowed"], capture_output=True, text=True,
            input="y\n")
        self.assertEqual(run.returncode, 2)
        self.assertIn("allow list", run.stderr)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertIsNone(ai_dev.terminal_confirmation())


if __name__ == "__main__":
    unittest.main()
