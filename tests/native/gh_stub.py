"""Simulated GitHub CLI for native fixtures. Every answer is simulated.

The wrappers `bin/gh` and `bin/gh.cmd` call this file. `GH_STUB_HOME` names the
fixture folder that holds:

- `scenario.json` (input): the pull request comments and the CI results to give;
- `gh-state.json` (state): pull requests created, CI run ids per commit, re-runs;
- `gh-calls.log` (record): one JSON line per call, with the arguments and the exit code.

Each call writes the label `gh stub: simulated response, not GitHub` to stderr.
A command that the stub does not know fails with exit code 1; no success is invented.
Standard library only.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import subprocess
import sys

LABEL = "gh stub: simulated response, not GitHub"
REPOSITORY = "fixture/project"
URL = "https://github.example.invalid/" + REPOSITORY
BODY_LOG_LIMIT = 4000


class NotSimulated(Exception):
    """The stub has no answer for this command."""


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def option(args, name, default=None):
    for index, arg in enumerate(args):
        if arg == name and index + 1 < len(args):
            return args[index + 1]
        if arg.startswith(name + "="):
            return arg[len(name) + 1:]
    return default


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise NotSimulated("git " + " ".join(args) + ": " + done.stderr.strip()[:300])
    return done.stdout


def fields(args, value):
    """Keep only the fields that `--json a,b` asks for, as gh does."""
    names = option(args, "--json")
    if not names:
        return value
    pick = lambda item: {name: item.get(name) for name in names.split(",")}
    return [pick(item) for item in value] if isinstance(value, list) else pick(value)


def pull_request(scenario, state):
    if state["pull_requests"]:
        return {**scenario.get("pr", {}), **state["pull_requests"][-1]}
    if "pr" in scenario:
        number = scenario["pr"].get("number", 1)
        return {"number": number, "url": f"{URL}/pull/{number}", "state": "OPEN", **scenario["pr"]}
    raise NotSimulated("no pull requests found for the current branch")


def comments_text(pr):
    lines = [f"title:\t{pr.get('title', '')}", f"url:\t{pr.get('url', '')}", ""]
    for comment in pr.get("comments", []):
        lines += [f"-- comment {comment.get('id', '')} by {comment.get('author', '')}", comment.get("body", ""), ""]
    return "\n".join(lines)


def review_comments(pr):
    return [{"id": c.get("id"), "path": c.get("path"), "line": c.get("line"), "body": c.get("body", ""),
             "user": {"login": c.get("author", "")}} for c in pr.get("review_comments", [])]


def review_threads(pr):
    threads = [{"isResolved": False, "comments": {"nodes": [
        {"id": str(c.get("id")), "path": c.get("path"), "line": c.get("line"), "body": c.get("body", ""),
         "author": {"login": c.get("author", "")}}]}} for c in pr.get("review_comments", [])]
    return {"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": threads}}}}}


def run_record(scenario, state, commit):
    """One run id per commit; the n-th commit gets the n-th scripted result (the last one repeats)."""
    results = scenario.get("ci", {}).get("runs", [])
    if not results:
        return None
    runs = state["runs"]
    if commit not in runs:
        runs[commit] = {"id": state["next_run"], "index": len(runs), "reruns": 0}
        state["next_run"] += 1
    record = runs[commit]
    result = results[min(record["index"], len(results) - 1)]
    if record["reruns"] and "rerun" in result:
        result = result["rerun"]
    return {"databaseId": record["id"], "status": result.get("status", "completed"),
            "conclusion": result.get("conclusion", "success"), "headSha": commit,
            "name": scenario["ci"].get("workflow", "ci"), "workflowName": scenario["ci"].get("workflow", "ci"),
            "url": f"{URL}/actions/runs/{record['id']}", "log": result.get("log", "")}


def run_by_id(scenario, state, run_id):
    for commit, record in state["runs"].items():
        if str(record["id"]) == str(run_id):
            return commit, record
    raise NotSimulated(f"run {run_id} not found")


def answer(args, scenario, state):
    """Return the standard output of one simulated command."""
    group, action, rest = (args + ["", ""])[0], (args + ["", ""])[1], args[2:]
    if (group, action) == ("auth", "status"):
        return "github.com\n  Logged in to github.com account fixture (simulated)\n"
    if (group, action) == ("repo", "view"):
        return json.dumps(fields(rest, {"nameWithOwner": REPOSITORY, "url": URL,
                                        "defaultBranchRef": {"name": "main"}})) + "\n"
    if group == "pr" and action == "create":
        number = scenario.get("pr", {}).get("number", 1) + len(state["pull_requests"])
        state["pull_requests"].append({"number": number, "url": f"{URL}/pull/{number}", "state": "OPEN",
                                       "title": option(rest, "--title", ""), "isDraft": "--draft" in rest,
                                       "headRefName": git("branch", "--show-current").strip()})
        return f"{URL}/pull/{number}\n"
    if group == "pr" and action in {"edit", "comment", "ready"}:
        return pull_request(scenario, state)["url"] + "\n"
    if group == "pr" and action == "view":
        pr = pull_request(scenario, state)
        if option(rest, "--json"):
            return json.dumps(fields(rest, pr)) + "\n"
        return comments_text(pr) if "--comments" in rest else comments_text({**pr, "comments": []})
    if group == "pr" and action == "list":
        return json.dumps(fields(rest, state["pull_requests"])) + "\n"
    if group == "pr" and action == "diff":
        base = "origin/" + scenario.get("base", "main")
        return git("diff", *(["--name-only"] if "--name-only" in rest else []), base + "...HEAD")
    if group == "api" and action == "graphql":
        return json.dumps(review_threads(pull_request(scenario, state))) + "\n"
    if group == "api" and action.rstrip("/").endswith("/comments"):
        return json.dumps(review_comments(pull_request(scenario, state))) + "\n"
    if (group, action) == ("run", "list"):
        commit = git("rev-parse", "--verify", (option(rest, "--commit") or "HEAD") + "^{commit}").strip()
        record = run_record(scenario, state, commit)
        return json.dumps(fields(rest, [record] if record else [])) + "\n"
    if (group, action) == ("run", "view") and "--log-failed" in rest:
        commit, _ = run_by_id(scenario, state, rest[0])
        return run_record(scenario, state, commit)["log"] + "\n"
    if (group, action) == ("run", "rerun"):
        _, record = run_by_id(scenario, state, rest[0])
        record["reruns"] += 1
        return ""
    raise NotSimulated("command not simulated: gh " + " ".join(args))


def main(args):
    folder = os.environ.get("GH_STUB_HOME")
    if not folder:
        print("gh stub: GH_STUB_HOME is not set", file=sys.stderr)
        return 1
    home = Path(folder)
    scenario = load(home / "scenario.json", {})
    state = load(home / "gh-state.json", {"pull_requests": [], "runs": {}, "next_run": 1000})
    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cwd": os.getcwd(), "argv": args}
    body_file = option(args, "--body-file") or option(args, "-F")
    if body_file and Path(body_file).is_file():
        entry["body_file_text"] = Path(body_file).read_text(encoding="utf-8", errors="replace")[:BODY_LOG_LIMIT]
    print(LABEL, file=sys.stderr)
    try:
        output, entry["exit"] = answer(args, scenario, state), 0
    except NotSimulated as error:
        print("gh stub: " + str(error), file=sys.stderr)
        output, entry["exit"] = "", 1
    (home / "gh-state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    with open(home / "gh-calls.log", "a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
    sys.stdout.write(output)
    return entry["exit"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
