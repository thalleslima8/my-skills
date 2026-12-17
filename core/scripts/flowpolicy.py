"""Deterministic delivery rules that the host applies before it acts on Git or GitHub.

Each function takes facts and returns an answer or a list of errors. None of
them runs a command. A host calls them, so a model cannot skip a rule.
"""
from __future__ import annotations

from datetime import datetime
from fnmatch import fnmatchcase
import re

TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert")
SUBJECT = re.compile(r"(?P<type>[a-z]+)(\((?P<scope>[a-z0-9._/-]+)\))?(?P<bang>!)?: (?P<text>\S.*)")
BRANCH = re.compile(r"flow/\d{4}-\d{2}-\d{2}(-[a-z0-9]+)?")
FORCE = {"--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror"}
NO_VERIFY = {"--no-verify", "-n"}
MAX_BYTES_SESSION = 16
MAX_SHOWN_BYTES = 16_000  # about 16 kB of command output in a session (DA-024)
MEDIATION_CALLS = 12
STOP_CALLS = 16


# Git options before the subcommand. An option that is not listed is refused: the host cannot judge it.
# The options that choose another repository, work tree or ref namespace (`-C`, `--git-dir`,
# `--work-tree`, `--namespace`, `--bare`) are refused: a run works only in the project clone.
GIT_GLOBAL_FLAGS = {"-p", "--paginate", "-P", "--no-pager", "--no-replace-objects",
                    "--literal-pathspecs", "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs",
                    "--no-optional-locks"}
GIT_CONFIG_OPTIONS = {"-c", "--config-env", "--exec-path"}  # these change configuration, hooks or programs
# The one configuration option a command may carry, as these two argv items before the subcommand. It
# stops the program that the clone's `core.fsmonitor` names from running. Every other `-c` is refused.
GIT_NO_FSMONITOR = ("-c", "core.fsmonitor=false")
GH_REPOSITORY = {"-R", "--repo", "--hostname"}  # gh finds the repository from the clone; another one is refused
TOOL = re.compile(r"(?i)(?P<tool>git|gh)(?:\.exe)?")  # argv[0] exactly: no path, so the executor runs that name
REF_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # one ref: no wildcard, `+`, `:`, `^` or `~`
COUNTS = (re.compile(r"-\d+"), re.compile(r"-[nU]\d+"), re.compile(r"-[MC]\d*%?"))
STASH_MESSAGE = "flow: changes made before the run"
STASH_COMMANDS = (["push", "-u", "-m", STASH_MESSAGE], ["list"])  # git stash in a run: these argv only


def _spec(flags="", values="", patterns=(), check=None, repeat=""):
    """An allowed command: flags without a value, options with a value, flag patterns and a check.

    `values` lists the options with a value. `-X|--method` names one option in its short and long
    forms. An option with a value occurs once, unless `repeat` names it (by its first form).
    """
    canonical = {name: group.split("|")[0] for group in values.split() for name in group.split("|")}
    return {"flags": set(flags.split()), "values": canonical, "repeat": set(repeat.split()),
            "patterns": patterns, "check": check}


def _options(args, spec, command, split=False):
    """Split the arguments of `command` into (options, positional). Refuse an option the spec does not list.

    An option in `values` takes the next argument, or the text after `=` in a long option, as Git
    and the GitHub CLI do. It occurs once unless the spec lets it repeat, so a later value never
    replaces the checked one. After `--` every argument is positional. With `split`, the result is
    (options, positional before `--`, positional after `--`).
    """
    options, positional, i, rest, seen, before = [], [], 0, False, set(), None
    while i < len(args):
        arg = args[i]
        if rest or arg == "-" or not arg.startswith("-"):
            positional.append(arg)
        elif arg == "--":
            rest, before = True, len(positional)
        else:
            name, equals, value = arg.partition("=") if arg.startswith("--") else (arg, "", "")
            if name in spec["values"]:
                canonical = spec["values"][name]
                if canonical in seen and canonical not in spec["repeat"]:
                    raise ValueError(f"{command}: {arg} occurs more than once")
                seen.add(canonical)
                if not equals:
                    i += 1
                    if i == len(args):
                        raise ValueError(f"{command}: {arg} needs a value")
                    value = args[i]
                options.append((name, value))
            elif equals and name in spec["flags"] and command.startswith("gh "):
                # The GitHub CLI reads `--draft=false` as "not a draft": a flag with a value is not the flag.
                raise ValueError(f"{command}: a flag takes no value in a run: {arg}")
            elif name in spec["flags"] or any(p.fullmatch(arg) for p in spec["patterns"]):
                options.append((name, value if equals else None))
            else:
                raise ValueError(f"{command}: option not allowed in a run: {arg}")
        i += 1
    if split:
        before = len(positional) if before is None else before
        return options, positional[:before], positional[before:]
    return options, positional


def split_arguments(command, args):
    """Read the arguments of an allowed command as the host reads them, which is how Git and gh read them.

    `command` is a Git subcommand (`"show"`) or a gh command (`("api",)`). Return (options as
    (name, value) pairs, positional arguments before `--`, arguments after `--`). Raise ValueError
    for an option that the command does not allow, so a caller never reads a form that the host refuses.
    """
    if isinstance(command, tuple):
        return _options(args, GH_COMMANDS[command], "gh " + " ".join(command), split=True)
    return _options(args, GIT_COMMANDS[command], "git " + command, split=True)


def _ref(name):
    return bool(REF_NAME.fullmatch(name)) and ".." not in name and not name.endswith((".lock", "/"))


def _run_branch_errors(name, *, default_branch, run_branch, verb, what):
    """A run writes only to its own branch: flow/<date>, or `run_branch` when the host names it."""
    if default_branch is not None and name in {default_branch, "refs/heads/" + default_branch}:
        return [f"never {verb} the default branch"]
    if (name == run_branch) if run_branch is not None else bool(BRANCH.fullmatch(name)):
        return []
    if default_branch is None:
        return [f"the default branch is unknown: {what} names only a flow/<date> run branch, not {name!r}"]
    return [f"{what} names only the run branch, not {name!r}"]


def _no_positional(options, positional, **_):
    return ["this command takes no positional argument: " + " ".join(positional)] if positional else []


def _file_errors(options, names):
    """A file option names a relative path inside the project, outside `.git`: the host cannot judge another file."""
    errors = []
    for name, value in options:
        if name not in names:
            continue
        parts = [part.lower() for part in re.split(r"[\\/]", value)]
        if (not value or value.startswith(("/", "\\", "~", "-")) or re.match(r"[A-Za-z]:", value)
                or ".." in parts or ".git" in parts):
            errors.append(f"{name} names a relative file inside the project, not {value!r}")
    return errors


def _diff_errors(options, positional, **_):
    """`git diff` with a path outside the work tree reads that file (`--no-index` is implied)."""
    outside = [p for p in positional if p.startswith(("/", "\\", "~")) or re.match(r"[A-Za-z]:", p)
               or ".." in re.split(r"[\\/]", p)]
    return ["git diff compares only revisions and paths inside the project: " + " ".join(outside)] if outside else []


def _commit_errors(options, positional, **_):
    return _no_positional(options, positional) + _file_errors(options, {"-F", "--file"})


def _one_target(options, positional, **_):
    """A pull request or a run of this repository: a number or a branch name, never a URL."""
    if len(positional) > 1 or not all(_ref(p) for p in positional):
        return ["this command names at most one pull request or run of this repository: a number or a branch"]
    return _file_errors(options, {"-F", "--body-file"})


def _push_errors(options, positional, *, default_branch, run_branch):
    if len(positional) != 2 or positional[0] != "origin":
        hint = "a push names origin and the run branch: git push [-u] origin <run-branch>"
        return ["the default branch is unknown: " + hint if default_branch is None else hint]
    return _run_branch_errors(positional[1], default_branch=default_branch, run_branch=run_branch,
                              verb="push to", what="a push")


def _switch_errors(options, positional, *, default_branch, run_branch):
    created = [value for name, value in options if name in {"-c", "--create"}]
    if len(created) > 1:
        return ["git switch creates one branch"]
    if created:
        if len(positional) > 1 or not all(_ref(p) for p in positional):
            return ["git switch -c names a run branch and at most one start point"]
        return _run_branch_errors(created[0], default_branch=default_branch, run_branch=run_branch,
                                  verb="create", what="a new branch")
    if len(positional) != 1:
        return ["git switch names one run branch"]
    return _run_branch_errors(positional[0], default_branch=default_branch, run_branch=run_branch,
                              verb="switch to", what="a switch")


def _fetch_errors(options, positional, **_):
    if positional and positional[0] != "origin":
        return ["a fetch reads only from origin"]
    bad = [r for r in positional[1:] if not _ref(r)]
    return ["a fetch refspec names one ref and writes no local branch: " + " ".join(bad)] if bad else []


def _ls_remote_errors(options, positional, **_):
    return ["ls-remote reads only origin"] if positional and positional[0] != "origin" else []


def _remote_errors(options, positional, **_):
    if positional != ["get-url", "origin"]:
        return ["git remote only reads the URL of origin: git remote get-url origin"]
    return []


def _branch_list_errors(options, positional, **_):
    if positional and not any(name in {"--list", "-l"} for name, _ in options):
        return ["git branch only lists branches in a run"]
    return []


def _move_errors(options, positional, **_):
    return [] if len(positional) >= 2 else ["git mv names a source and a destination"]


def _pr_create_errors(options, positional, *, default_branch, run_branch):
    errors = _no_positional(options, positional) + _file_errors(options, {"-F", "--body-file"})
    for name, value in options:
        if name in {"-H", "--head"}:
            errors += _run_branch_errors(value, default_branch=default_branch, run_branch=run_branch,
                                         verb="open a pull request from", what="a pull request head")
        if name in {"-B", "--base"} and (default_branch is None or value != default_branch):
            errors.append("a pull request targets the default branch only")
    return errors


# The GraphQL lexical tokens (GraphQL specification, section 2.1), read left to right as the server
# reads them. A block string ("""...""", with its `\"""` escape) is refused, not read, and so are a
# string escape and a character that the specification does not define: the host refuses a
# document that it cannot lex exactly like the server.
GRAPHQL_TOKEN = re.compile(
    r'(?P<ignored>[﻿ \t,]+|\r\n|\r|\n|#[^\r\n]*)'
    r'|(?P<block>""")'
    r'|(?P<string>"(?:[^"\\\r\n]|\\u[0-9A-Fa-f]{4}|\\["\\/bfnrt])*")'
    r'|(?P<name>[_A-Za-z][_0-9A-Za-z]*)'
    r'|(?P<number>-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)'
    r'|(?P<punctuator>\.\.\.|[!$&():=@\[\]{|}])')
GRAPHQL_MUTATION = re.compile(r"\s*mutation\b\s*(?:[A-Za-z_]\w*)?\s*(?:\([^()]*\))?\s*\{(?P<body>.*)\}\s*", re.S)


def _graphql_tokens(document):
    """Return the significant tokens of `document` as (kind, text), or None if the host cannot lex it."""
    tokens, i = [], 0
    while i < len(document):
        match = GRAPHQL_TOKEN.match(document, i)
        if match is None or match.lastgroup == "block":
            return None
        if match.lastgroup != "ignored":
            tokens.append((match.lastgroup, match.group()))
        i = match.end()
    return tokens


def _graphql_errors(document):
    """A GraphQL document is a read, or the one review-thread reply that the legacy flow documents."""
    tokens = _graphql_tokens(document)
    if tokens is None:
        return ["a GraphQL document with a block string, an unknown escape or an unknown character is refused"]
    if not any(kind == "name" and text in {"mutation", "subscription"} for kind, text in tokens):
        return []
    text = " ".join('""' if kind == "string" else text for kind, text in tokens)
    match = GRAPHQL_MUTATION.fullmatch(text)
    if match:
        body = match["body"]
        for pair in (re.compile(r"\([^()]*\)"), re.compile(r"\{[^{}]*\}")):
            while pair.search(body):
                body = pair.sub(" ", body)
        if body.split() == ["addPullRequestReviewThreadReply"]:
            return []
    return ["a GraphQL mutation is refused, except one addPullRequestReviewThreadReply"]


def _api_errors(options, positional, **_):
    if len(positional) != 1:
        return ["gh api names one endpoint"]
    method, fields, errors = None, [], []
    if "://" in positional[0] or positional[0].startswith("//"):
        errors.append("gh api names a path of the GitHub API, not a URL")
    for name, value in options:
        if name in {"-X", "--method"}:
            method = value.upper()
        elif name in {"-f", "--raw-field", "-F", "--field"}:
            key, _, field_value = value.partition("=")
            if name in {"-F", "--field"} and field_value.startswith("@"):
                errors.append("a field read from a file cannot be checked: " + key)
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) or key in {k for k, _ in fields}:
                errors.append("a field is a plain name that occurs once (no `[]` or nested key): " + key)
            fields.append((key, field_value))
        elif name in {"-H", "--header"} and (not value.replace(" ", "").lower().startswith("accept:")
                                             or "\r" in value or "\n" in value):
            errors.append("gh api sends only one Accept header")
    if positional[0].split("?", 1)[0].strip("/").lower() == "graphql":
        queries = [v for k, v in fields if k == "query"]
        if (method is not None or len(queries) != 1 or any(k == "operationName" for k, _ in fields)
                or "?" in positional[0]):
            errors.append("a GraphQL call carries one query field, no method, no operationName and no URL query")
        else:
            errors += _graphql_errors(queries[0])
    elif method not in {None, "GET"} or (method is None and fields):
        errors.append("gh api reads only: a REST call uses GET (fields without -X GET send a POST)")
    return errors


READ_DIFF = ("--stat --numstat --shortstat --name-only --name-status --summary --raw -p --patch --no-patch -s "
             "--quiet --exit-code --cached --staged --no-ext-diff --no-textconv --no-color --color -z "
             "--word-diff --check --no-renames --find-renames -w --ignore-all-space "
             "--ignore-space-change --merge-base --abbrev --full-index --unified --relative")
READ_LOG = READ_DIFF + (" --oneline --format --pretty --graph --decorate --no-decorate --abbrev-commit --reverse "
                        "--first-parent --no-merges --merges --all --follow --date --left-right --topo-order "
                        "--date-order")
# Options that Git reads with their value in the next argument too, so the host reads them the same way.
READ_LOG_VALUES = "-n|--max-count --skip --since --until --after --before --author --grep --diff-filter"

# The Git commands of a run: the ones the legacy flow documents (flow-execution E0-E6, spike `git mv`)
# and read-only inspection. Every other subcommand, option or form is refused. `git stash` is
# handled apart: only the argv in STASH_COMMANDS.
GIT_COMMANDS = {
    "status": _spec("--porcelain --short -s --branch -b -z --untracked-files --ignored --long -v --verbose "
                    "--ahead-behind --no-ahead-behind --renames --no-renames",
                    patterns=(re.compile(r"-u(?:no|normal|all)?"),)),
    "diff": _spec(READ_DIFF, "--diff-filter", COUNTS, check=_diff_errors),
    "log": _spec(READ_LOG, READ_LOG_VALUES, COUNTS, repeat="--author --grep"),
    "show": _spec(READ_LOG, READ_LOG_VALUES, COUNTS, repeat="--author --grep"),
    "rev-parse": _spec("--abbrev-ref --verify --short --show-toplevel --git-dir --git-common-dir "
                       "--absolute-git-dir --is-inside-work-tree --show-prefix --symbolic-full-name -q --quiet",
                       "--git-path"),
    "rev-list": _spec("--count --left-right --reverse --first-parent --no-merges --merges --all",
                      "-n|--max-count", COUNTS),
    "ls-files": _spec("--others -o --exclude-standard --cached -c --modified -m --deleted -d -z "
                      "--error-unmatch --full-name --stage -s --unmerged -u"),
    "remote": _spec("", check=_remote_errors),
    "ls-remote": _spec("--heads --branches --tags --refs --symref -q --quiet --exit-code", check=_ls_remote_errors),
    "branch": _spec("--show-current --list -l -a --all -r --remotes -v -vv --no-color",
                    "--format --sort --contains --merged --no-merged --points-at", check=_branch_list_errors),
    "fetch": _spec("-q --quiet --no-tags", check=_fetch_errors),
    "switch": _spec("-q --quiet", "-c|--create", check=_switch_errors),
    "add": _spec("-A --all -u --update -v --verbose -N --intent-to-add"),
    "mv": _spec("-k -v --verbose -n --dry-run", check=_move_errors),
    "commit": _spec("-q --quiet", "-F|--file -m|--message", check=_commit_errors, repeat="-m"),
    "push": _spec("-u --set-upstream", check=_push_errors),
}
GIT_REASONS = {"merge": "never merge: a person merges", "config": "never change the Git configuration in a run",
               "reset": "never discard work or move a branch with reset", "update-ref": "never write a ref directly",
               "checkout": "git checkout is refused: switch to a run branch with git switch",
               "clean": "never delete untracked files", "rebase": "never rewrite the history of a run",
               "stash": f'git stash runs only as `git stash push -u -m "{STASH_MESSAGE}"` or `git stash list`'}

# The GitHub CLI commands of a run, on the repository of the clone. `gh pr ready` stays refused (no
# authorization in the host): see docs/v2/evidence.md. `gh api` reads, or posts the one
# review-thread reply (`_graphql_errors`).
GH_COMMANDS = {
    ("auth", "status"): _spec("-a --active", check=_no_positional),
    ("repo", "view"): _spec("", "--json -q|--jq -t|--template", check=_no_positional),
    ("pr", "create"): _spec("-d --draft", "-B|--base -H|--head -t|--title -F|--body-file -b|--body",
                            check=_pr_create_errors),
    ("pr", "edit"): _spec("", "-t|--title -F|--body-file -b|--body", check=_one_target),
    ("pr", "comment"): _spec("", "-F|--body-file -b|--body", check=_one_target),
    ("pr", "checks"): _spec("--watch --fail-fast --required", "-i|--interval --json -q|--jq", check=_one_target),
    ("pr", "view"): _spec("-c --comments", "--json -q|--jq -t|--template", check=_one_target),
    ("pr", "diff"): _spec("--name-only --patch", "--color", check=_one_target),
    ("pr", "list"): _spec("", "-H|--head -B|--base -s|--state -L|--limit -A|--author -S|--search --json -q|--jq",
                          check=_no_positional),
    ("run", "list"): _spec("", "-b|--branch -c|--commit -L|--limit -w|--workflow -s|--status -e|--event "
                               "-u|--user --json -q|--jq", check=_no_positional),
    ("run", "watch"): _spec("--exit-status --compact", "-i|--interval", check=_one_target),
    ("run", "view"): _spec("--log --log-failed --exit-status -v --verbose",
                           "-j|--job -a|--attempt --json -q|--jq -t|--template", check=_one_target),
    ("run", "rerun"): _spec("--failed", check=_one_target),
    ("api",): _spec("--paginate --slurp -i --include --silent --verbose",
                    "-X|--method -f|--raw-field -F|--field -H|--header -q|--jq -t|--template --cache",
                    check=_api_errors, repeat="-f -F -H"),
}
GH_REASONS = {("pr", "merge"): "never merge or close a pull request: a person decides",
              ("pr", "close"): "never merge or close a pull request: a person decides",
              ("pr", "ready"): "do not change the draft state of a pull request without authorization",
              ("repo", "delete"): "never delete a repository or a release",
              ("release", "delete"): "never delete a repository or a release"}


def _git_command(args):
    """Split `git [global options] <subcommand> <arguments>`. Refuse an option the host cannot judge.

    `-c core.fsmonitor=false` (GIT_NO_FSMONITOR) is the one configuration option that passes.
    """
    i = 0
    while i < len(args):
        arg = args[i]
        if not arg.startswith("-"):
            return arg, args[i + 1:]
        name = arg.split("=", 1)[0]
        if tuple(args[i:i + 2]) == GIT_NO_FSMONITOR:
            i += 2
            continue
        if arg in GIT_CONFIG_OPTIONS or name in GIT_CONFIG_OPTIONS:
            raise ValueError("never change the Git configuration or programs in a run command: " + arg)
        if name in {"-C", "--git-dir", "--work-tree", "--namespace", "--bare"} or arg.startswith("-C"):
            raise ValueError("a run works only in the project clone: " + arg)
        if arg not in GIT_GLOBAL_FLAGS:
            raise ValueError("unknown Git option before the subcommand: " + arg)
        i += 1
    return "", []


def _gh_command(args):
    """Return (command words, arguments) of `gh`. Refuse an option that names another repository or host."""
    for arg in args:
        if arg.split("=", 1)[0] in GH_REPOSITORY or arg.startswith("-R"):
            raise ValueError("a run works only on the repository of the clone: " + arg)
    kept = list(args)
    if kept[:1] == ["api"]:
        return ("api",), kept[1:]
    if len(kept) < 2 or kept[0].startswith("-") or kept[1].startswith("-"):
        raise ValueError("unknown GitHub CLI option or command form: " + " ".join(kept[:2]))
    return (kept[0], kept[1]), kept[2:]


def _git_errors(args, context):
    sub, rest = _git_command(args)
    if sub == "stash":
        return [] if rest in STASH_COMMANDS else [GIT_REASONS["stash"]]
    if "--no-verify" in rest or (sub == "commit" and set(rest) & NO_VERIFY):
        return ["never bypass hooks: a failing hook is a failed gate"]
    if sub == "push" and any(a in FORCE or a.startswith(("--force", "+")) for a in rest):
        return ["never force-push: a rejected push stops the run"]
    spec = GIT_COMMANDS.get(sub)
    if spec is None:
        return [GIT_REASONS.get(sub, f"git {sub or '<no subcommand>'} is not a run command")]
    options, positional = _options(rest, spec, "git " + sub)
    return spec["check"](options, positional, **context) if spec["check"] else []


def _gh_errors(args, context):
    command, rest = _gh_command(args)
    spec = GH_COMMANDS.get(command)
    if spec is None:
        if command[0] == "alias":
            return ["never define a GitHub CLI alias in a run"]
        return [GH_REASONS.get(command, f"gh {' '.join(command)} is not a run command")]
    options, positional = _options(rest, spec, "gh " + " ".join(command))
    return spec["check"](options, positional, **context)


def git_errors(argv, *, default_branch, run_branch=None):
    """Allow only the Git and GitHub commands of a run. Everything else is refused (an allowlist).

    An unknown tool, subcommand, option or form is refused: the host cannot judge it. The tool is
    `git` or `gh` by name (any case, optional `.exe`), never a path, because the executor runs
    argv[0] as given. A command works only in the project clone and on its repository. A push is
    only `git push [-u] origin <run-branch>`. The run branch is `run_branch` when the host names
    it, otherwise a flow/<date> branch, and never the default branch. `default_branch=None` means
    that the host could not find the default branch.
    """
    if not argv or any(type(a) is not str for a in argv):
        return ["a command is a non-empty list of strings"]
    if run_branch is not None and (not _ref(run_branch) or run_branch == default_branch):
        return ["the run branch must be one branch name and not the default branch"]
    tool = TOOL.fullmatch(argv[0])
    if tool is None:
        return ["only git and gh run through the host, by name without a path: " + argv[0]]
    context = {"default_branch": default_branch, "run_branch": run_branch}
    try:
        if tool["tool"].lower() == "git":
            return _git_errors(list(argv[1:]), context)
        return _gh_errors(list(argv[1:]), context)
    except ValueError as error:
        return [str(error)]


def commit_errors(message, *, decisions=(), deviations=()):
    """Check the shape of a commit message. The imperative test is a heuristic."""
    lines = message.rstrip("\n").split("\n")
    errors = []
    match = SUBJECT.fullmatch(lines[0])
    if not match or match["type"] not in TYPES:
        return ["subject must be type(scope): description with a known type"]
    text = match["text"]
    if len(lines[0]) > 72:
        errors.append("subject is longer than 72 characters")
    if text.endswith("."):
        errors.append("subject must not end with a period")
    first = text.split()[0].lower()
    if first[0].isupper() or re.search(r"(ed|ing)$", first) or (first.endswith("s") and not re.search(
            r"(ss|us|is)$", first)):
        errors.append("start the description with an imperative verb")
    if len(lines) > 1 and lines[1]:
        errors.append("leave one blank line after the subject")
    body = "\n".join(lines[2:])
    for label, items in (("Decisions:", decisions), ("Deviations:", deviations)):
        if items and label not in body:
            errors.append(f"the body must carry {label}")
        for item in items:
            if item not in body:
                errors.append(f"the body does not mention {item}")
    return errors


def run_branch(date, default_branch):
    """The one branch of a run, made from the default branch."""
    name = f"flow/{date}"
    if not BRANCH.fullmatch(name) or default_branch in {name, ""}:
        raise ValueError("invalid run branch")
    return name


def tree_errors(porcelain, *, resumable=False):
    """A run starts on a clean tree, unless it resumes a run of its own."""
    if porcelain.strip() and not resumable:
        return ["the working tree has changes that do not belong to a run"]
    return []


class Unclear(ValueError):
    """A workflow form that the host cannot read with certainty. The CI mode is then `unknown`."""


KEY = r"""(?:"[^"\\]*"|'[^']*'|[A-Za-z0-9_][A-Za-z0-9_./-]*)"""  # a mapping key that the host reads


def _glob(pattern):
    """A GitHub filter pattern as a regular expression: `*`, `**`, `?` and `+` after a character, `[...]`."""
    out, i, atom = "", 0, False
    while i < len(pattern):
        char = pattern[i]
        if pattern.startswith("**", i):
            out, i, atom = out + ".*", i + 2, False
        elif char == "*":
            out, i, atom = out + "[^/]*", i + 1, False
        elif char in "?+":
            if not atom:
                raise Unclear("filter pattern " + pattern)
            out, i, atom = out + char, i + 1, False
        elif char == "[":
            end = pattern.find("]", i + 1)
            body = pattern[i + 1:end]
            if end < 0 or not re.fullmatch(r"[A-Za-z0-9._/-]+", body) or body[0] == "-" or body[-1] == "-":
                raise Unclear("filter pattern " + pattern)
            out, i, atom = out + "[" + body.replace("/", "\\/").replace(".", "\\.") + "]", end + 1, True
        elif char == "\\" and i + 1 < len(pattern):
            out, i, atom = out + re.escape(pattern[i + 1]), i + 2, True
        elif char in "\\]{}()|^$":
            raise Unclear("filter pattern " + pattern)
        else:
            out, i, atom = out + re.escape(char), i + 1, True
    try:
        return re.compile(out)
    except re.error:
        raise Unclear("filter pattern " + pattern) from None


def matches(patterns, branch):
    """GitHub order: a later `!pattern` removes a match of an earlier pattern."""
    matched = False
    for pattern in patterns:
        if pattern.startswith("!"):
            if _glob(pattern[1:]).fullmatch(branch):
                matched = False
        elif _glob(pattern).fullmatch(branch):
            matched = True
    return matched


def _strip_comment(line):
    quote = None
    for i, char in enumerate(line):
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"" and (i == 0 or line[i - 1] in " \t[{,:-"):
            quote = char
        elif char == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i]
    return line


def _scalar(text):
    text = text.strip()
    if not text or text in {"~", "null", "Null", "NULL"}:
        return None
    if text[0] in "&*!|>%@`?":
        raise Unclear("anchor, alias, tag or block scalar: " + text)
    if text[0] in "'\"":
        if len(text) < 2 or text[-1] != text[0] or text[0] in text[1:-1] or (text[0] == '"' and "\\" in text):
            raise Unclear("quoted value: " + text)
        return text[1:-1]
    if ": " in text or text.endswith(":") or text[0] in "[]{},":
        raise Unclear("value: " + text)
    return text


def _flow(text):
    """A flow collection (`[a, b]`, `{push: {}}`) with plain or simply quoted scalars."""
    def value(i):
        while i < len(text) and text[i] in " \t":
            i += 1
        if i >= len(text):
            raise Unclear("flow collection: " + text)
        if text[i] in "[{":
            closing, items, mapping = "]}"["[{".index(text[i])], [], {}
            i += 1
            while True:
                while i < len(text) and text[i] in " \t":
                    i += 1
                if i < len(text) and text[i] == closing:
                    return (items if closing == "]" else mapping), i + 1
                item, i = value(i)
                while i < len(text) and text[i] in " \t":
                    i += 1
                if closing == "}":
                    if not isinstance(item, str) or item in mapping:
                        raise Unclear("flow mapping: " + text)
                    child = None
                    if i < len(text) and text[i] == ":":
                        child, i = value(i + 1)
                    mapping[item] = child
                else:
                    items.append(item)
                while i < len(text) and text[i] in " \t":
                    i += 1
                if i < len(text) and text[i] == ",":
                    i += 1
                elif not (i < len(text) and text[i] == closing):
                    raise Unclear("flow collection: " + text)
        end = i
        if text[i] in "'\"":
            end = text.find(text[i], i + 1)
            if end < 0:
                raise Unclear("flow collection: " + text)
            end += 1
        else:
            while end < len(text) and text[end] not in ",[]{}" and not (
                    text[end] == ":" and (end + 1 == len(text) or text[end + 1] in " \t,]}")):
                end += 1
        return _scalar(text[i:end]), end

    found, i = value(0)
    if text[i:].strip():
        raise Unclear("flow collection: " + text)
    return found


def _balanced(text):
    depth = 0
    for char in text:
        depth += (char in "[{") - (char in "]}")
    return depth == 0


def _node(lines, i):
    """Parse the block node at lines[i]: a mapping, a sequence of scalars or flow collections."""
    indent = lines[i][0]
    if lines[i][1] == "-" or lines[i][1].startswith("- "):
        items = []
        while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
            item = lines[i][1][2:].strip()
            if item and item[0] in "[{":
                item, i = _joined(lines, i, item)
                items.append(_flow(item))
            elif re.match(KEY + r"[ \t]*:(?:[ \t]|$)", item):  # a mapping item, such as `- cron: '0 0 * * *'`
                block, i = [(indent + 2, item)], i + 1
                while i < len(lines) and lines[i][0] > indent:
                    block, i = block + [lines[i]], i + 1
                value, used = _node(block, 0)
                if used != len(block):
                    raise Unclear("block sequence")
                items.append(value)
            else:
                items.append(_scalar(item))
                i += 1
        if i < len(lines) and lines[i][0] >= indent and not (lines[i][0] == indent and ":" in lines[i][1]):
            raise Unclear("block sequence")
        return items, i
    mapping = {}
    while i < len(lines) and lines[i][0] == indent:
        match = re.fullmatch(r"""(?:"([^"\\]*)"|'([^']*)'|([A-Za-z0-9_][A-Za-z0-9_./-]*))[ \t]*:(?:[ \t]+(.*))?""",
                             lines[i][1])  # the same key forms as KEY, with groups
        if not match:
            raise Unclear("mapping line: " + lines[i][1])
        key = next(g for g in match.groups()[:3] if g is not None)
        rest = (match[4] or "").strip()
        if key in mapping:
            raise Unclear("duplicate key: " + key)
        if not rest:
            i += 1
            nested = i < len(lines) and (lines[i][0] > indent or (
                lines[i][0] == indent and lines[i][1].startswith("- ")))
            mapping[key], i = _node(lines, i) if nested else (None, i)
        elif rest[0] in "[{":
            rest, i = _joined(lines, i, rest)
            mapping[key] = _flow(rest)
        else:
            mapping[key] = _scalar(rest)
            i += 1
        if i < len(lines) and lines[i][0] > indent:
            raise Unclear("indentation")
    return mapping, i


def _joined(lines, i, text):
    """A flow collection that continues on the next lines, up to its closing bracket."""
    indent, i = lines[i][0], i + 1
    while not _balanced(text) and i < len(lines) and lines[i][0] >= indent:
        text, i = text + " " + lines[i][1], i + 1
    if not _balanced(text):
        raise Unclear("flow collection: " + text)
    return text, i


FILTERS = {"branches": "branches", "branches-ignore": "ignore", "tags": "tags", "tags-ignore": "tags",
           "paths": "paths", "paths-ignore": "paths", "types": None}


def triggers(text):
    """Read `on:` from a workflow: {event: {"branches": [...]|None, "ignore": [...]|None, "paths": bool}}.

    A push filter that names only tags gives `"branches": []`: no branch push runs it. A form that
    the host cannot read with certainty (an anchor, an alias, a tag, a block scalar, an unknown filter,
    a glob it does not know) raises `Unclear`. Comments, a BOM, flow collections over several lines
    and block sequences are read.
    """
    text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for raw in text.split("\n"):
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        content = line.lstrip(" ")
        if content.startswith("\t"):
            raise Unclear("tab indentation")
        lines.append((len(line) - len(content), content))
    if lines and lines[0] == (0, "---"):
        lines = lines[1:]
    if any(content in {"---", "..."} or content.startswith("--- ") for _, content in lines):
        raise Unclear("more than one document")
    top = [index for index, (indent, _) in enumerate(lines) if indent == 0]
    starts = [index for index in top if re.match(r"""(?:on|"on"|'on')[ \t]*:(?:[ \t]|$)""", lines[index][1])]
    for index in top:
        if not re.match(KEY + r"[ \t]*:(?:[ \t]|$)", lines[index][1]):
            raise Unclear("top-level line: " + lines[index][1])
    if len(starts) > 1:
        raise Unclear("more than one `on` key")
    if not starts:
        return {}
    end = next((index for index in top if index > starts[0]), len(lines))
    section, _ = _node(lines[starts[0]:end], 0)
    on = next(iter(section.values()))
    if isinstance(on, str):
        on = [on]
    if isinstance(on, list):
        if not on or not all(isinstance(name, str) for name in on):
            raise Unclear("event list")
        on = dict.fromkeys(on)
    if not isinstance(on, dict) or not on:
        raise Unclear("`on` value")
    events = {}
    for name, config in on.items():
        if name not in {"push", "pull_request", "pull_request_target"}:
            continue
        if config is None:
            config = {}
        if not isinstance(config, dict) or not set(config) <= set(FILTERS):
            raise Unclear("filters of " + name)
        found = {"branches": None, "ignore": None, "paths": False}
        tags = False
        for field, value in config.items():
            if isinstance(value, str):
                value = [value]
            if FILTERS[field] is None:
                continue
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                raise Unclear(f"{name}.{field}")
            if FILTERS[field] == "paths":
                found["paths"] = True
            elif FILTERS[field] == "tags":
                tags = True
            else:
                if found[FILTERS[field]] is not None or (field == "branches-ignore" and found["branches"] is not None) \
                        or (field == "branches" and found["ignore"] is not None):
                    raise Unclear("both branches and branches-ignore in " + name)
                found[FILTERS[field]] = value
        if tags and found["branches"] is None and found["ignore"] is None:
            found["branches"] = []
        events[name] = found
    return events


def ci_mode(workflows, branch, default_branch):
    """`push`, `pull-request`, `unknown` or `none` from workflow texts. Never a question for the user.

    `unknown` means that a workflow could run CI but the host cannot read it with certainty, or that
    a pull request filter needs the default branch and `default_branch` is None. A run treats
    `unknown` as CI expected, never as "no CI configured".
    """
    mode, may_skip, unclear = "none", False, False
    for text in workflows:
        try:
            found = triggers(text)
            push = found.get("push")
            if push is not None and (push["branches"] is None or matches(push["branches"], branch)) and not (
                    push["ignore"] and matches(push["ignore"], branch)):
                mode, may_skip = "push", may_skip or push["paths"]
            for name in ("pull_request", "pull_request_target"):
                pull = found.get(name)
                if pull is None:
                    continue
                if (pull["branches"] is not None or pull["ignore"]) and default_branch is None:
                    raise Unclear("the default branch is unknown")
                if (pull["branches"] is None or matches(pull["branches"], default_branch)) and not (
                        pull["ignore"] and matches(pull["ignore"], default_branch)) and mode != "push":
                    mode, may_skip = "pull-request", may_skip or pull["paths"]
        except Unclear:
            unclear = True
    if unclear and mode != "push":
        return {"mode": "unknown", "may_have_no_run": True}
    return {"mode": mode, "may_have_no_run": may_skip}


INFRA = re.compile(r"(runner|network|timed? ?out|timeout|cancel|outage|service unavailable|"
                   r"econnreset|503|rate limit)", re.I)


def ci_decision(run, *, reruns_used):
    """Decide the next step for a finished CI run for the exact commit under test."""
    if run is None:
        return {"action": "report", "reason": "no run for this commit; do not assume success"}
    if run["conclusion"] == "success":
        return {"action": "continue", "reason": "passed"}
    infra = run["conclusion"] == "cancelled" or bool(INFRA.search(run.get("failure_summary", "")))
    if infra and reruns_used < 1:
        return {"action": "rerun-failed", "reason": "one re-run for a flaky or infrastructure failure"}
    return {"action": "fix-round", "reason": "failure counts against the fix budget"}


def session_action(agent_calls, *, mediation=False):
    """Stop at an epic boundary after 16 calls, or after 12 in a mediation session."""
    limit = MEDIATION_CALLS if mediation else STOP_CALLS
    return "stop-at-boundary" if agent_calls >= limit else "continue"


def select_epics(epics, names=()):
    """Scope of a run: every epic, or the named ones. A name that matches nothing stops the run.

    An epic is {"slug", "title", "path", "state", "depends_on", "pending"}. `state` is
    "in-progress", "backlog" or "done". Done epics are never run.
    """
    runnable = [e for e in epics if e["state"] != "done"]
    if not names:
        return sorted(runnable, key=lambda e: (e["state"] != "in-progress",))
    chosen = []
    for name in names:
        hit = [e for e in runnable if name in (e["slug"], e["title"], e["path"])]
        if not hit:
            raise ValueError(f"no epic matches '{name}'")
        chosen += [e for e in hit if e not in chosen]
    return chosen


def order_epics(epics, all_epics):
    """Return (ordered, skipped, nothing_pending). Dependencies come first; a cycle stops the run."""
    state = {e["slug"]: e["state"] for e in all_epics}
    in_scope = {e["slug"]: e for e in epics}
    skipped, ready = [], {}
    for slug, epic in in_scope.items():
        outside = [d for d in epic["depends_on"] if d not in in_scope and state.get(d) != "done"]
        if outside:
            skipped.append({"slug": slug, "reason": "depends on " + ", ".join(outside) + ", not done and not in scope"})
        else:
            ready[slug] = epic
    # An epic that waits on a skipped epic is skipped as well.
    changed = True
    while changed:
        changed = False
        for slug in list(ready):
            blocked = [d for d in ready[slug]["depends_on"] if d in {s["slug"] for s in skipped}]
            if blocked:
                skipped.append({"slug": slug, "reason": "depends on skipped " + ", ".join(blocked)})
                del ready[slug]
                changed = True
    ordered, done = [], set()
    # in-progress epics first, then backlog, each folder ordered by its dependencies
    for folder in ("in-progress", "backlog"):
        group = [s for s, e in ready.items() if e["state"] == folder]
        while group:
            step = [s for s in group if all(d in done or state.get(d) == "done" or d not in group
                                            for d in ready[s]["depends_on"])]
            if not step:
                raise ValueError("dependency cycle among: " + ", ".join(sorted(group)))
            for slug in step:
                ordered.append(ready[slug])
                done.add(slug)
                group.remove(slug)
    nothing = [e["slug"] for e in ordered if not e["pending"]]
    return [e for e in ordered if e["pending"]], skipped, nothing


MARKER = "<!-- /flow -->"


def pending_feedback(threads, reviews, comments, *, user):
    """What a comment round must read: unresolved threads, and bodies after the last marked reply.

    `threads` are review threads with `isResolved` and `comments` (author, body, createdAt, url).
    `reviews` and `comments` are lists of {author, body, createdAt, url}. ISO timestamps compare as text.
    A thread whose last comment is a marked reply and has nothing newer from the user waits for the user.
    """
    waiting = []
    for thread in threads:
        if thread["isResolved"]:
            continue
        last = thread["comments"][-1]
        # A flag waits for the user even when the host posted it from the user's own account.
        if carries(last["body"], FLAG_MARKER) or (MARKER in last["body"] and last["author"] != user):
            continue
        waiting.append(thread)
    replies = [c["createdAt"] for c in comments + reviews if MARKER in c["body"]]
    for thread in threads:
        replies += [c["createdAt"] for c in thread["comments"] if MARKER in c["body"]]
    since = max(replies, default="")
    fresh = lambda items: [c for c in items if c["createdAt"] > since and MARKER not in c["body"]]
    return {"threads": waiting, "reviews": fresh(reviews), "comments": fresh(comments)}


def reply_text(sha, summary):
    """The reply for a handled thread. It never resolves the thread."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha) or not summary.strip() or "\n" in summary.strip():
        raise ValueError("a reply names a commit and one line")
    return f"Addressed in {sha}: {summary.strip()}\n{MARKER}"


FLAG_MARKER = "<!-- /flow flag -->"
LEVELS = ("must", "should")
CONFIRM = "/flow confirm"
FLAG_LINE = re.compile(r'(?P<rule>\S+) \((?P<level>MUST|SHOULD)\): "')
RULE_ID = re.compile(r"\S+")
APPLIED = ("change", "contradicts-standard")


def flag_reply_text(rule_id, level, rule):
    """The reply for a comment that contradicts a project standard: quote the rule and ask the user.

    The reply carries `FLAG_MARKER` and `MARKER`, so the thread waits for the user. Nothing is applied
    before the user confirms with the line `/flow confirm {rule ID}`.
    """
    if not isinstance(level, str) or level.lower() not in LEVELS:
        raise ValueError("a flag names the level of the rule: MUST or SHOULD")
    if not isinstance(rule_id, str) or not RULE_ID.fullmatch(rule_id.strip()):
        raise ValueError("a flag quotes one rule ID without spaces")
    if not isinstance(rule, str) or not rule.strip() or "\n" in rule.strip():
        raise ValueError("a flag quotes one rule line")
    rule_id = rule_id.strip()
    return (f'{rule_id} ({level.upper()}): "{rule.strip()}"\n'
            "This comment contradicts the rule above. It is not applied unless you reply in this thread "
            f"with this first line: {CONFIRM} {rule_id}\n{FLAG_MARKER}\n{MARKER}")


def instant(text):
    """An ISO 8601 time with a time zone, or None. A naive or malformed value is never a time."""
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        return None
    return moment if moment.utcoffset() is not None else None


def carries(body, marker):
    """A body carries a marker only on a line of its own. A quoted or embedded marker does not count."""
    return marker in (line.strip() for line in body.replace("\r\n", "\n").split("\n"))


def flag_state(thread, *, user):
    """The flag of a review thread: its rule ID, its level, whether the user confirmed it and whether
    the flags of the thread disagree.

    None when the thread carries no flag. `rule` and `level` come from the flag replies. Anybody can post
    a comment that looks like a flag, so every flag of the thread must name the same rule ID and level;
    when they disagree, or one has no valid first line, the state is a conflict that is never confirmed.
    Only a comment by `user` after the last flag, without `MARKER`, with the first line
    `/flow confirm {rule ID}`, confirms it. The flag reply never confirms, whoever posted it. An invalid
    time is never a confirmation.
    """
    flags = [c for c in thread["comments"] if carries(c["body"], FLAG_MARKER)]
    if not flags:
        return None
    named = set()
    for flag in flags:
        match = FLAG_LINE.match(flag["body"])
        named.add((match["rule"], match["level"].lower()) if match else None)
    if len(named) != 1 or None in named:
        return {"rule": None, "level": None, "confirmed": False, "conflict": True}
    (rule, level), = named
    since = instant(flags[-1]["createdAt"])

    def confirms(comment):
        at = instant(comment["createdAt"])
        lines = comment["body"].strip().split("\n")
        return (comment["author"] == user and not carries(comment["body"], MARKER) and at is not None
                and at > since and lines[0].strip() == f"{CONFIRM} {rule}")
    confirmed = since is not None and any(confirms(c) for c in thread["comments"])
    return {"rule": rule, "level": level, "confirmed": confirmed, "conflict": False}


def comment_round_errors(triage, waiting, *, user):
    """Every pending comment has one triage entry, and a flagged comment is applied only as the user confirmed.

    `triage` is valid against `comment-triage.json`; `waiting` is the result of `pending_feedback`. A review
    thread is named by its `id`, a review body or a conversation comment by its `url`. Items of kind `change`
    and `contradicts-standard` are applied; `reply-only` items are answered without a change. A thread with a
    flag is applied only as a `contradicts-standard` item with the rule ID and level of its flags, after
    the user confirmed it; flags that disagree are never applied. A confirmed MUST contradiction needs its rule in `must_exceptions`; a SHOULD one
    needs a deviation with a justification. A comment outside a review thread cannot carry a confirmation.
    """
    threads = {t.get("id"): t for t in waiting["threads"]}
    others = waiting["reviews"] + waiting["comments"]
    errors = ["a pending review thread has no id"] if None in threads else []
    if any(c.get("url") is None for c in others):
        errors.append("a pending review or comment has no url")
    pending = (set(threads) | {c.get("url") for c in others}) - {None}
    names = [item["id"] for item in triage["fix_request"]]
    twice = sorted({n for n in names if names.count(n) > 1})
    errors += [f"comment {n} has more than one triage entry" for n in twice]
    errors += [f"comment {n} has no triage entry" for n in sorted(pending - set(names))]
    errors += [f"triage entry {n} names no pending comment" for n in sorted(set(names) - pending)]
    justified = {d["rule"] for d in triage["deviations"]}
    for item in triage["fix_request"]:
        name, kind, rule, level = item["id"], item["kind"], item.get("rule"), item.get("level")
        thread = threads.get(name)
        flag = flag_state(thread, user=user) if thread else None
        if kind != "contradicts-standard":
            if rule is not None or level is not None:
                errors.append(f"comment {name}: only a contradicts-standard item names a rule and a level")
            elif kind in APPLIED and flag is not None:
                errors.append(f"comment {name} carries a flag: apply it only as a confirmed contradicts-standard item")
        elif rule is None or level is None:
            errors.append(f"comment {name} contradicts a standard but names no rule ID and level")
        elif thread is None:
            errors.append(f"comment {name} is not in a review thread: the user cannot confirm it, so it is not applied")
        elif flag is not None and flag["conflict"]:
            errors.append(f"comment {name}: the flags in its thread disagree on the rule or the level, "
                          "so it is not applied")
        elif flag is None or not flag["confirmed"]:
            errors.append(f"comment {name} contradicts {rule}: flag it in the thread and wait for the user")
        elif (rule, level) != (flag["rule"], flag["level"]):
            errors.append(f"comment {name} names {rule} ({level.upper()}) but the user confirmed "
                          f"{flag['rule']} ({flag['level'].upper()})")
        elif level == "must" and rule not in triage["must_exceptions"]:
            errors.append(f"comment {name} breaks MUST rule {rule}: it needs a MUST exception")
        elif level == "should" and rule not in justified:
            errors.append(f"comment {name} breaks SHOULD rule {rule}: it needs a justified deviation")
    return errors


def deviation_justification_errors(description, rules):
    """Each SHOULD rule an applied comment breaks has a line `- {rule ID}: {justification}` in the
    `## Justified SHOULD deviations` section of the pull request description. Only the text a reader sees
    counts: the heading is a whole line, and HTML comments and fenced code blocks are ignored."""
    lines = visible_lines(description) if isinstance(description, str) else []
    start = heading_index(lines, SECTIONS[3])
    section = []
    if start is not None:
        for line in lines[start + 1:]:
            if SECTION_END.match(line):
                break
            section.append(line.strip())
    return [f"the pull request description does not justify the SHOULD deviation from {rule}"
            for rule in rules
            if not any(re.fullmatch(re.escape(f"- {rule}:") + r"\s+\S.*", line) for line in section)]


HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
SECTION_END = re.compile(r" {0,3}#{1,2}(?:[ \t]|$)")


def visible_lines(text):
    """The lines of a Markdown text that a reader sees: without HTML comments and fenced code blocks."""
    lines, fence = [], None
    for line in HTML_COMMENT.sub("", text.replace("\r\n", "\n")).split("\n"):
        opening = FENCE.match(line)
        if fence is None and opening:
            fence = opening[1]
        elif fence is not None:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence) \
                    and not line.strip().strip(fence[0]):
                fence = None
        else:
            lines.append(line)
    return lines


def heading_index(lines, heading):
    """The index of the first line that is exactly the heading, or None."""
    whole = re.compile(r" {0,3}" + re.escape(heading) + r"[ \t]*")
    return next((index for index, line in enumerate(lines) if whole.fullmatch(line)), None)


def stale_service_errors(services, *, revision):
    """A long-running local service that started before the run revision or the last change serves stale code.

    Each service is valid against `services.json`: {name, started_revision, started_at, last_change_at}.
    The times compare as ISO 8601 instants with a time zone; a naive or malformed time is refused.
    """
    errors = []
    for service in services:
        name = service.get("name") or "an unnamed service"
        started, changed = instant(service.get("started_at")), instant(service.get("last_change_at"))
        if started is None or changed is None:
            errors.append(f"{name} has no valid start time or last change time with a time zone; "
                          "restart it before testing")
        elif service.get("started_revision") != revision:
            errors.append(f"{name} did not start from the run revision; restart it before testing")
        elif started <= changed:
            errors.append(f"{name} started before the last source change; restart it before testing")
    return errors


def pull_request_errors(existing, run_branch, *, complete):
    """One pull request per run. It stays a draft until the run is complete."""
    own = [p for p in existing if p["head"] == run_branch]
    errors = []
    if len(own) > 1:
        errors.append("more than one pull request for the run branch")
    if own and not complete and not own[0]["draft"]:
        errors.append("an incomplete run must keep its pull request as a draft")
    return errors


SECTIONS = ("## Summary", "## Epics — order and why", "## Decisions made during the run",
            "## Justified SHOULD deviations", "## Non-blocking review findings", "## CI")


def description_errors(text):
    """The description records order, decisions, deviations, findings and CI, in this order.

    Each section is a whole heading line that a reader sees, outside HTML comments and fenced code."""
    lines = visible_lines(text)
    positions = [heading_index(lines, s) for s in SECTIONS]
    errors = [f"missing section: {s}" for s, p in zip(SECTIONS, positions) if p is None]
    if not errors and positions != sorted(positions):
        errors.append("sections are out of order")
    return errors


def tail_for_context(text, path_hint, *, limit=100, max_bytes=MAX_SHOWN_BYTES):
    """Keep long output on disk. Return what the session may read now and what goes to a file.

    The session reads the end: at most `limit` lines and `max_bytes` UTF-8 bytes. A final newline
    ends the last line; it is not one more line. A cut never splits a character. The caller writes
    the text to `save_to`; it is not returned here."""
    end = "\n" if text.endswith("\n") else ""
    lines = text[:len(text) - len(end)].split("\n")
    shown = "\n".join(lines[-limit:]) + end
    data = shown.encode("utf-8", "replace")
    if len(data) > max_bytes:
        start = len(data) - max_bytes
        while start < len(data) and data[start] & 0xC0 == 0x80:  # a continuation byte
            start += 1
        shown = data[start:].decode("utf-8")
    if shown == text:
        return {"show": text, "save_to": None, "truncated": False, "omitted": 0, "omitted_bytes": 0}
    return {"show": shown, "save_to": path_hint, "truncated": True,
            "omitted": len(lines) - len(shown[:len(shown) - len(end)].split("\n")),
            "omitted_bytes": len(text.encode("utf-8", "replace")) - len(shown.encode("utf-8"))}


# Secret shapes that the host removes from command output before it saves or shows it. Best effort:
# a secret in another shape stays in the text.
SECRET_SHAPES = (
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.S),
     "[redacted private key]"),
    (re.compile(r"(?i)\b((?:proxy-)?authorization[\"']?\s*[:=]\s*)[^\r\n]+"), r"\1[redacted]"),
    (re.compile(r"(?i)\b((?:set-)?cookie[\"']?\s*[:=]\s*)[^\r\n]+"), r"\1[redacted]"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 [redacted]"),
    (re.compile(r"(?i)(\b[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@"), r"\1[redacted]@"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}"
                r"|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{20,}|A[KS]IA[0-9A-Z]{16}"
                r"|AIza[0-9A-Za-z_-]{35}|npm_[A-Za-z0-9]{36}"
                r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})"), "[redacted]"),
    # The value is the rest of the line: a quoted value can hold an escaped quote, and an unquoted
    # value can hold spaces.
    (re.compile(r"(?i)\b((?:[a-z0-9_.-]*(?:password|passwd|passphrase|passcode|secret|token|api[_-]?key"
                r"|access[_-]?key|private[_-]?key|credentials?)[a-z0-9_.-]*|[a-z0-9_.-]*(?:pass|pwd))"
                r"[\"']?[ \t]*[:=][ \t]*)"
                r"(?!\[redacted)"
                r"([^\s][^\r\n]*)"), r"\1[redacted]"),
)


def redact_secrets(text):
    """Replace the known secret shapes in `text`. Return (text, count). Best effort, not a guarantee."""
    count = 0
    for pattern, replacement in SECRET_SHAPES:
        text, found = pattern.subn(replacement, text)
        count += found
    return text, count


def workspace_errors(facts, *, run_branch, revision):
    """Facts about the working copy at a gate. A result for another head or branch is stale."""
    errors = []
    if facts.get("branch") != run_branch:
        errors.append("the working copy is not on the run branch")
    if facts.get("head") != revision:
        errors.append("stale evidence: the working copy is not at the run revision")
    errors += tree_errors(facts.get("porcelain", "?"))
    return errors


def delivery_policy_errors(facts, *, run_branch, revision):
    """Everything the host checks before it accepts the delivery gate of a run."""
    errors = workspace_errors(facts, run_branch=run_branch, revision=revision)
    default = facts.get("default_branch", "")
    if not BRANCH.fullmatch(run_branch) or run_branch == default:
        errors.append("the run branch is not a flow/<date> branch apart from the default branch")
    errors += commit_errors(facts.get("commit_message", ""), decisions=facts.get("decisions", ()),
                            deviations=facts.get("deviations", ()))
    errors += pull_request_errors(facts.get("pull_requests", []), run_branch,
                                  complete=bool(facts.get("complete")))
    errors += description_errors(facts.get("description", ""))
    return errors


def clean_session_errors(agent_calls, *, run_here=False):
    """A run starts in a session that carries nothing else, unless the request says to run here."""
    if agent_calls > 0 and not run_here:
        return ["this session already carries agent calls; start a new session, the epics are on disk"]
    return []


def github_errors(*, authenticated, has_remote):
    errors = []
    if not authenticated:
        errors.append("GitHub access is not authenticated")
    if not has_remote:
        errors.append("the repository has no GitHub remote")
    return errors


def readiness_needed(pending_items, *, plan_covers_pending):
    """Skip readiness for an epic with 3 or fewer pending items, or one whose plan still covers them."""
    return pending_items > 3 and not plan_covers_pending


CONTINUE_LIMIT = 40
CONTINUE_REASONS = {"answers", "incomplete-done", "review-fix", "polish"}


def agent_action(calls, reason, *, send_available):
    """Continue the agent that did the work only while its context is small."""
    if calls is None or calls > CONTINUE_LIMIT or reason not in CONTINUE_REASONS or not send_available:
        return "fresh"
    return "continue"


def snapshot(files):
    """Digest of reviewed content: {path: bytes} -> {path: sha256}. A gate stores it as its snapshot."""
    import hashlib
    return {path: hashlib.sha256(data).hexdigest() for path, data in files.items()}


def snapshot_delta(previous, current):
    """What changed since the last gate. A new finding outside this delta is a late finding."""
    return {"added": sorted(set(current) - set(previous)),
            "removed": sorted(set(previous) - set(current)),
            "changed": sorted(p for p in set(previous) & set(current) if previous[p] != current[p])}


def run_commit_errors(commits):
    """One commit per epic by the orchestrator, then fix commits that name a reason."""
    errors, seen = [], {}
    for index, commit in enumerate(commits):
        kind, epic = commit.get("kind"), commit.get("epic")
        if commit.get("by") != "orchestrator":
            errors.append(f"commit {index}: only the orchestrator commits")
        if kind == "epic":
            if epic in seen:
                errors.append(f"commit {index}: epic {epic} already has its commit")
            seen[epic] = 0
        elif kind == "fix":
            if epic not in seen:
                errors.append(f"commit {index}: a fix commit follows its epic commit")
            elif commit.get("reason") not in {"review", "ci"}:
                errors.append(f"commit {index}: a fix commit names review or ci")
            else:
                seen[epic] += 1
        else:
            errors.append(f"commit {index}: unknown commit kind")
    return errors


def ci_commands(mode, branch, sha, *, pull_request=None, run_id=None):
    """The commands that watch CI after a push. `none` has nothing to watch."""
    if mode == "none":
        return []
    if pull_request is not None:
        return [["gh", "pr", "checks", str(pull_request), "--watch"]]
    if run_id is None:
        return [["gh", "run", "list", "--branch", branch, "--commit", sha, "--json",
                 "databaseId,name,status,conclusion"]]
    return [["gh", "run", "watch", str(run_id), "--exit-status"]]


def business_approval_errors(before, after, *, actor):
    """Only the user marks an epic as business-approved."""
    pattern = re.compile(r"business[- ]approv", re.I)
    old = {l for l in before.splitlines() if pattern.search(l)}
    new = [l for l in after.splitlines() if pattern.search(l) and l not in old]
    if new and actor != "user":
        return ["only the user marks an epic as business-approved"]
    return []
