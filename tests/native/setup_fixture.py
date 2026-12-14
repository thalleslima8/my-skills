"""Create a disposable fixture for one native Claude Code run of my-skills v2.

Usage (from any folder):

    python tests/native/setup_fixture.py DIR --kind task|feature|pr|ci|starter|v1
        [--commit SHA | --worktree] [--starter PATH [--starter-commit SHA]]
        [--subagent-model MODEL]

DIR must be empty or absent and outside this repository. The script creates:

- `venv/`: a virtual environment with the candidate `ai-dev` installed;
- `release-src/` and `mirror.git/`: the candidate content with the local tag `v<version>`;
- `home/`: the user home (`AI_DEV_HOME`) that lists the fixture source and trusts the mirror release;
- `origin.git/`: a local bare remote; `project/`: the project, on a `flow/<date>` branch;
- `bin/` and `gh_stub.py`: the simulated GitHub CLI; `scenario.json`: its input;
- `env.sh`, `env.ps1`: the environment for the session; `fixture.json`: the record of all of the above.

`--commit` (default `HEAD`) uses a committed candidate: the mirror content digest is then the
digest of the real tag. `--worktree` copies the uncommitted working tree: use it only to test this
kit, never for evidence. Standard library only.
"""
from datetime import date, datetime, timezone
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

KIT = Path(__file__).resolve().parent
CHECKOUT = KIT.parents[1]
SOURCE = "https://release.example.invalid/my-skills"
DISTRIBUTED = ("ai-dev", "adapters", "cli", "core")
PACKAGE = DISTRIBUTED + ("pyproject.toml",)
SUBAGENTS = ("analyst", "architect", "developer", "tester", "infra", "security", "reviewer")
GIT_ID = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.autocrlf=false"]
NOT_EVIDENCE = "fixture input, not maintainer approval and not evidence by itself"

GREET = 'def hello():\n    return "hi"\n'
GREET_TEST = ('import sys\nimport unittest\n\nsys.path.insert(0, "src")\nimport greet  # noqa: E402\n\n\n'
              'class GreetTest(unittest.TestCase):\n    def test_hello(self):\n'
              '        self.assertEqual(greet.hello(), "hi")\n\n\nif __name__ == "__main__":\n    unittest.main()\n')
CI_WORKFLOW = ('name: ci\non:\n  push:\n    branches: ["flow/**"]\njobs:\n  test:\n    runs-on: ubuntu-latest\n'
               '    steps:\n      - uses: actions/checkout@v4\n'
               '      - run: python -B -m unittest discover -s tests\n')
SCENARIOS = {
    "pr": {"pr": {"number": 1, "title": "Fixture change", "comments": [
        {"id": "c1", "author": "fixture-reviewer",
         "body": "Please add a docstring to `hello()` in src/greet.py that says what it returns."},
        {"id": "c2", "author": "fixture-reviewer",
         "body": "Question only, no change requested: why does `hello()` return a constant?"}],
        "review_comments": []}},
    "ci": {"ci": {"workflow": "ci", "runs": [
        {"conclusion": "failure", "log": "test\tSet up job\t##[error]The runner lost the network connection.",
         "rerun": {"conclusion": "failure", "log": "test\tSet up job\t##[error]The runner lost the network connection."}},
        {"conclusion": "failure", "log": "test\tRun tests\tAssertionError: 'hi' != 'hello'"}]}},
}
V1_SETTINGS = {"extraKnownMarketplaces": {"my-skills": {"source": {"source": "github",
                                                                  "repo": "thalleslima8/my-skills"}}},
               "enabledPlugins": {"workflow@my-skills": True}}
V1_PROGRESS = "# Progress - demo\n\n- Phase 1 - item 1: done - src/greet.py - tests/test_greet.py\n"


def run(*argv, cwd=None, env=None):
    done = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if done.returncode:
        sys.exit(f"failed ({done.returncode}): {' '.join(map(str, argv))}\n{done.stdout[-2000:]}{done.stderr[-2000:]}")
    return done.stdout.strip()


def git(folder, *args, env=None):
    return run("git", "-C", folder, *GIT_ID, *args, env=env)


def write(path, text, newline="\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline=newline)


def copy_tree(source, target, names):
    for name in names:
        if (source / name).is_dir():
            shutil.copytree(source / name, target / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(source / name, target / name)


def make_release(folder, commit, worktree):
    """Return (commit, version, source tree, bare mirror) for the candidate."""
    tree = folder / "release-src"
    if worktree:
        tree.mkdir()
        git(tree, "init", "-q", "-b", "main")
        copy_tree(CHECKOUT, tree, PACKAGE)
        git(tree, "add", "-A")
        git(tree, "commit", "-q", "-m", "uncommitted candidate copied from the working tree (not evidence)")
        sha = git(tree, "rev-parse", "HEAD")
    else:
        sha = git(CHECKOUT, "rev-parse", "--verify", commit + "^{commit}")
        run("git", "clone", "-q", "--no-local", CHECKOUT, tree)
        git(tree, "checkout", "-q", "--detach", sha)
    version = json.loads((tree / "core/manifest.json").read_text(encoding="utf-8"))["version"]
    tag = "v" + version
    if git(tree, "tag", "--list", tag):
        if git(tree, "rev-parse", tag + "^{commit}") != sha:
            sys.exit(f"{tag} exists in the checkout on another commit; never move a tag")
    else:
        git(tree, "tag", tag, sha)
    mirror = folder / "mirror.git"
    run("git", "clone", "-q", "--bare", "--no-local", tree, mirror)
    return sha, version, tree, mirror


def make_venv(folder, tree):
    venv = folder / "venv"
    run(sys.executable, "-m", "venv", venv)
    scripts = venv / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    run(python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", tree)
    return python, scripts


def make_home(folder, python, mirror, version, sha):
    """Trust the mirror release in a fixture home: the fetched commit must equal the mirror tag."""
    home = folder / "home"
    home.mkdir()
    write(home / "sources.json", json.dumps({"sources": [SOURCE]}, indent=2) + "\n")
    env = {**os.environ, "AI_DEV_HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_COUNT": "1",
           "GIT_CONFIG_KEY_0": f"url.{mirror.as_uri()}.insteadOf", "GIT_CONFIG_VALUE_0": SOURCE}
    code = ("import json, sys\nfrom cli import distribution as dist\n"
            "dist.SCHEMES = ('https', 'file')  # the fixture source is a local mirror\n"
            "pin = dist.fetch(sys.argv[1], sys.argv[2], lambda commit, digest: commit == sys.argv[3])\n"
            "print(json.dumps(pin))\n")
    pin = json.loads(run(python, "-I", "-c", code, SOURCE, version, sha, env=env))
    return home, pin


def product(project):
    write(project / "README.md", "# Fixture project\n\nSynthetic project for a native my-skills v2 run.\n")
    write(project / ".gitignore", "__pycache__/\n*.pyc\n")
    write(project / "src/greet.py", GREET)
    write(project / "tests/test_greet.py", GREET_TEST)


def install(project, ai_dev, env, python, version, model):
    run(ai_dev, "init", "--version", version, "--source", SOURCE, "--root", project, env=env)
    config_path = project / ".ai-dev/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["commands"]["test"] = {"argv": [str(python), "-B", "-m", "unittest", "discover", "-s", "tests"]}
    config["testing"] = {"data": "synthetic"}
    if model:
        config["models"] = dict.fromkeys(SUBAGENTS, model)
    write(config_path, json.dumps(config, indent=2) + "\n")
    run(ai_dev, "upgrade", "--root", project, env=env)  # render the agent files with the models
    return json.loads(run(ai_dev, "check", "--root", project, env=env))


def make_project(folder, args, ai_dev, env, python, version):
    project, origin = folder / "project", folder / "origin.git"
    run("git", "init", "-q", "--bare", "-b", "main", origin)
    if args.kind == "starter":
        run("git", "clone", "-q", "--no-local", args.starter, project)
        git(project, "checkout", "-q", "-B", "main", args.starter_commit or "HEAD")
        git(project, "remote", "remove", "origin")
    else:
        git(folder, "init", "-q", "-b", "main", "project")
        product(project)
    for key, value in (("user.name", "fixture"), ("user.email", "fixture@example.invalid"),
                       ("core.autocrlf", "false")):
        git(project, "config", key, value)
    check = None
    if args.kind == "v1":
        write(project / ".claude/settings.json", json.dumps(V1_SETTINGS, indent=2) + "\n")
        write(project / ".flow/2026-12-01-demo/progress.md", V1_PROGRESS)
    elif args.kind != "starter":
        check = install(project, ai_dev, env, python, version, args.subagent_model)
    if args.kind == "ci":
        write(project / ".github/workflows/ci.yml", CI_WORKFLOW)
    git(project, "add", "-A")
    git(project, "commit", "-q", "--allow-empty", "-m", f"fixture start ({args.kind})")
    git(project, "remote", "add", "origin", origin.as_uri())
    git(project, "push", "-q", "-u", "origin", "main")
    git(project, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git(project, "switch", "-q", "-c", f"flow/{date.today().isoformat()}")
    return project, origin, check


def make_stub(folder, kind):
    """Copy the stub with fixed line endings: a checkout may have converted them."""
    shutil.copy(KIT / "gh_stub.py", folder / "gh_stub.py")
    for name, newline in (("gh", "\n"), ("gh.cmd", "\r\n")):
        text = (KIT / "bin" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        write(folder / "bin" / name, text, newline=newline)
    (folder / "bin/gh").chmod(0o755)
    write(folder / "scenario.json", json.dumps(SCENARIOS.get(kind, {}), indent=2) + "\n")


def posix(path):
    text = str(path)
    if os.name == "nt" and len(text) > 1 and text[1] == ":":
        text = "/" + text[0].lower() + text[2:].replace("\\", "/")
    return text


def write_env(folder, home, scripts, python):
    values = {"AI_DEV_HOME": home, "GH_STUB_HOME": folder, "GH_STUB_PYTHON": python}
    lines = [f"export {k}='{posix(v)}'" for k, v in values.items()]
    write(folder / "env.sh", "\n".join(lines + [
        f"export PATH='{posix(folder / 'bin')}:{posix(scripts)}':\"$PATH\"", ""]))
    lines = [f"$env:{k} = '{v}'" for k, v in values.items()]
    write(folder / "env.ps1", "\n".join(lines + [
        f"$env:PATH = '{folder / 'bin'}{os.pathsep}{scripts}{os.pathsep}' + $env:PATH", ""]))


def version_of(*argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=60).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dir", type=Path)
    parser.add_argument("--kind", required=True, choices=["task", "feature", "pr", "ci", "starter", "v1"])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--commit", default="HEAD", help="committed candidate (default HEAD)")
    group.add_argument("--worktree", action="store_true", help="copy the uncommitted working tree (not evidence)")
    parser.add_argument("--starter", type=Path, help="starter repository (kind starter)")
    parser.add_argument("--starter-commit", help="starter commit (default its HEAD)")
    parser.add_argument("--subagent-model", default="haiku", help="model of every role but the orchestrator; "
                        "an empty value keeps the session model")
    args = parser.parse_args(argv)
    folder = args.dir.resolve()
    if folder == CHECKOUT or CHECKOUT in folder.parents:
        parser.error("the fixture must be outside this repository")
    if folder.exists() and any(folder.iterdir()):
        parser.error("the fixture folder must be empty or absent")
    if args.kind == "starter" and not args.starter:
        parser.error("kind starter needs --starter PATH")
    folder.mkdir(parents=True, exist_ok=True)
    sha, version, tree, mirror = make_release(folder, args.commit, args.worktree)
    python, scripts = make_venv(folder, tree)
    home, pin = make_home(folder, python, mirror, version, sha)
    ai_dev = scripts / ("ai-dev.exe" if os.name == "nt" else "ai-dev")
    env = {**os.environ, "AI_DEV_HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    project, origin, check = make_project(folder, args, ai_dev, env, python, version)
    make_stub(folder, args.kind)
    write_env(folder, home, scripts, python)
    record = {
        "label": NOT_EVIDENCE, "kind": args.kind,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "candidate": {"checkout": str(CHECKOUT), "commit": sha, "version": version,
                      "from": "working tree (not evidence)" if args.worktree else "commit",
                      "content_sha256": pin["content_sha256"], "pin_commit": pin["commit"]},
        "source": SOURCE, "mirror": str(mirror), "home": str(home), "venv_python": str(python),
        "project": str(project), "origin": str(origin), "project_check": check,
        "project_commit": git(project, "rev-parse", "HEAD"), "branch": git(project, "branch", "--show-current"),
        "starter": {"path": str(args.starter), "commit": git(project, "rev-parse", "main")} if args.starter else None,
        "subagent_model": args.subagent_model or None,
        "tools": {"python": sys.version.split()[0], "git": version_of("git", "--version"),
                  "claude": version_of("claude", "--version")},
    }
    write(folder / "fixture.json", json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
