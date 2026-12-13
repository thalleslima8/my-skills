"""Decide harness hook events. Deny by default while a run is active.

`pre_tool` is the enforced control: the harness refuses the tool call. It does not
sandbox the project commands that `ai-dev flow verify` runs, and it applies only
while the harness loads the project hooks.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shlex

import flowpolicy
import workflow

FREE_TOOLS = {"TodoWrite", "TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskOutput", "TaskStop",
              "AskUserQuestion", "Skill", "ToolSearch", "WebFetch", "WebSearch", "BashOutput", "KillShell",
              "ExitPlanMode", "EnterPlanMode", "SubagentStop"}
READ_TOOLS = {"Read", "Grep", "Glob", "LS", "NotebookRead"}
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
AGENT_TOOLS = {"Agent", "Task"}
SECRET_FILE = re.compile(r"(?i)(^|/)(\.env(\.(?!example$|sample$|template$)[^/]*)?|id_(rsa|ed25519|ecdsa)|"
                         r"[^/]*\.(pem|key|pfx|p12)|credentials(\.json)?|secrets?\.(json|ya?ml)|\.netrc|\.npmrc)$")
PROTECTED = re.compile(r"(?i)(^|/)((\.git|\.ai-dev|\.ai-dev-state|\.claude|\.vscode|\.devcontainer)(/|$)|\.mcp\.json$)")
PRODUCT_ROLES = {"v2-developer", "v2-infra"}
READ_GIT = {"status", "diff", "log", "show", "rev-parse", "ls-files", "merge-base", "branch"}
DELIVERY_GIT = READ_GIT | {"add", "commit", "push", "fetch"}
READ_GH = {("pr", "view"), ("pr", "checks"), ("pr", "diff"), ("run", "list"), ("run", "view"), ("run", "watch"),
           ("auth", "status"), ("repo", "view"),
           ("api",)}
MAIN_FLOW = {"status", "next", "diff", "select", "attach", "round", "fix", "block", "diagnose", "triage",
             "verify", "classify", "deliver", "ci", "rerun", "branch", "usage"}
SUB_FLOW = {"status", "diff", "verify", "classify"}


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "my-skills v2: " + reason}}


def relative_to_root(root, value):
    """Project-relative POSIX path, or None when the target is outside the project."""
    path = Path(value)
    if not path.is_absolute():
        path = Path(root) / path
    target = Path(os.path.realpath(path))
    base = Path(os.path.realpath(root))
    try:
        return target.relative_to(base).as_posix()
    except ValueError:
        return None


def pre_tool(root, event):
    state, _ = workflow.load(root)
    if not state or state["status"] != "active":
        return None
    tool, data = event.get("tool_name", ""), event.get("tool_input") or {}
    role = event.get("agent_type")
    if tool in READ_TOOLS:
        keys = ["file_path", "path", "notebook_path", "glob"] + (["pattern"] if tool == "Glob" else [])
        for key in keys:
            name = str(data.get(key) or "")
            if name and names_secret(name):
                return deny("credential files are not read during a run: " + name)
        return None
    if tool in FREE_TOOLS:
        return None
    if event.get("permission_mode") == "bypassPermissions":
        return deny("permission bypass mode is not a supported safeguard; restart without it")
    try:
        if tool in WRITE_TOOLS:
            reason = write_reason(root, state, role, data.get("file_path") or data.get("notebook_path"))
        elif tool == "Bash":
            reason = shell_reason(root, state, role, str(data.get("command") or ""))
        elif tool in AGENT_TOOLS:
            reason = agent_reason(state, role, data)
        else:
            reason = f"the tool {tool} is not available during a run (deny by default)"
    except (ValueError, OSError) as error:
        reason = f"the request cannot be checked: {error}"
    return deny(reason) if reason else None


def write_reason(root, state, role, value):
    if not value:
        return "the write names no file"
    name = relative_to_root(root, value)
    if name is None:
        return "writes stay inside the project"
    if PROTECTED.search(name) or SECRET_FILE.search(name):
        return "protected file: " + name
    phase = workflow.phase_of(state)
    spec = "specs/" + state["spec_id"] + "/" if state.get("spec_id") else "specs/"
    if phase["writes"] == "none":
        # Evidence and checklist notes. The approval digest protects the approved sections.
        if role is None and state["entry"] != "review" and state.get("spec_id") and name.startswith(spec):
            return None
        return f"the {state['phase']} phase does not change files"
    if name.startswith("specs/"):
        if role not in {None, "v2-architect", "v2-analyst"}:
            return "specification files belong to the orchestrator during a run"
        return None if name.startswith(spec) else "this run writes only " + spec
    if phase["writes"] != "product":
        return f"G1: no product change in the {state['phase']} phase"
    if "blocker" in state:
        return "the run is blocked: " + state["blocker"]
    if role not in PRODUCT_ROLES:
        return "product files are changed by v2-developer or v2-infra, not by " + (role or "the orchestrator")
    if not workflow.is_approved(root, state["spec_id"]):
        return "G1/G2: the specification changed after approval, or has no approval"
    if state.get("failure", {}).get("unclassified"):
        return "classify the failing test run first: ai-dev flow classify <new|A|B|C> <note>"
    if not workflow.scope_match(workflow.load_spec(root, state)["scope_paths"], name):
        return "outside the approved scope paths: " + name
    return None


def has_shell_syntax(command):
    """True when a POSIX shell would do more than run one program with these words.

    Text in single quotes is literal. In double quotes only `$` and the backtick act.
    """
    if "\n" in command or "\r" in command:
        return True
    quote, escaped, previous = "", False, " "
    for char in command:
        before, previous = previous, char
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = ""
            elif quote == '"' and char in "$`":
                return True
        elif char in "\"'":
            quote = char
        elif char in ";&|<>()`$\n\r{}*?[":
            return True
        elif (char == "~" and before in " \t=:") or (char == "#" and before in " \t"):
            return True
    return False


def names_secret(value):
    """True when a path, a `revision:path`, an `--option=path` or a file pattern names a credential file."""
    text = str(value).replace("\\", "/")
    for part in (text, text.split("=", 1)[-1], text.split("::", 1)[0], text.rsplit(":", 1)[-1]):
        if SECRET_FILE.search(part.rstrip(". ")) or SECRET_FILE.search(part.replace("*", "").replace("?", "")):
            return True
    return False


def file_arguments(argv):
    """The arguments that can name a file: the values of known free-text options are left out."""
    if argv[0] == "gh":
        text = {"--jq", "-q", "--title", "-t", "--body", "-b"}
    else:
        text = {"--grep"} | ({"-m", "--message"} if argv[1:2] == ["commit"] else set())
    result, skip = [], False
    for word in argv[1:]:
        if skip:
            skip = False
        elif word in text:
            skip = True
        elif word.split("=", 1)[0] not in text:
            result.append(word)
    return result


def shell_reason(root, state, role, command):
    if has_shell_syntax(command):
        return ("run one plain command from the project root: no `cd`, pipes, chaining, redirections, "
                "substitutions or unquoted wildcards and braces (quote them)")
    argv = shlex.split(command)
    if not argv:
        return "empty command"
    if argv[0] == "ai-dev":
        return ai_dev_reason(state, role, argv[1:])
    if argv[0] not in {"git", "gh"}:
        return "only ai-dev, git and gh run during a run; tests run through `ai-dev flow verify`"
    secret = [a for a in file_arguments(argv) if names_secret(a)]
    if secret:
        return "a command does not name a credential file: " + " ".join(secret)
    default = workflow.default_branch(root)
    branch = state["branch"] if state["branch"] and state["branch"] != default else None
    delivering = role is None and workflow.phase_of(state)["id"] == "deliver" and "blocker" not in state
    if argv[0] == "git":
        sub = argv[1] if len(argv) > 1 else ""
        if sub not in (DELIVERY_GIT if delivering else READ_GIT):
            return f"git {sub} is not allowed here"
        if sub == "branch" and argv[2:] != ["--show-current"]:
            return "only `git branch --show-current`"
        if sub in {"push", "commit"} and default is None:
            return "the default branch is unknown; ask the user to run `git remote set-head origin -a`"
        if sub in {"push", "commit"} and state["branch"] == default:
            return "never deliver on the default branch; use `ai-dev flow branch` before implementation"
    else:
        words = ("api",) if argv[1:2] == ["api"] else tuple(argv[1:3])
        if words in {("pr", "create"), ("pr", "edit")}:
            if not delivering or "delivery" not in state:
                return "a pull request is written after `ai-dev flow deliver` passes"
            if words[1] == "create" and "--draft" not in argv:
                return "the pull request stays a draft until human acceptance"
        elif words == ("pr", "comment"):
            if role is not None or state["entry"] != "pr-feedback" or "blocker" in state:
                return "only the orchestrator of a pr-feedback run replies to comments"
        elif words == ("api",) and any(re.search(r"\bmutation\b", a) for a in argv):
            if role is not None or state["entry"] != "pr-feedback" or "blocker" in state:
                return "only the orchestrator of a pr-feedback run replies to comments"
        elif words not in READ_GH:
            return "gh " + " ".join(words) + " is not allowed here"
    errors = flowpolicy.git_errors(argv, default_branch=default, run_branch=branch)
    return "; ".join(errors) if errors else None


def ai_dev_reason(state, role, args):
    head = args[0] if args else ""
    options = [a for a in args if a.startswith("-") and a not in {"--full", "--reduced"}]
    if options:
        return "`ai-dev` takes no other option during a run: " + " ".join(options)
    if head == "flow":
        action = args[1] if len(args) > 1 else ""
        allowed = MAIN_FLOW if role is None else SUB_FLOW
        if action not in allowed:
            return f"`ai-dev flow {action}` is not available to {role or 'the model'}"
        if action == "verify" and role not in {None, "v2-developer", "v2-tester"}:
            return "verification is run by the orchestrator, developer or tester"
        return None
    if head == "spec":
        action = args[1] if len(args) > 1 else ""
        if action in {"check", "digest"} or (action == "new" and role is None):
            return None
        return f"`ai-dev spec {action}` is not available here"
    if head in {"check", "doctor"}:
        return None
    return f"`ai-dev {head}` is not available during a run"


def agent_reason(state, role, data):
    if role is not None:
        return "only the orchestrator launches agents"
    name = str(data.get("subagent_type") or "")
    wanted = name.removeprefix("v2-")
    if not name.startswith("v2-") or wanted not in workflow.participants(state) or wanted == "orchestrator":
        return f"{name or 'the default agent'} is not a role of the {state['entry']} workflow"
    definition = workflow.definitions()[state["entry"]]
    if wanted in definition["conditional"] and wanted not in state["selected"]:
        return f"record the need first: ai-dev flow select {wanted} <reason>"
    if data.get("isolation"):
        return "a separate worktree is outside the approved scope check"
    if workflow.leaks_assessment(state, wanted, str(data.get("prompt") or "")):
        return "the two first assessments must stay independent: remove the other assessment from the brief"
    return None


def command(root, event):
    """A slash command that the user typed. Return text for the model, or raise Refused."""
    name = str(event.get("command_name") or "")
    if not name.startswith("v2-"):
        return None
    name = name[3:]
    argument = str(event.get("command_args") or "").strip()
    session = str(event.get("session_id") or "")
    words = argument.split()
    if name == "approve":
        if words[:1] == ["exception"] and len(words) >= 3:
            workflow.approve_exception(root, words[1], " ".join(words[2:]), session_id=session)
            return f"The user approved an exception for rule {words[1]} on the current content."
        if len(words) == 2:
            workflow.approve_spec(root, words[0], words[1], session_id=session)
            return (f"The user approved specification {words[0]} (baseline {words[1]}). "
                    "Run `ai-dev flow status`.")
        raise workflow.Refused("use /v2-approve <spec-id> <digest> or /v2-approve exception <rule> <reason>")
    if name == "stop":
        workflow.suspend(root, abort=words[:1] == ["abort"])
        return "The run is stopped. Its checkpoint and counters are kept."
    if name == "resume":
        state = workflow.resume(root)
        return f"Run {state['run_id']} resumed. Run `ai-dev flow status` and continue from its phase."
    if name not in workflow.definitions():
        return None
    state = workflow.start(root, name, argument, session_id=session)
    return f"Run {state['run_id']} started. Run `ai-dev flow status` and follow it."
