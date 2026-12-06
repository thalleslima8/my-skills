"""Synthetic release repositories and an in-process CLI runner for tests."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock
import atexit
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "core/scripts")]
from cli import ai_dev, distribution as dist

DISTRIBUTED = ("ai-dev", "adapters", "cli", "core")


def make_release(repo, version, *, marker="", moved=False):
    """Create or extend a synthetic release repository with one tag."""
    repo = Path(repo)
    repo.mkdir(exist_ok=True)
    git = lambda *a: subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "core.autocrlf=false", *a], check=True, capture_output=True)
    if not (repo / ".git").exists():
        git("init", "-q")
    for name in DISTRIBUTED:
        target = repo / name
        if target.is_dir():
            shutil.rmtree(target)
        if (ROOT / name).is_dir():
            shutil.copytree(ROOT / name, target, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(ROOT / name, target)
    manifest = repo / "core/manifest.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["version"] = version
    manifest.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    if marker:
        (repo / "core/marker.txt").write_text(marker, encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "-q", "--allow-empty", "-m", "release " + version + marker)
    git("tag", *(["-f"] if moved else []), "v" + version)
    return repo.as_uri()


_SHARED = {}
SOURCE = "https://release.example.invalid/my-skills"


def shared_release(version):
    """One read-only synthetic repository per version for the whole test run."""
    if version not in _SHARED:
        folder = tempfile.mkdtemp(prefix="ai-dev-release-")
        atexit.register(shutil.rmtree, folder, True)
        make_release(Path(folder) / "release", version)
        _SHARED[version] = Path(folder) / "release"
    return _SHARED[version]


class Cli:
    """Mixin: AI_DEV_HOME in a temp folder, file sources allowed, in-process runs."""

    def setup_home(self, testcase):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        testcase.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.source = SOURCE
        self.repo = None
        (self.home / "sources.json").write_text(json.dumps({"sources": [SOURCE]}))
        self.patches = [mock.patch.dict(os.environ, {"AI_DEV_HOME": str(self.home)}),
                        mock.patch.object(dist, "SCHEMES", ("https", "file"))]
        for patch in self.patches:
            patch.start()
            testcase.addCleanup(patch.stop)
        return self

    def route(self, repo):
        """Make the https source name a local repository (git rewrites the URL)."""
        self.repo = Path(repo)
        values = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{self.repo.as_uri()}.insteadOf",
                  "GIT_CONFIG_VALUE_0": SOURCE}
        patch = mock.patch.dict(os.environ, values)
        patch.start()
        self.patches.append(patch)

    def publish(self, version, *, fresh=False, **kwargs):
        """Use the shared repository, or a private one when the test changes tags."""
        if fresh or kwargs:
            self.route(self.base / "private")
            make_release(self.repo, version, **kwargs)
        elif self.repo is None:
            self.route(shared_release(version))
        else:
            make_release(self.repo, version, **kwargs)
        return self.source

    def trust(self, version):
        return dist.fetch(self.source, version, lambda commit, digest: True)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ai_dev.main(list(args))
        return code, out.getvalue(), err.getvalue()
