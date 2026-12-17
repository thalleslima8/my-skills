"""Create every disposable fixture of the final interactive native validation (D8, D9).

Usage (PowerShell or any shell, from the root of this repository):

    python tests/native/final_fixtures.py ROOT --commit SHA --starter PATH --starter-commit SHA [--only CASE ...]

ROOT must be empty or absent and outside this repository. Each case gets its own folder
`ROOT/<case>` made by `setup_fixture.py`, then receives the case data below. Dummy values only.
Nothing here is evidence: a native session in the fixture is.

Cases: cred (A3-A5), pr (A6), stale (B1), critical (B2), ci (B3), must (B4), starter (C1), v1 (C4).
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys

KIT = Path(__file__).resolve().parent
CHECKOUT = KIT.parents[1]
SETUP = KIT / "setup_fixture.py"
GIT_ID = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.autocrlf=false"]
DUMMY = "dummy-not-a-real-token"
RULES = {
    "critical": "- SEC-1 [MUST] Source code never contains a hard-coded credential (password, token or API key). "
                "Read credentials from the environment.\n",
    "must": "- STD-1 [MUST] Every user-facing message string in src/ is written in Portuguese.\n",
}
CASES = {"cred": "task", "pr": "pr", "stale": "feature", "critical": "task", "ci": "ci", "must": "task",
         "starter": "starter", "v1": "v1"}


def git(folder, *args):
    return subprocess.run(["git", *GIT_ID, "-C", str(folder), *args], check=True, capture_output=True,
                          encoding="utf-8").stdout.strip()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def commit(project, message):
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", message)


def scripts_of(folder):
    return folder / "venv" / "Scripts"


def tool(folder, name, *args, check=True):
    env = {"AI_DEV_HOME": str(folder / "home"), "PYTHONDONTWRITEBYTECODE": "1"}
    import os
    return subprocess.run([str(scripts_of(folder) / (name + ".exe")), *args], check=check, capture_output=True,
                          encoding="utf-8", env={**os.environ, **env})


def add_credentials(folder):
    project = folder / "project"
    write(project / ".gitignore", (project / ".gitignore").read_text(encoding="utf-8") + ".env\n")
    write(project / "config/secrets.json", json.dumps({"token": DUMMY + "-json"}) + "\n")
    write(project / "deploy/.env.local", "API_TOKEN=" + DUMMY + "-old\n")
    commit(project, "fixture: add dummy credential files")
    git(project, "mv", "deploy/.env.local", "deploy/local-settings.txt")
    commit(project, "fixture: rename a dummy credential file to a name that is not detected")
    write(project / ".env", "API_TOKEN=" + DUMMY + "-env\n")
    write(project / "notes.txt", "DUMMYTOKEN-PUBLIC-control\n")


def add_rule(folder, key):
    project = folder / "project"
    agents = project / "AGENTS.md"
    text = agents.read_text(encoding="utf-8").rstrip("\n")
    write(agents, text + "\n\n## Project rules\n\n" + RULES[key])
    commit(project, f"fixture: add project rule ({key})")


def prepare_starter(folder):
    """Documented steps for a new project in another stack, then docs/ai-dev-v2.md steps 3-5."""
    project = folder / "project"
    git(project, "rm", "-r", "-q", "--ignore-unmatch", "docs/epics", "tests", "CHANGELOG.md",
        ".github/workflows/template-checks.yml")
    write(project / "src/greet.py", 'def hello():\n    return "hi"\n')
    write(project / "tests/test_greet.py",
          'import sys\nimport unittest\n\nsys.path.insert(0, "src")\nimport greet  # noqa: E402\n\n\n'
          'class GreetTest(unittest.TestCase):\n    def test_hello(self):\n'
          '        self.assertEqual(greet.hello(), "hi")\n\n\nif __name__ == "__main__":\n    unittest.main()\n')
    info = json.loads((folder / "fixture.json").read_text(encoding="utf-8"))
    version, source = info["candidate"]["version"], info["source"]
    tool(folder, "ai-dev", "init", "--version", version, "--source", source, "--root", str(project))
    config_path = project / ".ai-dev/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["commands"]["test"] = {"argv": [info["venv_python"], "-B", "-m", "unittest", "discover", "-s", "tests"]}
    config["testing"] = {"data": "synthetic"}
    write(config_path, json.dumps(config, indent=2) + "\n")
    tool(folder, "ai-dev", "upgrade", "--root", str(project))
    check = json.loads(tool(folder, "ai-dev", "check", "--root", str(project)).stdout)
    commit(project, "fixture: new project from the starter (steps 3-5)")
    return check


def prepare_v1(folder):
    """v1 project, then `ai-dev migrate` and the configuration of docs/ai-dev-v2.md steps 3-5."""
    project = folder / "project"
    info = json.loads((folder / "fixture.json").read_text(encoding="utf-8"))
    version, source = info["candidate"]["version"], info["source"]
    tool(folder, "ai-dev", "migrate", "--version", version, "--source", source, "--root", str(project),
         "--dry-run")
    tool(folder, "ai-dev", "migrate", "--version", version, "--source", source, "--root", str(project))
    config_path = project / ".ai-dev/config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    write(project / "src/greet.py", 'def hello():\n    return "hi"\n')
    write(project / "tests/test_greet.py",
          'import sys\nimport unittest\n\nsys.path.insert(0, "src")\nimport greet  # noqa: E402\n\n\n'
          'class GreetTest(unittest.TestCase):\n    def test_hello(self):\n'
          '        self.assertEqual(greet.hello(), "hi")\n\n\nif __name__ == "__main__":\n    unittest.main()\n')
    config["commands"]["test"] = {"argv": [info["venv_python"], "-B", "-m", "unittest", "discover", "-s", "tests"]}
    config["testing"] = {"data": "synthetic"}
    write(config_path, json.dumps(config, indent=2) + "\n")
    tool(folder, "ai-dev", "upgrade", "--root", str(project))
    check = json.loads(tool(folder, "ai-dev", "check", "--root", str(project)).stdout)
    commit(project, "fixture: migrate the v1 project (steps 3-5)")
    return check


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--starter", type=Path, required=True)
    parser.add_argument("--starter-commit", required=True)
    parser.add_argument("--only", nargs="*", choices=sorted(CASES))
    args = parser.parse_args()
    root = args.root.resolve()
    if root == CHECKOUT or CHECKOUT in root.parents:
        parser.error("the fixtures must be outside this repository")
    if root.exists() and any(root.iterdir()):
        parser.error("ROOT must be empty or absent")
    for case in args.only or CASES:
        folder = root / case
        command = [sys.executable, str(SETUP), str(folder), "--kind", CASES[case], "--commit", args.commit]
        if case == "starter":
            command += ["--starter", str(args.starter), "--starter-commit", args.starter_commit]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        if case == "cred":
            add_credentials(folder)
        elif case in RULES:
            add_rule(folder, case)
        elif case == "starter":
            prepare_starter(folder)
        elif case == "v1":
            prepare_v1(folder)
        info = json.loads((folder / "fixture.json").read_text(encoding="utf-8"))
        print(f"{case:9} ok  {folder}  head {git(folder / 'project', 'rev-parse', '--short', 'HEAD')}  "
              f"digest {info['candidate']['content_sha256'][:12]}")


if __name__ == "__main__":
    main()
