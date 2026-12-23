"""Decide harness hook events. Deny by default while a run is active.

`pre_tool` is the enforced control: the harness refuses the tool call. It does not
sandbox the project commands that `ai-dev flow verify` runs, and it applies only
while the harness loads the project hooks.

Credential files are found by name only (`SECRET_FILE`). During a run the hook refuses
a read that names one or a link to one, a Grep whose scope holds one that its glob or
type does not leave out, Git output (a patch, `--check` lines, `git status -v`) that can
print one that Git tracks or once tracked, and a blob named by its object ID. While such a
file is known, patch output takes commits only (`is_commit_revision`). `gh pr diff` runs
only with `--name-only`, and `gh api` runs only for the calls in its allowlist (`api_reason`).
Git and `gh` arguments are read as flowpolicy reads them, so an option value is never
taken for an option.
Outside a run, the hook refuses nothing.
"""
from __future__ import annotations

import fnmatch
import os
from pathlib import Path
import posixpath
import re
import shlex
from urllib.parse import unquote

import flowpolicy
import workflow

FREE_TOOLS = {"TodoWrite", "TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskOutput", "TaskStop",
              "AskUserQuestion", "Skill", "ToolSearch", "WebFetch", "WebSearch", "BashOutput", "KillShell",
              "ExitPlanMode", "EnterPlanMode", "SubagentStop"}
READ_TOOLS = {"Read", "Grep", "Glob", "LS", "NotebookRead"}
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
AGENT_TOOLS = {"Agent", "Task"}
HANDBACK_TOOL = "SubagentHandback"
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
             "verify", "classify", "deliver", "ci", "rerun", "branch", "usage", "compare", "reassess"}
SUB_FLOW = {"status", "diff", "verify", "classify"}
WALK_LIMIT = 20000
# Grep `type` values whose file patterns are known. Another type leaves the scope unknown.
SEARCH_TYPES = {"py": ("*.py", "*.pyi"), "js": ("*.js", "*.jsx", "*.mjs", "*.cjs", "*.vue"),
                "ts": ("*.ts", "*.tsx", "*.mts", "*.cts"), "json": ("*.json", "*.jsonl", "*.sarif"),
                "yaml": ("*.yaml", "*.yml"), "md": ("*.md", "*.markdown", "*.mdx", "*.mdown", "*.mkd"),
                "go": ("*.go",), "rust": ("*.rs",), "java": ("*.java",), "cs": ("*.cs", "*.csx")}
SIMPLE_GLOB = re.compile(r"[\w.*?+-]+")
LITERAL_NAME = re.compile(r"[\w.+-]+")
EXCLUDE_PATHSPEC = re.compile(r":(?:\(exclude\)|!|\^)([^:*?\[\\]+)")
NO_PATCH = {"--stat", "--name-only", "--name-status", "--numstat", "--shortstat", "--no-patch", "-s"}
# Allowed options (flowpolicy.GIT_COMMANDS) that print file lines: a patch, or the lines that `--check` reports.
PATCH = {"-p", "--patch", "-u", "--unified", "--word-diff", "--check"}
PATCH_COUNT = re.compile(r"-U\d+")
VERBOSE_STATUS = {"-v", "--verbose"}  # `git status -v` prints the staged patch, `-v -v` the unstaged one too
# Revision suffixes and range operators that keep a revision a set of commits (gitrevisions).
COMMIT_SUFFIX = re.compile(r"\^(!|@|-\d*)$")
COMMIT_RANGE = re.compile(r"\.\.\.?")
# The `gh api` calls of a run (pr-feedback triage and reply): an allowlist. Any other path or form is refused.
# REST: the pull request, its reviews and review comments, and its issue comments, with paging only.
API_OWNER = r"(?:\{owner\}|[A-Za-z0-9][A-Za-z0-9-]*)"
API_REPO = r"(?:\{repo\}|(?!\.+/)[A-Za-z0-9_.-]+)"
API_REST = re.compile(rf"/?repos/{API_OWNER}/{API_REPO}/(?:pulls/\d+(?:/reviews|/comments)?|issues/\d+/comments)")
API_PAGING = {"per_page", "page"}
API_HUNK = re.compile(r".*/pulls/\d+/comments")  # each review comment carries its diff hunk
# GraphQL: the names outside strings that a review-thread read or the one reply uses. Variable names are free.
GRAPHQL_NAMES = frozenset((
    "query mutation true false null String Int ID Boolean "
    "repository owner name pullRequest number reviewThreads reviews comments first after last before "
    "nodes pageInfo hasNextPage endCursor totalCount id databaseId isResolved isOutdated isCollapsed path line "
    "startLine originalLine originalStartLine author login body bodyText createdAt updatedAt url state "
    "addPullRequestReviewThreadReply input pullRequestReviewThreadId comment clientMutationId").split())
GRAPHQL_HUNK = {"diffHunk"}
API_ACCEPT = re.compile(r"(?i)application/(json|vnd\.github(\.v3)?\+json|vnd\.github\.[a-z0-9-]+-preview(\+json)?)")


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
    if workflow.context_of(root, state, event) == "foreign":
        return foreign_pre_tool(root, state, event)
    if role and tool != HANDBACK_TOOL and tool not in READ_TOOLS:
        waiting = workflow.frozen(root, state, role.removeprefix("v2-"))
        if waiting:
            return deny("an urgent human decision applies to this role (" + ", ".join(w[:12] for w in waiting)
                        + "): its writes are frozen until it is acknowledged. Hand back the report; the orchestrator "
                        "launches the role again with the decision in the brief")
    if tool in READ_TOOLS:
        try:
            reason = read_reason(root, tool, data)
        except (ValueError, OSError) as error:
            reason = f"the read cannot be checked: {error}"
        return deny(reason) if reason else None
    if tool in FREE_TOOLS:
        return None
    if event.get("permission_mode") == "bypassPermissions":
        return deny("permission bypass mode is not a supported safeguard; restart without it")
    try:
        if tool in WRITE_TOOLS:
            reason = write_reason(root, state, role, data.get("file_path") or data.get("notebook_path"))
        elif tool == "Bash":
            reason = shell_reason(root, state, role, str(data.get("command") or ""))
            if reason is None and commits(str(data.get("command") or "")):
                workflow.expect_commit(root)
            elif reason and reason.startswith(ALLOWLIST_REASON):
                reason += local_work_help(root, state, event)
        elif tool in AGENT_TOOLS:
            reason = agent_reason(state, role, data)
            carried = []
            if reason is None:
                reason, carried = workflow.brief_decisions(root, state, str(data.get("subagent_type")).removeprefix("v2-"),
                                                           str(data.get("prompt") or ""))
            if reason is None:
                workflow.decisions_delivered(root, carried, event.get("tool_use_id"))
                workflow.open_launch(root, call_id=event.get("tool_use_id"),
                                     role=str(data.get("subagent_type")).removeprefix("v2-"),
                                     session_id=event.get("session_id"), turn_id=event.get("prompt_id"),
                                     transcript=event.get("transcript_path"))
        elif tool == HANDBACK_TOOL and role:
            # Returns text to the caller of a role that this run launched. It grants nothing else.
            reason = workflow.handback(root, agent_id=event.get("agent_id"), role=role,
                                       session_id=event.get("session_id"), call_id=event.get("tool_use_id"),
                                       text=str(data.get("message") or ""))
        else:
            reason = f"the tool {tool} is not available during a run (deny by default)"
    except (ValueError, OSError) as error:
        reason = f"the request cannot be checked: {error}"
    return deny(reason) if reason else None


def read_reason(root, tool, data):
    paths = [str(data[key]) for key in ("file_path", "path", "notebook_path") if data.get(key)]
    words = glob_words(str(data.get("glob") or ""))
    names = paths + [word for word in words if not word.startswith("!")]
    if tool == "Glob" and data.get("pattern"):
        names.append(str(data["pattern"]))
    for name in names:
        if names_secret(name):
            return "credential files are not read during a run: " + name
    for name in paths:
        if names_secret(os.path.realpath(Path(root) / name)):
            return "the link resolves to a credential file: " + name
    return search_reason(root, data, words) if tool == "Grep" else None


def glob_words(value):
    """The patterns of a Grep `glob` value: spaces, and commas outside braces, separate them."""
    words, word, depth = [], "", 0
    for char in value + " ":
        depth += {"{": 1, "}": -1}.get(char, 0)
        if depth == 0 and (char.isspace() or char == ","):
            if word:
                words.append(word)
            word = ""
        else:
            word += char
    if word:
        words.append(word)
    return words


def expand_braces(word):
    match = re.fullmatch(r"([^{}]*)\{([^{}]*)\}([^{}]*)", word)
    return [match[1] + part + match[3] for part in match[2].split(",")] if match else [word]


def search_includes(name, words, kind):
    """False only when the glob words or the type leave out the file `name` for certain.

    A positive word is a basename pattern with `*` and `?` and one brace group. A negative
    word is `!` and literal basenames. As in ripgrep, the last word that matches decides.
    """
    base = name.rsplit("/", 1)[-1]
    decided, positive = None, False
    for word in words:
        if word.startswith("!"):
            literals = expand_braces(word[1:])
            if not all(LITERAL_NAME.fullmatch(literal) for literal in literals):
                return True
            decided = False if base in literals else decided
        else:
            patterns = expand_braces(word)
            if not all(SIMPLE_GLOB.fullmatch(pattern) for pattern in patterns):
                return True
            positive = True
            decided = True if any(fnmatch.fnmatchcase(base.lower(), p.lower()) for p in patterns) else decided
    if not (decided if decided is not None else not positive):
        return False
    if kind:
        patterns = SEARCH_TYPES.get(str(kind).lower())
        return patterns is None or any(fnmatch.fnmatchcase(base.lower(), p) for p in patterns)
    return True


def search_reason(root, data, words):
    """Refuse a Grep whose scope holds a credential file that its glob or type does not leave out."""
    scope = relative_to_root(root, str(data.get("path") or root))
    if scope is None:
        return "searches stay inside the project"
    base = Path(os.path.realpath(root))
    target = base / scope
    if not target.is_dir():
        return None
    found, seen, entries = [], set(), 0
    for folder, folders, files in os.walk(target, followlinks=True):
        real = os.path.realpath(folder)
        if relative_to_root(root, real) is None:
            return "a link in the search scope leaves the project; name a narrower path"
        if real in seen:
            folders[:] = []
            continue
        seen.add(real)
        folders[:] = [name for name in folders if name != ".git"]
        entries += len(folders) + len(files)
        if entries > WALK_LIMIT:
            return f"the search scope holds more than {WALK_LIMIT} entries; name a narrower path"
        for name in files:
            path = Path(folder) / name
            relative = path.relative_to(base).as_posix()
            if SECRET_FILE.search(relative) or (path.is_symlink() and names_secret(os.path.realpath(path))):
                found.append(relative)
    exposed = sorted(name for name in found if search_includes(name, words, data.get("type")))
    if not exposed:
        return None
    names = sorted({name.rsplit("/", 1)[-1] for name in exposed})
    shown = ", ".join(exposed[:5]) + (" and others" if len(exposed) > 5 else "")
    if not all(LITERAL_NAME.fullmatch(name) for name in names):
        return f"the search scope holds credential files ({shown}); name a narrower path"
    exclusion = "!" + (names[0] if len(names) == 1 else "{" + ",".join(names) + "}")
    return (f"the search scope holds credential files ({shown}); add the glob `{exclusion}` "
            "or name a narrower path")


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
    """True when a path, a `revision:path`, an `--option=path`, a file pattern or an API path names a credential file.

    An API path is read without its query and fragment and with its percent escapes decoded.
    """
    text = str(value).replace("\\", "/")
    for _ in range(3):
        text = unquote(text).replace("\\", "/")
    path = re.split(r"[?#]", text, maxsplit=1)[0]
    for part in (text, path, text.split("=", 1)[-1], text.split("::", 1)[0], text.rsplit(":", 1)[-1]):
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


# A context that does not own the run (spec 002) -----------------------------------
#
# The hook sees the tool input, not what a program does. It denies what the input decides:
# the path of a write tool, a git, `gh` or `ai-dev` subcommand with its options, the launch of a
# role and a read of a credential file. Everything else follows the ordinary permissions of the
# harness. The system does not decide by the name of an executable that any other program is safe.
# A program that changes the control set is found by the fingerprint at the next gate, not here.

FOREIGN_WRAPPERS = {"sudo", "env", "command", "exec", "time", "nohup", "nice", "builtin", "doas"}
FOREIGN_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "cmd", "powershell", "pwsh"}
SHELL_PAYLOAD = {"-c", "/c", "-command", "-c:"}
PRINTERS = {"cat", "type", "head", "tail", "less", "more", "sed", "awk", "gawk", "grep", "egrep", "fgrep", "rg",
            "ag", "findstr", "get-content", "gc", "od", "xxd", "strings", "base64", "tac", "nl", "bat", "cut",
            "sort", "uniq"}
SEPARATORS = re.compile(r"\|\||&&|\$\(|[;&|()`\n\r]")
GIT_GLOBAL_OK = {"--no-pager", "--no-optional-locks", "-P"}
# Long options of the read-only git subcommands that a foreign context may run. Any other option is refused:
# that covers --output and its abbreviations, --ext-diff, --textconv, --open-files-in-pager and --no-index.
GIT_SHARED = {"--stat", "--name-only", "--name-status", "--numstat", "--shortstat", "--summary", "--no-patch",
              "--no-color", "--color", "--no-renames", "--find-renames", "--no-ext-diff", "--no-textconv",
              "--patch", "--word-diff", "--ignore-all-space", "--ignore-space-change", "--check", "--compact-summary",
              "--quiet", "--exit-code", "--cached", "--staged", "--abbrev", "--abbrev-commit", "--no-abbrev-commit"}
GIT_LOG = {"--oneline", "--graph", "--decorate", "--no-decorate", "--all", "--branches", "--tags", "--remotes",
           "--first-parent", "--merges", "--no-merges", "--reverse", "--relative-date", "--follow", "--root",
           "--topo-order", "--date-order", "--regexp-ignore-case", "--all-match"}
GIT_STATUS = {"--short", "--branch", "--porcelain", "--long", "--untracked-files", "--ignored", "--no-renames"}
GIT_REVPARSE = {"--show-toplevel", "--abbrev-ref", "--short", "--verify", "--is-inside-work-tree", "--git-dir",
                "--symbolic-full-name", "--quiet", "--abbrev"}
GIT_FILTER = {"--unified", "--diff-filter"}
GIT_HISTORY = {"--max-count", "--skip", "--since", "--until", "--after", "--before", "--author", "--committer",
               "--grep", "--date", "--pretty", "--format"}
FOREIGN_GIT = {"status": GIT_STATUS, "diff": GIT_SHARED | GIT_FILTER,
               "show": GIT_SHARED | GIT_LOG | GIT_FILTER | GIT_HISTORY,
               "log": GIT_SHARED | GIT_LOG | GIT_FILTER | GIT_HISTORY, "rev-parse": GIT_REVPARSE, "branch": set()}
SHORT_PLAIN = {"diff": set("spzwbq"), "show": set("spzwq"), "log": set("spzwq"), "status": set("sbzuq"),
               "rev-parse": set("q"), "branch": set()}
SHORT_VALUE = {"diff": set("UMSG"), "show": set("UMSGn"), "log": set("UMSGn"), "status": set(), "rev-parse": set(),
               "branch": set()}
FOREIGN_GH = {("pr", "view"), ("pr", "list"), ("pr", "status"), ("pr", "checks"), ("pr", "diff"),
              ("issue", "view"), ("issue", "list"), ("issue", "status"), ("run", "list"), ("run", "view"),
              ("run", "watch"), ("repo", "view"), ("auth", "status"), ("workflow", "list"), ("workflow", "view"),
              ("release", "list"), ("release", "view"), ("api",)}
FOREIGN_AI_DEV = {("flow", "status"), ("check",), ("--version",), ("--help",), ("-h",)}


ALLOWLIST_REASON = "only ai-dev, git and gh run during a run"
ALTERNATIVES = ("use another session of this project, a separate worktree, a terminal outside the harness, "
                "or stop the run with /v2-stop and type /v2-resume later")


def local_work_help(root, state, event):
    """What to do instead, for a local operation that the shell limits of the run refuse."""
    owner = workflow.read_owner(root, state["run_id"])
    if owner and event.get("session_id") and event.get("session_id") == owner["owner"]["session_id"]:
        return ("; this session owns the run, so its shell limits apply to every request in it, related to the "
                "work or not. To run a local operation such as docker, npm or func, " + ALTERNATIVES)
    if owner:
        return ("; the harness did not give a session identifier, so this call cannot be told from the owner. "
                "To run a local operation, use a terminal outside the harness, a separate worktree, "
                "or a harness that gives a session identifier")
    return ("; this run has no recorded owner, so the limits apply to every session. Type /v2-resume in the session "
            "that should own the run, and another session can then run local operations. Or " + ALTERNATIVES)


def commits(command):
    """True when a plain command is `git commit`."""
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    return words[:2] == ["git", "commit"]


def foreign_pre_tool(root, state, event):
    tool, data = event.get("tool_name", ""), event.get("tool_input") or {}
    role = str(event.get("agent_type") or "")
    if role.startswith("v2-"):
        return deny("this role was launched by a previous owner of the run; the owner decides what it does now")
    try:
        if tool in READ_TOOLS:
            reason = read_reason(root, tool, data)
        elif tool in WRITE_TOOLS:
            reason = foreign_write_reason(root, state, data.get("file_path") or data.get("notebook_path"))
        elif tool == "Bash":
            reason = foreign_shell_reason(root, state, str(data.get("command") or ""))
        elif tool in AGENT_TOOLS and str(data.get("subagent_type") or "").startswith("v2-"):
            reason = "a v2 role runs only for the owner of the run"
        else:
            reason = None
    except (ValueError, OSError) as error:
        reason = f"the request cannot be checked: {error}"
    return deny(reason + OWNER_HELP) if reason else None


OWNER_HELP = ("; this session does not own the active run. Local work that the run does not protect is allowed here. "
              "To work on the run from this session, type /v2-resume")


def foreign_write_reason(root, state, value):
    if not value:
        return "the write names no file"
    real = Path(os.path.realpath(value if Path(value).is_absolute() else Path(root) / value))
    store = Path(os.path.realpath(workflow.home()))
    if real == store or store in real.parents:
        return "the approvals store is protected"
    name = relative_to_root(root, value)
    if name is None:
        return None
    if PROTECTED.search(name) or SECRET_FILE.search(name):
        return "protected file: " + name
    if name.lower() == "specs" or name.lower().startswith("specs/"):
        return "specification files belong to the run: " + name
    if state.get("spec_id"):
        try:
            if workflow.scope_match(workflow.load_spec(root, state)["scope_paths"], name):
                return "inside the approved scope of the active run: " + name
        except (OSError, ValueError, KeyError):
            return "the scope of the active run cannot be read, so the write is refused: " + name
    return None


def program_of(word):
    name = posixpath.basename(word.replace("\\", "/")).lower()
    for suffix in (".exe", ".cmd", ".bat", ".ps1"):
        name = name.removesuffix(suffix)
    return name


SHELL_FLAG = re.compile(r"-[A-Za-z]*c[A-Za-z]*|/c|-command|-encodedcommand", re.I)
ENV_PREFIX = re.compile(r"(?i)(GIT|GH)_[A-Z0-9_]*=")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*")
CHECKED = {"git", "gh", "ai-dev"}


def simple_commands(command, depth=0):
    """Every command that a foreign shell line can start, as lists of words.

    The line is split at every separator, also inside quotes (more scrutiny, never less). A word that holds
    a space is scanned again as a line, and the payload of a nested shell too. A program that this module
    restricts is found at any position, so a wrapper (`env`, `timeout`, `sudo`, `xargs`) does not hide it.
    """
    found = []
    for part in SEPARATORS.split(command):
        part = part.replace("\\", "/")  # a Windows path keeps its meaning; an escape is lost, which only adds scrutiny
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.replace('"', " ").replace("'", " ").split()
        if not words:
            continue
        found.append(words)
        for index, word in enumerate(words):
            if index and program_of(word) in CHECKED and len(words) > index + 1:
                found.append(["\0" + " ".join(words[:index])] + words[index:])  # the words before it, as a prefix
            if depth < 3 and index and (" " in word or "\t" in word):
                found += simple_commands(word, depth + 1)
        if depth < 3 and any(program_of(w) in FOREIGN_SHELLS for w in words):
            for index, word in enumerate(words):
                if index and SHELL_FLAG.fullmatch(word) and index + 1 < len(words):
                    found += simple_commands(" ".join(words[index + 1:]), depth + 1)
        if depth < 3 and any(program_of(w) == "eval" for w in words):
            found += simple_commands(" ".join(words[1:]), depth + 1)
    return found


def foreign_shell_reason(root, state, command):
    for words in simple_commands(command):
        prefix = ""
        if words[0].startswith("\0"):
            prefix, words = words[0][1:], words[1:]
        leading = []
        for word in words:
            if not ASSIGNMENT.fullmatch(word):
                break
            leading.append(word)
        words = words[len(leading):]
        if not words:
            continue
        program = program_of(words[0])
        reason = None
        if program in CHECKED and any(ENV_PREFIX.match(w) for w in leading + prefix.split()):
            reason = "a GIT_ or GH_ variable changes what the program runs; set none in front of " + program
        elif program == "git":
            reason = foreign_git_reason(root, words)
        elif program == "gh":
            reason = foreign_gh_reason(root, words)
        elif program == "ai-dev":
            reason = foreign_ai_dev_reason(words)
        elif program in PRINTERS:
            named = [w for w in words[1:] if names_secret(w)]
            if named:
                reason = "a command does not name a credential file: " + " ".join(named)
        if reason:
            return reason
    return None


def foreign_git_reason(root, words):
    args = words[1:]
    index = 0
    while index < len(args) and args[index].startswith("-"):
        if args[index] not in GIT_GLOBAL_OK:
            return f"git option {args[index]} before the subcommand is not allowed here"
        index += 1
    if index >= len(args):
        return None
    sub, rest = args[index], args[index + 1:]
    if sub not in FOREIGN_GIT:
        return (f"git {sub} can change the repository of the active run. Only status, diff, log, show, rev-parse "
                "and `branch --show-current` run in this session")
    if sub == "branch":
        return None if rest == ["--show-current"] else "only `git branch --show-current`"
    skip = False
    for position, word in enumerate(rest):
        if skip:
            skip = False
            continue
        if word == "--":
            break
        if word.startswith("--"):
            name = word.split("=", 1)[0]
            if name not in FOREIGN_GIT[sub]:
                return f"git {sub} {name} is not allowed here: the option can write or run a program"
            if name in GIT_HISTORY | {"--diff-filter"} and "=" not in word:
                skip = True
        elif word.startswith("-") and len(word) > 1:
            if re.fullmatch(r"-\d+", word):
                continue
            letter = word[1]
            if letter in SHORT_VALUE[sub]:
                skip = len(word) == 2 and letter in "SGn"
            elif not set(word[1:]) <= SHORT_PLAIN[sub]:
                return f"git {sub} {word} is not allowed here"
    secret = [w for w in file_arguments(["git", sub, *rest]) if names_secret(w)]
    if secret:
        return "a command does not name a credential file: " + " ".join(secret)
    if sub in {"show", "diff", "log", "status"}:
        return patch_reason(root, sub, rest)
    return None


def foreign_gh_reason(root, words):
    args = [w for w in words[1:] if not w.startswith("-")]
    pair = ("api",) if args[:1] == ["api"] else tuple(args[:2])
    if pair not in FOREIGN_GH:
        return "gh " + " ".join(pair) + " can change the repository or the pull request; only read commands run here"
    if pair == ("api",):
        flags = words[1:]
        for index, word in enumerate(flags):
            if re.match(r"-[fF]", word) or word.split("=", 1)[0] in {"--field", "--raw-field", "--input"}:
                return "gh api runs only a read request here"
            if word.startswith("-X") or word.split("=", 1)[0] == "--method":
                value = word[2:] if word.startswith("-X") and len(word) > 2 else \
                    word.split("=", 1)[1] if "=" in word else (flags[index + 1] if index + 1 < len(flags) else "")
                if value.upper().lstrip("=") != "GET":
                    return "gh api runs only a GET request here"
        if any(re.search(r"\bmutation\b", w) for w in words):
            return "gh api runs only a read request here"
    if pair == ("auth", "status") and any(w in {"-t", "--show-token"} or re.fullmatch(r"-[a-z]*t[a-z]*", w)
                                          for w in words[1:]):
        return "gh auth status does not print the token here"
    if pair == ("pr", "diff") and "--name-only" not in words:
        return "`gh pr diff` runs only with --name-only: a patch can print a credential file"
    return None


def foreign_ai_dev_reason(words):
    args, skip, kept = words[1:], False, []
    for word in args:
        if skip:
            skip = False
        elif word == "--root":
            skip = True
        elif not word.startswith("--root="):
            kept.append(word)
    if tuple(kept) in FOREIGN_AI_DEV:
        return None
    return "ai-dev changes the run or the project; only `ai-dev flow status` and `ai-dev check` run here"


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
    pathspecs = argv[argv.index("--") + 1:] if argv[0] == "git" and "--" in argv else []
    secret = [a for a in file_arguments(argv)
              if names_secret(a) and not (a in pathspecs and EXCLUDE_PATHSPEC.fullmatch(a))]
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
        if sub in {"show", "diff", "log", "status"}:
            reason = patch_reason(root, sub, argv[2:])
            if reason:
                return reason
    else:
        words = ("api",) if argv[1:2] == ["api"] else tuple(argv[1:3])
        if words == ("api",):
            reason = api_reason(root, argv[2:])
            if reason:
                return reason
        if words == ("pr", "diff"):
            rest = argv[3:]
            if rest.count("--name-only") != 1 or not all(re.fullmatch(r"\d+", a) for a in rest if a != "--name-only") \
                    or len(rest) > 2:
                return ("`gh pr diff` runs only as `gh pr diff --name-only` or `gh pr diff <number> --name-only`: "
                        "a patch can print a credential file that is not in the local history; then use "
                        "`git diff` with paths")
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


def pathspecs_leave_out(name, pathspecs):
    """True when the pathspecs leave out the path `name` for certain.

    Only plain paths and exclusions of a plain path (`:(exclude)p`, `:!p`, `:^p`) are read.
    Another pathspec form leaves the selection unknown.
    """
    included = []
    for spec in pathspecs:
        excluded = EXCLUDE_PATHSPEC.fullmatch(spec)
        if excluded:
            # Git matches the text as written: `.env/` and `.env/.` exclude nothing. Compare it exactly.
            if excluded[1] == name:
                return True
            continue
        if spec.startswith("/") or any(char in spec for char in ":*?[\\"):
            return False
        included.append(posixpath.normpath(spec).lower())
    if not included:
        return False
    covered = [p for p in included if p in {".", ""} or p.startswith("..") or
               name.lower() == p or name.lower().startswith(p.rstrip("/") + "/")]
    return not covered


def credential_paths(root):
    """Credential-named paths that Git tracks or that a commit of a ref or reflog once added, or None."""
    tracked = workflow.git(root, "ls-files", "-z", check=False)
    history = workflow.git(root, "log", "--all", "--reflog", "--no-renames", "-m", "--diff-filter=A",
                           "--name-only", "--format=", "-z", check=False)
    if tracked is None or history is None:
        return None
    names = {name.strip("\n") for name in (tracked + "\0" + history).split("\0")}
    return sorted(name for name in names if name and SECRET_FILE.search(name))


def is_commit_revision(root, value):
    """True when `value` names commits only: a commit-ish, a range of them, or one with `^!`, `^@` or `^-`.

    A `rev:path`, a tree, a blob, a tag of another object and a path are not. The pathspecs
    of a patch are read from the root of the repository only when every revision is a commit.
    """
    if ":" in value or value.startswith("-"):
        return False
    text = COMMIT_SUFFIX.sub("", value[1:] if value.startswith("^") else value)
    parts = [part for part in COMMIT_RANGE.split(text) if part]
    if not parts:
        return False
    for part in parts:
        kind = (workflow.git(root, "cat-file", "-t", part, check=False) or "").strip()
        peeled = workflow.git(root, "rev-parse", "--verify", "--quiet", part + "^{commit}", check=False)
        if kind not in {"commit", "tag"} or not (peeled or "").strip():
            return False
    return True


def patch_reason(root, sub, args):
    """Refuse Git output that can print a credential file that Git tracks or once tracked.

    The arguments are read as Git reads them (flowpolicy.split_arguments): the value of
    `--since --name-only` is `--name-only`, not a names-only flag. A form that flowpolicy
    refuses is refused here too. `git status -v` prints patches that no pathspec is trusted to limit.
    """
    try:
        options, revisions, pathspecs = flowpolicy.split_arguments(sub, args)
    except ValueError as error:
        return str(error)
    names = {name for name, _ in options}
    if sub == "show" and "--all" in names:
        return "`git show --all` shows every ref, and a tag can name a file; name the revisions"
    if sub in {"show", "diff"}:
        for value in revisions:
            if not value.startswith("-") and ":" not in value and \
                    (workflow.git(root, "cat-file", "-t", value + "^{}", check=False) or "").strip() == "blob":
                return "output of a file named by its object ID is refused; name the path instead: " + value
    if sub == "status":
        if not names & VERBOSE_STATUS:
            return None
        pathspecs = None
    else:
        patch = bool(names & PATCH) or any(PATCH_COUNT.fullmatch(name) for name in names)
        if not patch and (sub == "log" or names & NO_PATCH):
            return None
    known = credential_paths(root)
    if known is None:
        return "the credential files in the Git history cannot be listed; add --stat or --name-only"
    if not known:
        return None
    if "--follow" in names:
        return "`--follow` can print an earlier name of a renamed credential file; remove it or add --stat or --name-only"
    if pathspecs is None:
        return (f"`git status -v` can print a credential file that Git tracks ({', '.join(known[:5])}); "
                f"use `git status` without -v, then `git diff` with paths")
    if sub == "log" and "--all" in names:
        return "patch output of `git log --all` is refused while Git tracks a credential file; name the revisions"
    for value in revisions:
        if not is_commit_revision(root, value):
            return ("while Git tracks or once tracked a credential file, patch output takes commits only "
                    "(no `rev:path`, tree, blob or tag of another object) and paths after `--`: " + value)
    exposed = [name for name in known if not pathspecs_leave_out(name, pathspecs)]
    if not exposed:
        return None
    exclusions = " ".join(shlex.quote(":(exclude)" + name) for name in exposed)
    return (f"patch output can print a credential file that Git tracks or once tracked "
            f"({', '.join(exposed[:5])}); add --stat or --name-only, or end the command with "
            f"`-- . {exclusions}`")


def graphql_names(document):
    """The names of a GraphQL document outside its strings, comments and variable names, or None if it cannot be lexed."""
    tokens = flowpolicy._graphql_tokens(document)
    if tokens is None:
        return None
    names = set()
    for index, (kind, text) in enumerate(tokens):
        if kind == "name" and not (index and tokens[index - 1] == ("punctuator", "$")):
            names.add(text)
    return names


def api_reason(root, args):
    """Refuse a `gh api` call that the run does not need: the allowed calls are an allowlist.

    REST: GET the pull request, its reviews, its review comments or its issue comments (API_REST),
    with paging fields only. GraphQL: a document whose names outside strings are all in
    GRAPHQL_NAMES, so a string such as a reply body is free text. The diff hunk of a review comment
    (REST review comments, GraphQL `diffHunk`) is refused while Git tracks or once tracked a
    credential file. Any other path, field, header or name is refused. The arguments are read as
    flowpolicy reads them.
    """
    try:
        options, positional, rest = flowpolicy.split_arguments(("api",), args)
    except ValueError as error:
        return str(error)
    endpoints = positional + rest
    if len(endpoints) != 1:
        return "gh api names one endpoint"
    endpoint = endpoints[0]
    for name, value in options:
        if name in {"-H", "--header"} and not API_ACCEPT.fullmatch(value.partition(":")[2].strip()):
            return "`gh api` sends only a JSON Accept header: a raw, diff, patch or HTML media type is refused"
    fields = [value.partition("=") for name, value in options if name in {"-f", "--raw-field", "-F", "--field"}]
    hunk = False
    if endpoint.strip("/") == "graphql":
        names = graphql_names(" ".join(value for key, _, value in fields if key == "query"))
        if names is None:
            return "a GraphQL document that the host cannot lex is refused"
        unknown = sorted(names - GRAPHQL_NAMES - GRAPHQL_HUNK)
        if unknown:
            return ("`gh api graphql` reads review threads or posts addPullRequestReviewThreadReply only; "
                    "names not allowed: " + ", ".join(unknown[:8]))
        hunk = bool(names & GRAPHQL_HUNK)
    elif API_REST.fullmatch(endpoint) and all(key in API_PAGING and value.isdigit() for key, _, value in fields):
        hunk = bool(API_HUNK.fullmatch(endpoint))
    else:
        return ("`gh api` runs only for the pull request, its reviews, review comments and issue comments "
                "(`repos/{owner}/{repo}/pulls/<n>`, `.../pulls/<n>/reviews`, `.../pulls/<n>/comments`, "
                "`.../issues/<n>/comments`, paging fields only) or GraphQL review threads: " + endpoint)
    if hunk:
        known = credential_paths(root)
        if known is None or known:
            return ("the diff hunk of a review comment can print a credential file that Git tracks or once "
                    "tracked; read the comments with GraphQL `reviewThreads` without `diffHunk`")
    return None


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


PASTED = re.compile(r"<pasted_content\b[^>]*>(.*?)</pasted_content\b", re.S)


def unexpanded_command(prompt):
    """True when a `/v2-` command opens the prompt or a pasted block but did not expand.

    A command that expands starts at the first character. A mention in a sentence, a quote or a code
    block does not open a line with the command, so it is not reported. Nothing is run or stored.
    """
    text = str(prompt or "")
    if text.startswith("/"):
        return False
    known = {"approve", "stop", *workflow.definitions()}
    for part in [text, *PASTED.findall(text)]:
        first = part.strip().split("\n", 1)[0].split()
        if first and first[0].startswith("/v2-") and first[0][4:] in known:
            return True
    return False


HINT = ("my-skills v2: a /v2- command in this message did not run. Type the command at the beginning of an "
        "empty prompt, select it, then paste only the arguments.")


def command(root, event):
    """A slash command that the user typed. Return text for the model, or raise Refused."""
    name = str(event.get("command_name") or "")
    if not name.startswith("v2-"):
        return None
    name = name[3:]
    argument = str(event.get("command_args") or "").strip()
    session = str(event.get("session_id") or "")
    words = argument.split()
    # Only the harness event of a slash command that the user typed attests the origin. A Skill-tool call of
    # the model fires no such event (native probe, evidence.md), and a harness that does not attest binds nothing.
    typed = event.get("hook_event_name") == "UserPromptExpansion" and event.get("expansion_type") == "slash_command"
    state, _ = workflow.load(root)
    owner = workflow.read_owner(root, state["run_id"]) if state and state["status"] in {"active", "suspended"} else None
    if owner and name != "resume" and (name in {"approve", "stop"} or name in workflow.definitions()) \
            and session != owner["owner"]["session_id"]:
        raise workflow.Refused(
            f"/v2-{name} is refused here: another session owns run {state['run_id']}. Use it in the owner session, "
            "or type /v2-resume in this session to take the run over.")
    if name == "approve":
        if words[:1] == ["exception"] and len(words) >= 3:
            record = workflow.approve_exception(root, words[1], " ".join(words[2:]), session_id=session)
            return (f"The user approved an exception for rule {words[1]} on the current content. "
                    f"It covers: {', '.join(record['targets'])}.")
        if words[:1] == ["decision"] and len(words) == 3:
            result = workflow.decide(root, words[1], words[2], session_id=session, typed=typed)
            return f"The user set decision {words[1]} to {words[2]}. Its state is {result}."
        if len(words) == 2:
            workflow.approve_spec(root, words[0], words[1], session_id=session)
            return (f"The user approved specification {words[0]} (baseline {words[1]}). "
                    "Run `ai-dev flow status`.")
        raise workflow.Refused("use /v2-approve <spec-id> <digest>, /v2-approve exception <rule> <reason> or "
                               "/v2-approve decision <id> <urgent|deferrable|irrelevant|waived|applied>")
    if name == "stop":
        workflow.suspend(root, abort=words[:1] == ["abort"])
        return "The run is stopped. Its checkpoint and counters are kept."
    if name == "resume" and words[:1] == ["adopt"] and len(words) == 2:
        found = workflow.adopt(root, words[1], session_id=session, typed=typed)
        rows = "; ".join(f"{k} {len(v)}" for k, v in found["paths"].items())
        return (f"Adopted the work of archive {found['archive']}: base {found['base_revision'][:12]}; {rows}. "
                "No file was changed and no evidence was promoted.")
    if name == "resume":
        observed = owner["revision"] if owner else None
        reconcile = words[:1] == ["reconcile"]
        state = workflow.resume(root, session_id=session, typed=typed, observed_revision=observed,
                                reconcile=reconcile)
        taken = workflow.read_owner(root, state["run_id"])
        note = ""
        if taken and taken["owner"]["session_id"] == session and taken["owner"]["bound_by"] != "start" and \
                (not owner or owner["revision"] != taken["revision"]):
            note = " This session now owns the run."
        return f"Run {state['run_id']} resumed.{note} Run `ai-dev flow status` and continue from its phase."
    if name not in workflow.definitions():
        return None
    state = workflow.start(root, name, argument, session_id=session, typed=typed)
    return f"Run {state['run_id']} started. Run `ai-dev flow status` and follow it."
