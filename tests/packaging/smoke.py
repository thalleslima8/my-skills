"""Exercise the INSTALLED ai-dev package against a fixture release. Run with the venv's Python.

usage: smoke.py CHECKOUT_DIR
The package must come from site-packages, not from the checkout. The console script
is run for commands that need no network. A fixture release built from the checkout
replaces the real origin; git rewrites the https source to it, and this driver allows
the file scheme only inside this process. The real release acquisition over https
is not exercised.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

checkout = Path(sys.argv[1]).resolve()
import cli  # noqa: E402
from cli import ai_dev, distribution as dist  # noqa: E402

where = Path(cli.__file__).resolve()
assert "site-packages" in where.parts, f"cli was imported from {where}, not from the installed wheel"
assert checkout not in where.parents

SOURCE = "https://release.example.invalid/my-skills"
work = Path(tempfile.mkdtemp(prefix="ai-dev-smoke-"))
home, repo, project = work / "home", work / "release", work / "project"
for folder in (home, repo, project):
    folder.mkdir()
(home / "sources.json").write_text(json.dumps({"sources": [SOURCE]}))
os.environ.update(AI_DEV_HOME=str(home), GIT_CONFIG_COUNT="1",
                  GIT_CONFIG_KEY_0=f"url.{repo.as_uri()}.insteadOf", GIT_CONFIG_VALUE_0=SOURCE,
                  PYTHONDONTWRITEBYTECODE="1")
dist.SCHEMES = ("https", "file")


def git(*args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                    "-c", "core.autocrlf=false", *args], check=True, capture_output=True)


def release(version, marker=""):
    if not (repo / ".git").exists():
        git("init", "-q")
    for name in dist.DISTRIBUTED:
        target = repo / name
        if target.is_dir():
            shutil.rmtree(target)
        if (checkout / name).is_dir():
            shutil.copytree(checkout / name, target, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(checkout / name, target)
    manifest = repo / "core/manifest.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["version"] = version
    manifest.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    (repo / "core/marker.txt").write_text(marker, encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "-q", "--allow-empty", "-m", "release " + version)
    git("tag", "v" + version)


def run(*args, code=0):
    got = ai_dev.main(list(args) + ["--root", str(project)])
    assert got == code, f"{args}: exit {got}, expected {code}"


def capture(*args, code=0):
    from contextlib import redirect_stderr, redirect_stdout
    import io
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        got = ai_dev.main(list(args) + ["--root", str(project)])
    assert got == code, f"{args}: exit {got}, expected {code}\n{out.getvalue()}{err.getvalue()}"
    return out.getvalue(), err.getvalue()


release("9.0.0")
release("9.1.0", "newer")
for version in ("9.0.0", "9.1.0"):
    dist.fetch(SOURCE, version, lambda commit, digest: True)

capture("init", "--version", "9.0.0", "--source", SOURCE)
lock = json.loads((project / ".ai-dev/lock.json").read_text())
assert lock["version"] == "9.0.0"
out, _ = capture("check")
assert json.loads(out)["commit"] == lock["commit"]
_, err = capture("command", "test", code=2)
assert "test" in err
(project / "keep.txt").write_text("user file", encoding="utf-8")
capture("upgrade", "--to", "9.1.0", "--source", SOURCE, "--dry-run")
assert json.loads((project / ".ai-dev/lock.json").read_text())["version"] == "9.0.0"
capture("upgrade", "--to", "9.1.0", "--source", SOURCE)
assert json.loads((project / ".ai-dev/lock.json").read_text())["version"] == "9.1.0"
capture("rollback")
assert json.loads((project / ".ai-dev/lock.json").read_text())["version"] == "9.0.0"
assert (project / "keep.txt").read_text() == "user file"
print("packaged smoke test passed from", where)
shutil.rmtree(work, ignore_errors=True)
