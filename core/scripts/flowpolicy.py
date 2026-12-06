"""Deterministic delivery rules that the host applies before it acts on Git or GitHub.

Each function takes facts and returns an answer or a list of errors. None of
them runs a command. A host calls them, so a model cannot skip a rule.
"""
from __future__ import annotations

from fnmatch import fnmatchcase
import re

TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert")
SUBJECT = re.compile(r"(?P<type>[a-z]+)(\((?P<scope>[a-z0-9._/-]+)\))?(?P<bang>!)?: (?P<text>\S.*)")
BRANCH = re.compile(r"flow/\d{4}-\d{2}-\d{2}(-[a-z0-9]+)?")
FORCE = {"--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror"}
NO_VERIFY = {"--no-verify", "-n"}
MAX_BYTES_SESSION = 16
MEDIATION_CALLS = 12
STOP_CALLS = 16


def git_errors(argv, *, default_branch="main"):
    """Refuse the Git and GitHub commands that no run may issue."""
    if not argv or any(not isinstance(a, str) for a in argv):
        return ["a command is a non-empty list of strings"]
    tool, args = argv[0].rsplit("/", 1)[-1].removesuffix(".exe"), list(argv[1:])
    errors = []
    if tool == "git":
        sub = next((a for a in args if not a.startswith("-")), "")
        flags = {a for a in args if a.startswith("-")}
        if sub in {"commit", "push", "merge", "rebase", "am", "cherry-pick"} and flags & {"--no-verify"}:
            errors.append("never bypass hooks: a failing hook is a failed gate")
        if sub == "commit" and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", f) for f in flags):
            errors.append("never bypass hooks: a failing hook is a failed gate")
        if sub == "push":
            if flags & FORCE or any(a.startswith("+") or a.startswith("--force") for a in args):
                errors.append("never force-push: a rejected push stops the run")
            if "--delete" in flags or any(a.startswith(":") for a in args[1:]):
                errors.append("never delete a remote branch")
            if any(a in {default_branch, f"HEAD:{default_branch}", f"HEAD:refs/heads/{default_branch}"}
                   for a in args):
                errors.append("never push to the default branch")
        if sub == "merge":
            errors.append("never merge: a person merges")
        if sub == "branch" and flags & {"-D", "-d", "--delete"}:
            errors.append("never delete a branch")
        if sub == "reset" and "--hard" in flags:
            errors.append("never discard work with reset --hard")
    elif tool == "gh":
        words = [a for a in args if not a.startswith("-")]
        if words[:2] in (["pr", "merge"], ["pr", "close"]):
            errors.append("never merge or close a pull request: a person decides")
        if words[:2] == ["pr", "ready"]:
            errors.append("do not change the draft state of a pull request without authorization")
        if words[:2] == ["repo", "delete"] or words[:2] == ["release", "delete"]:
            errors.append("never delete a repository or a release")
        if words[:1] == ["api"] and any("resolveReviewThread" in a or "unresolveReviewThread" in a
                                        for a in args):
            errors.append("never resolve a review thread: the reviewer does")
    return errors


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


def _glob(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out)


def matches(patterns, branch):
    return any(_glob(p).fullmatch(branch) for p in patterns)


def triggers(text):
    """Read `on:` from a workflow: {event: {"branches": [...]|None, "ignore": [...]|None, "paths": bool}}."""
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").split("\n")
             if l.strip() and not l.lstrip().startswith("#")]
    start = next((i for i, l in enumerate(lines) if re.match(r"""^("on"|'on'|on):""", l)), None)
    if start is None:
        return {}
    head = re.sub(r"""^("on"|'on'|on):\s*""", "", lines[start])
    events = {}

    def blank():
        return {"branches": None, "ignore": None, "paths": False}
    if head:
        names = [x.strip(" '\"") for x in head.strip("[]").split(",")]
        return {n: blank() for n in names if n}
    block = []
    for line in lines[start + 1:]:
        if not line.startswith((" ", "\t")):
            break
        block.append(line)
    if not block:
        return {}
    base = len(block[0]) - len(block[0].lstrip())
    current = None
    key = None
    for line in block:
        indent = len(line) - len(line.lstrip())
        stripped = line.strip()
        if indent == base:
            name = stripped.split(":")[0].strip(" '\"")
            current, key = blank(), None
            events[name] = current
            continue
        if current is None:
            continue
        if stripped.startswith("- ") and key:
            current[key].append(stripped[2:].strip(" '\""))
            continue
        field, _, value = stripped.partition(":")
        key = {"branches": "branches", "branches-ignore": "ignore"}.get(field.strip())
        if field.strip() in {"paths", "paths-ignore"}:
            current["paths"] = True
        if key:
            current[key] = [x.strip(" '\"") for x in value.strip().strip("[]").split(",") if x.strip()] \
                if value.strip() else []
    return events


def ci_mode(workflows, branch, default_branch):
    """`push`, `pull-request` or `none` from workflow texts. Never a question for the user."""
    mode, may_skip = "none", False
    for text in workflows:
        found = triggers(text)
        push = found.get("push")
        if push is not None and (push["branches"] is None or matches(push["branches"], branch)) and not (
                push["ignore"] and matches(push["ignore"], branch)):
            mode, may_skip = "push", may_skip or push["paths"]
        pull = found.get("pull_request")
        if mode != "push" and pull is not None and (
                pull["branches"] is None or matches(pull["branches"], default_branch)):
            mode, may_skip = "pull-request", may_skip or pull["paths"]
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
        if MARKER in last["body"] and last["author"] != user:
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
    """The description records order, decisions, deviations, findings and CI, in this order."""
    positions = [text.find(s) for s in SECTIONS]
    errors = [f"missing section: {s}" for s, p in zip(SECTIONS, positions) if p < 0]
    if not errors and positions != sorted(positions):
        errors.append("sections are out of order")
    return errors


def tail_for_context(text, path_hint, *, limit=100):
    """Keep long output on disk. Return what the session may read now and what goes to a file."""
    lines = text.split("\n")
    if len(lines) <= limit:
        return {"show": text, "save_to": None, "omitted": 0}
    return {"show": "\n".join(lines[-limit:]), "save_to": path_hint, "omitted": len(lines) - limit,
            "full": text}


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
