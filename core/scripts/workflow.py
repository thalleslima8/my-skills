"""State and deterministic gates of the native workflows.

The harness runs the agents. This module records what happened, decides whether a
phase may end, and keeps counters across sessions. Facts come from Git, GitHub,
project commands and harness hook events, never from a model statement.
"""
from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager
import functools
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

import continuity
import decisions
import delivery
import flowpolicy
import review
import specs
import threading
import time

from runtime import (CORE, LOCK_SECONDS, _read_bytes, _try_lock, atomic_write, delivery_errors, locked,
                     migration_safe_path, schema_check, state_read, state_write)

LIMITS = {"mediation": 2, "review_fix": 2, "ci_fix": 2, "polish": 1, "ci_rerun": 1}
BLOCK = re.compile(r"```json\s*\n(.*?)\n```", re.S)
SEVERITIES = ("critical", "high", "medium", "low")
LEVELS = ("must", "should", "may", "advisory")
CLASSES = ("new", "A", "B", "C")
# Variables that commonly hold credentials are not given to project commands.
SECRET_NAME = re.compile(r"(?i)(token|secret|passw|credential|api_?key|private_?key|_key$|^aws_|^azure_|^gh_|^github_)")
COMMAND_SECONDS = 900


TRIAGE_SHAPE = ('{"fix_request": [{"id": "c1", "kind": "change|reply-only|contradicts-standard", '
                '"rule": "only for a contradiction", "level": "must|should"}]}')


class Refused(ValueError):
    """A gate refused the operation. The message says what is missing."""


def transaction(function):
    """One read, change and write of the run state at a time, across processes (REQ-010)."""
    @functools.wraps(function)
    def wrapper(root, *args, **kwargs):
        with locked(root):
            return function(root, *args, **kwargs)
    return wrapper


def definitions():
    return json.loads((CORE / "workflows" / "entries.json").read_text(encoding="utf-8"))["entries"]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def home():
    return Path(os.environ.get("AI_DEV_HOME") or Path.home() / ".ai-dev")


def project_config(root):
    path = migration_safe_path(root, ".ai-dev/config.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def limits(root):
    found = dict(LIMITS)
    config = project_config(root)
    found["review_fix"] = config.get("quality", {}).get("max_fix_rounds", found["review_fix"])
    found.update(config.get("limits", {}))
    return found


# Git facts -----------------------------------------------------------------

def git(root, *args, check=True):
    run = subprocess.run(["git", "-C", str(root), "-c", "core.fsmonitor=false", "-c", "core.quotepath=false",
                          *args], capture_output=True)
    if run.returncode:
        if check:
            raise Refused("git " + args[0] + " failed: " + run.stderr.decode("utf-8", "replace").strip())
        return None
    return run.stdout.decode("utf-8", "replace")


def head(root):
    value = git(root, "rev-parse", "HEAD", check=False)
    if value is None:
        raise Refused("a run needs a Git revision: commit the project first")
    return value.strip()


def current_branch(root):
    return (git(root, "branch", "--show-current", check=False) or "").strip()


def default_branch(root):
    name = (git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False) or "").strip()
    if name.startswith("origin/"):
        return name[len("origin/"):]
    # A clone made with `git remote add` has no origin/HEAD. The usual names stay protected.
    for candidate in ("main", "master"):
        for ref in ("refs/remotes/origin/", "refs/heads/"):
            if git(root, "rev-parse", "--verify", "--quiet", ref + candidate, check=False):
                return candidate
    return None


def file_digest(root, name):
    path = Path(root) / name
    if path.is_symlink():
        return "link:" + os.readlink(path)
    if not path.is_file():
        return "deleted"
    data = path.read_bytes()
    return sha(data if b"\0" in data else data.replace(b"\r\n", b"\n"))


def changed_files(root, base):
    """Digest of every path that differs from `base`, outside specs and run state."""
    listed = git(root, "diff", "--name-only", "--no-renames", "-z", base, "--") + \
        git(root, "ls-files", "--others", "--exclude-standard", "-z")
    return {name: file_digest(root, name) for name in sorted(set(listed.split("\0")) - {""})
            if not name.startswith(("specs/", ".ai-dev-state/"))}


def snapshot(root, state):
    """Changes that this run made: paths that differ from the state at its start."""
    start = state["start_files"]
    current = changed_files(root, state["base_revision"])
    result = {name: value for name, value in current.items() if start.get(name) != value}
    for name, value in start.items():
        if name not in current and file_digest(root, name) != value:
            result[name] = file_digest(root, name)  # a change that was present at the start is gone
    return result


def scope_match(patterns, name):
    for pattern in patterns:
        if pattern.endswith("/"):
            pattern += "**"
        regex = "".join(".*" if part == "**" else "[^/]*" if part == "*" else re.escape(part)
                        for part in re.split(r"(\*\*|\*)", pattern))
        if re.fullmatch(regex, name):
            return True
    return False


def out_of_scope(root, state):
    spec = load_spec(root, state)
    return sorted(n for n in snapshot(root, state) if not scope_match(spec["scope_paths"], n))


# State ---------------------------------------------------------------------

def load(root):
    state, digest = state_read(root, "session")
    return state, digest


def save(root, state, digest, *, rebaseline=False):
    """Write the checkpoint. With an owner file, the checkpoint on disk must be the one that this module wrote last."""
    folder = migration_safe_path(root, ".ai-dev-state")
    folder.mkdir(exist_ok=True)
    ignore = folder / ".gitignore"
    if not ignore.exists():
        atomic_write(ignore, b"*\n", mode=0o644)
    owner = read_owner(root, state["run_id"])
    if owner and not rebaseline and digest != owner["fingerprint"]["checkpoint"]:
        raise Refused("the checkpoint changed outside the framework. Check it, then type /v2-resume reconcile "
                      "in the owner session to accept it. The framework does not accept it by itself.")
    new = state_write(root, state, digest, "session")
    if owner:
        owner["fingerprint"]["checkpoint"] = new
        write_owner(root, owner)
    return new


# Execution context: owner, fingerprint and drift (spec 002) -------------------

OWNER_FILE = ".ai-dev-state/owner.json"
MAX_OWNER_BYTES = 1_000_000
# Hook and policy files. `.claude/settings.local.json` is left out: the harness rewrites it when the user grants a permission.
CONTROL_PATHS = (".claude/settings.json", ".claude/agents", ".claude/commands", ".claude/skills", ".mcp.json",
                 ".ai-dev", ".git/hooks")
CONTROL_FILE_LIMIT = 5000
DRIFT_HELP = ("Check the changes. To accept them, type /v2-resume reconcile in the owner session. "
              "The framework never accepts them by itself.")


def read_owner(root, run_id=None):
    """The owner record of a run, or None. A missing, unreadable, invalid or other-run file is no owner (unknown)."""
    try:
        path = migration_safe_path(root, OWNER_FILE)
        if not path.is_file() or path.stat().st_size > MAX_OWNER_BYTES:
            return None
        value = json.loads(_read_bytes(path))
        schema_check("owner", value)
    except (OSError, ValueError):
        return None
    return value if run_id is None or value["run_id"] == run_id else None


def write_owner(root, value):
    schema_check("owner", value)
    folder = migration_safe_path(root, ".ai-dev-state")
    folder.mkdir(exist_ok=True)
    atomic_write(migration_safe_path(root, OWNER_FILE), (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())


def context_of(root, state, event):
    """owner, foreign or unknown. Only the session identifier of the harness event counts."""
    owner = read_owner(root, state["run_id"])
    session = event.get("session_id")
    if not owner or not session or not isinstance(session, str):
        return "unknown"
    return "owner" if session == owner["owner"]["session_id"] else "foreign"


def _control_files(root):
    found = {}
    base = Path(root)
    for relative in CONTROL_PATHS:
        top = base / relative
        if top.is_file() and not top.is_symlink():
            found[relative] = file_digest(root, relative)
        elif top.is_dir() and not top.is_symlink():
            for folder, names, files in os.walk(top):
                names[:] = [n for n in names if not (Path(folder) / n).is_symlink()]
                for name in files:
                    relative_name = (Path(folder) / name).relative_to(base).as_posix()
                    found[relative_name] = file_digest(root, relative_name)
                    if len(found) > CONTROL_FILE_LIMIT:
                        raise Refused("the control set holds too many files to fingerprint")
    return found


def _approvals_digest(root):
    path = _approval_path(root)
    return sha(path.read_bytes()) if path.is_file() else "absent"


def _spec_baselines(root, state):
    """The approved baseline digest of the governing specification, once an approval exists."""
    spec_id = state.get("spec_id")
    if not spec_id or not is_approved(root, spec_id):
        return {}
    return {spec_id: specs.baseline_digest(specs.read_spec(root, spec_id))}


def _fingerprint(root, state, checkpoint):
    return {"checkpoint": checkpoint, "files": _control_files(root), "approvals": _approvals_digest(root),
            "spec": _spec_baselines(root, state), "branch": current_branch(root), "head": head(root),
            "allowed_commits": 0}


def drift_of(root, state, owner):
    """The parts of the control set that changed since the framework last wrote them."""
    fingerprint = owner["fingerprint"]
    changed = []
    path = migration_safe_path(root, ".ai-dev-state/session.json")
    if not path.is_file() or sha(_read_bytes(path)) != fingerprint["checkpoint"]:
        changed.append(".ai-dev-state/session.json")
    current = _control_files(root)
    for name in sorted(current.keys() | fingerprint["files"].keys()):
        if current.get(name) != fingerprint["files"].get(name):
            changed.append(name)
    if _approvals_digest(root) != fingerprint["approvals"]:
        changed.append("the approvals store")
    for spec_id, value in fingerprint.get("spec", {}).items():
        try:
            now_value = specs.baseline_digest(specs.read_spec(root, spec_id))
        except (OSError, ValueError, KeyError):
            now_value = None
        if now_value != value:
            changed.append(f"the approved sections of specs/{spec_id}/spec.md")
    if current_branch(root) != fingerprint["branch"]:
        changed.append("the current branch")
    moved = _head_moved(root, fingerprint)
    if moved:
        changed.append(moved)
    return changed


def _head_moved(root, fingerprint):
    """Empty when HEAD is the recorded one, or moved forward by no more commits than the owner ran."""
    now_head = head(root)
    if now_head == fingerprint["head"]:
        return ""
    allowed = fingerprint["allowed_commits"]
    if allowed and git(root, "merge-base", "--is-ancestor", fingerprint["head"], now_head, check=False) is not None:
        count = (git(root, "rev-list", "--count", f"{fingerprint['head']}..{now_head}", check=False) or "").strip()
        if count.isdigit() and 0 < int(count) <= allowed:
            return ""
    return "HEAD"


def _approval_id(root, spec_id):
    digest = specs.baseline_digest(specs.read_spec(root, spec_id))
    return next((a["id"] for a in reversed(approvals(root))
                 if a["type"] == "spec" and a["spec_id"] == spec_id and a["digest"] == digest), "")


def _pinned(root, state):
    """The governing baseline of an approved specification is pinned apart from the owner file (REQ-008)."""
    if not state.get("spec_id") or state["entry"] == "spec":
        return
    try:
        text = specs.read_spec(root, state["spec_id"])
        pin = continuity.read_pin(root, state)
    except (OSError, ValueError) as error:
        raise Refused(f"the pinned baseline cannot be read: {error}") from None
    if pin is None:
        if is_approved(root, state["spec_id"]):
            continuity.write_pin(root, state, text, _approval_id(root, state["spec_id"]), late=True)
        return
    moved = continuity.pin_drift(root, state, text)
    if moved:
        raise Refused(f"the governing specification changed: pinned {moved[0][:12]}, now {moved[1][:12]}, "
                      "also if the new content was approved. " + DRIFT_HELP)
    continuity.refresh_evidence(root, state, text, snapshot(root, state))


def require_clean(root, state):
    """Refuse a gate while the control set differs from what the framework last wrote."""
    _pinned(root, state)
    owner = read_owner(root, state["run_id"])
    if not owner:
        return
    changed = drift_of(root, state, owner)
    if changed:
        raise Refused("the control set changed outside the framework: " + ", ".join(changed[:12])
                      + (" and more" if len(changed) > 12 else "") + ". " + DRIFT_HELP)
    if owner["fingerprint"]["allowed_commits"]:
        # The only writer of `head`: the commits that the owner ran. A commit that failed leaves no allowance.
        owner["fingerprint"]["head"], owner["fingerprint"]["allowed_commits"] = head(root), 0
        write_owner(root, owner)


@transaction
def expect_commit(root):
    """The guard let the owner run `git commit`. HEAD may move forward by that many commits."""
    state, _ = _active(root)
    owner = read_owner(root, state["run_id"]) if state else None
    if owner:
        owner["fingerprint"]["allowed_commits"] += 1
        write_owner(root, owner)


def _note_components(root, state, **parts):
    """The writer of a component records it after it checked the control set. Other components stay as they were."""
    owner = read_owner(root, state["run_id"]) if state else None
    if owner:
        owner["fingerprint"].update(parts)
        write_owner(root, owner)


def _bind(root, state, checkpoint, session_id, how):
    """Bind or change the owner. A full fingerprint is taken only here and at reconciliation."""
    owner = read_owner(root, state["run_id"])
    stamp = now()
    if owner and owner["owner"]["session_id"] == session_id:
        return owner
    record = {"session_id": session_id, "bound_by": how, "bound_at": stamp}
    if owner:
        tickets = [t["call"] for t in delivery.tickets(state) if t.get("session") == owner["owner"]["session_id"]
                   and t.get("status") == "open"]
        ended = {**owner["owner"], "ended_at": stamp, "ended_by": session_id}
        if tickets:
            ended["open_tickets"] = tickets[-20:]
        value = {**owner, "revision": owner["revision"] + 1, "owner": record, "owners": owner["owners"] + [ended]}
    else:
        value = {"version": 1, "run_id": state["run_id"], "revision": 1, "owner": record, "owners": []}
    value["fingerprint"] = _fingerprint(root, state, checkpoint)
    write_owner(root, value)
    return value


def require(root):
    state, digest = load(root)
    if not state or state["status"] != "active":
        raise Refused("there is no active run; the user starts one with a /v2-* command")
    return state, digest


def phase_of(state):
    for row in definitions()[state["entry"]]["phases"]:
        if row["id"] == state["phase"]:
            return row
    raise Refused("unknown phase in the checkpoint: " + state["phase"])


NO_SPEC = ("create the specification folder with `ai-dev spec new <name>`, or attach an existing draft with "
           "`ai-dev flow attach <id>`")


def load_spec(root, state):
    if not state.get("spec_id"):
        raise Refused("the run has no specification; " + NO_SPEC)
    return specs.parse(specs.read_spec(root, state["spec_id"]))


# Approvals: written only from a command that the user typed -----------------

def _approval_path(root):
    return home() / "approvals" / (sha(str(Path(root).resolve()).encode())[:24] + ".json")


def approvals(root):
    path = _approval_path(root)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


_APPROVAL_HELD = set()


@contextmanager
def _approvals_locked(root):
    """One read, change and write of the approvals file at a time, across processes.

    The lock file lives next to the approvals, outside the project. The order is always the run lock first
    (when a caller holds it), then this lock, and nothing is taken while this lock is held. So no cycle exists.
    """
    path = _approval_path(root).with_suffix(".flock")
    key = (str(path), threading.get_ident())
    if key in _APPROVAL_HELD:
        yield
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        deadline = time.monotonic() + LOCK_SECONDS
        while not _try_lock(fd):
            if time.monotonic() > deadline:
                raise Refused("the approvals are busy; the approval was not recorded")
            time.sleep(0.02)
        _APPROVAL_HELD.add(key)
        try:
            yield
        finally:
            _APPROVAL_HELD.discard(key)
    finally:
        os.close(fd)


def _store_approval(root, record):
    path = _approval_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {**record, "at": now()}
    record["id"] = sha(json.dumps(record, sort_keys=True).encode())
    with _approvals_locked(root):
        atomic_write(path, (json.dumps(approvals(root) + [record], indent=2, sort_keys=True) + "\n").encode())
    return record


def _review_path(root):
    return _approval_path(root).with_suffix(".reviews.json")


def reviews(root):
    path = _review_path(root)
    try:
        rows = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    except (OSError, ValueError):
        raise Refused("the review ledger cannot be read; restore it or review the candidate again") from None
    if not isinstance(rows, list):
        raise Refused("the review ledger is not a list; restore it or review the candidate again")
    return rows


def _store_review(root, record):
    """Append one review record. Only the engine calls this, under the run lock and then the approvals lock."""
    record = {**record, "at": now()}
    record["id"] = review.record_id(record)
    schema_check("review", record)
    path = _review_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _approvals_locked(root):
        atomic_write(path, (json.dumps(reviews(root) + [record], indent=2, sort_keys=True) + "\n").encode())
    return record


def review_gap(root, spec_id, digest):
    """Why the candidate has no review of both roles, or None (REQ-001). Only a full specification needs one."""
    need = review.coverage(reviews(root), spec_id, digest)
    return ("the final candidate was not reviewed: " + "; ".join(need)
            + ". Launch v2-analyst and v2-architect for this digest in the spec-review phase of a /v2-spec run") if need else None


def _fixed_basis(state):
    """The brief and policy digests that the first specialist launch of the run fixed, or None."""
    rows = [state.get("comparison") or {}] + [t["inputs"] for t in state.get("tickets", [])
                                               if t["role"] in review.ROLES]
    return next(({"brief": r["brief"], "policy": r["policy"]} for r in rows if r.get("brief") and r.get("policy")),
                None)


def _basis(root, state):
    """The brief and policy digests of a new run: the request, the rules, the questions and the policy files."""
    rules = []
    for pattern in ("AGENTS.md", "CLAUDE.md", ".claude/rules/**/*.md", "docs/standards/**/*.md"):
        for path in sorted(Path(root).glob(pattern)):
            if path.is_file() and not path.is_symlink():
                rules.append([path.relative_to(root).as_posix(), sha(_read_bytes(path))])
    questions = specs.parse(specs.read_spec(root, state["spec_id"]))["open_questions"] if state.get("spec_id") else []
    policy = [[p.relative_to(CORE).as_posix(), sha(p.read_bytes())]
              for p in sorted([*(CORE / "policies").glob("*.json"), *(CORE / "skills" / "mediate-decisions").rglob("*")])
              if p.is_file()]
    version = json.loads((CORE / "manifest.json").read_text(encoding="utf-8"))["version"]
    return {"brief": sha(json.dumps({"request": sha(state["request"].encode()), "rules": rules,
                                     "questions": sorted(questions)}, sort_keys=True).encode()),
            "policy": sha(json.dumps({"files": policy, "version": version}, sort_keys=True).encode())}


def approve_spec(root, spec_id, digest_prefix, *, session_id, basis="command"):
    with _run_locked(root):
        return _approve_spec(root, spec_id, digest_prefix, session_id=session_id, basis=basis)


@contextmanager
def _run_locked(root):
    """The run lock when a run exists, so the order is always the run lock first, then the approvals lock."""
    if migration_safe_path(root, ".ai-dev-state/session.json").exists():
        with locked(root):
            yield
    else:
        yield


def _note_approval(root, spec_id=None):
    state, _ = load(root)
    if not state or state["status"] not in {"active", "suspended"}:
        return
    parts = {"approvals": _approvals_digest(root)}
    if spec_id and spec_id == state.get("spec_id") and state["entry"] != "spec" and not continuity.read_pin(root, state):
        continuity.write_pin(root, state, specs.read_spec(root, spec_id), _approval_id(root, spec_id))
    if spec_id and spec_id == state.get("spec_id"):
        parts["spec"] = {**(read_owner(root, state["run_id"]) or {"fingerprint": {}})["fingerprint"].get("spec", {}),
                         **_spec_baselines(root, state)}
    _note_components(root, state, **parts)


def _checked_run(root):
    state, _ = load(root)
    if state and state["status"] in {"active", "suspended"}:
        require_clean(root, state)


def _approve_spec(root, spec_id, digest_prefix, *, session_id, basis="command"):
    _checked_run(root)
    result = specs.check(root, spec_id)
    if result["errors"]:
        raise Refused("the specification has errors: " + "; ".join(result["errors"]))
    if result["open_questions"]:
        raise Refused("the specification has open questions; resolve them before approval")
    digest = specs.baseline_digest(specs.read_spec(root, spec_id))
    if len(digest_prefix) < 12 or not digest.startswith(digest_prefix):
        raise Refused(f"the digest does not match the current specification; it is {digest[:12]}")
    if result["kind"] == "full" and (gap := review_gap(root, spec_id, digest)):
        raise Refused(gap)
    record = _store_approval(root, {"type": "spec", "spec_id": spec_id, "digest": digest, "basis": basis,
                                    "session_id": session_id})
    if result["status"] == "Draft":
        specs.set_status(root, spec_id, "Refining")
    if specs.field(specs.read_spec(root, spec_id), "Status") == "Refining":
        specs.set_status(root, spec_id, "Approved")
    _note_approval(root, spec_id)
    return record


RULE_TOKEN = re.compile(r"[A-Za-z0-9._-]{1,64}")
TARGET_TYPES = ("must-finding", "test-b", "triage-must")


def _content_digest(root, state):
    return sha(json.dumps(snapshot(root, state), sort_keys=True).encode())


def _triage_items(state, *, ruled=True):
    """The confirmed MUST contradictions. An item without a rule blocks, and no record can cover it."""
    return [i for i in state.get("triage") or []
            if i.get("kind") == "contradicts-standard" and i.get("level") == "must" and (i.get("rule") or not ruled)]


def _eligible_rules(state):
    """The rule IDs that an exception can take effect for now, by target type."""
    findings = open_findings(state, blocking_only=False)
    well_formed = lambda rule: bool(rule) and RULE_TOKEN.fullmatch(rule) is not None  # noqa: E731
    return {"must-finding": sorted({f["rule"] for f in findings if f["level"] == "must"
                                    and f["severity"] != "critical" and well_formed(f.get("rule"))}),
            "test-b": ["TEST-B"] if state.get("failure", {}).get("unclassified") else [],
            "triage-must": sorted({i["rule"] for i in _triage_items(state) if well_formed(i["rule"])})}


GATES = {"classification": "the classification of the failed test run", "triage": "the comment triage",
         "delivery": "the delivery gate"}


def _blocked_gates(root, state):
    """The gates that block the run now. It does not depend on which exception targets are eligible."""
    found = []
    if state.get("failure", {}).get("unclassified"):
        found.append(GATES["classification"])
    if state["phase"] == "triage":
        found.append(GATES["triage"])
    if state["phase"] in {"review", "deliver"} and state.get("spec_id") and state["entry"] != "review" and (
            open_findings(state) or _criterion_lines(root, state)):
        found.append(GATES["delivery"])
    return " and ".join(found) or "none: no gate waits on an exception now"


def resolve_exception_target(root, state, rule):
    """Resolve what an exception can take effect for. Return {type: context}, or raise Refused (REQ-025)."""
    eligible = _eligible_rules(state)
    listing = "; ".join(f"{kind}: {', '.join(rules)}" for kind, rules in eligible.items() if rules) or "no eligible rule"
    gate = _blocked_gates(root, state)

    def refuse(reason):
        return Refused(f"the exception is refused: {reason}. Blocked gate: {gate}. Eligible rules: {listing}")

    if not RULE_TOKEN.fullmatch(rule):
        raise refuse("the rule is malformed (use 1 to 64 characters of A-Z a-z 0-9 . _ -)")
    found = {}
    if rule in eligible["must-finding"]:
        found["must-finding"] = _content_digest(root, state)
    if rule in eligible["test-b"]:
        found["test-b"] = state["failure"].get("instance")
    if rule in eligible["triage-must"]:
        found["triage-must"] = sorted(i["id"] for i in _triage_items(state) if i["rule"] == rule)
    if found:
        return found
    if any(f["rule"] == rule for f in open_findings(state, blocking_only=False) if f["severity"] == "critical"):
        raise refuse(f"rule {rule} is prohibited: it names only an open critical finding, which no exception releases. "
                     "Correct it with `ai-dev flow fix review`")
    if state.get("spec_id") and rule in load_spec(root, state)["acceptance"]:
        raise refuse(f"{rule} is an acceptance criterion, not a rule: an exception does not waive a criterion. "
                     "Give the evidence, or amend the specification (new approval and new review)")
    raise refuse(f"rule {rule} is nonexistent: no open finding, test failure or comment uses it")


@transaction
def approve_exception(root, rule, reason, *, session_id):
    """G2: the user accepts one MUST rule violation for the current content of the run."""
    state, _ = require(root)
    require_clean(root, state)
    if not reason.strip():
        raise Refused("give the reason of the exception")
    targets = resolve_exception_target(root, state, rule)
    record = _store_approval(root, {
        "type": "exception", "rule": rule, "reason": reason.strip(), "run_id": state["run_id"],
        "content": _content_digest(root, state), "session_id": session_id, "targets": targets})
    _note_approval(root)
    return record


def _exceptions_of(root, state):
    return [a for a in approvals(root) if a["type"] == "exception" and a["run_id"] == state["run_id"]]


def is_approved(root, spec_id):
    digest = specs.baseline_digest(specs.read_spec(root, spec_id))
    return any(a["type"] == "spec" and a["spec_id"] == spec_id and a["digest"] == digest
               for a in approvals(root))


def initial_request_covers(request, result):
    """PD-007: the request is the approval only if it states the scope paths, requirements and criteria."""
    if result["kind"] != "reduced" or result["errors"] or result["open_questions"]:
        return False
    flat = " ".join(request.split()).lower()
    if "acceptance:" not in flat:
        return False
    wanted = flat.split("acceptance:", 1)[1]
    rows = [*result["requirements"].values(), *result["acceptance"].values()]
    return (all(" ".join(row["text"].split()).lower() in flat for row in rows)
            and all(" ".join(row["text"].split()).lower() in wanted for row in result["acceptance"].values())
            and all(_states_file(flat, path.lower()) for path in result["scope_paths"]))


def _states_file(request, path):
    """A literal file, written as a whole word. A folder or a pattern needs the typed approval."""
    if "*" in path or "." not in path.rsplit("/", 1)[-1]:
        return False
    return bool(re.search(r"(?<![\w./-])" + re.escape(path) + r"(?![\w/-]|\.\w)", request))


# Start, stop and resume: called from the hook of a typed command ------------

@transaction
def start(root, entry, argument, *, session_id, typed=False):
    """`typed` is true only when the harness attested a slash command. Only then does the run get an owner."""
    if entry not in definitions() or entry == "resume":
        raise Refused("unknown workflow")
    existing, digest = load(root)
    if existing and existing["status"] in {"active", "suspended"}:
        raise Refused(f"run {existing['run_id']} ({existing['entry']}) is {existing['status']}; "
                      "continue it with /v2-resume or end it with /v2-stop abort")
    argument = (argument or "").strip()
    base = head(root)
    if entry == "review" and argument:
        word = argument.split()[0]
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._/~^-]*", word):
            raise Refused("the review base is one commit or branch name")
        base = git(root, "merge-base", word, "HEAD").strip()
    elif not argument and entry != "review":
        raise Refused(f"/v2-{entry} needs {definitions()[entry]['argument']}")
    state = {"version": 1, "run_id": entry + "-" + sha(f"{now()} {session_id} {argument} {secrets.token_hex(4)}".encode())[:10],
             "entry": entry, "status": "active", "phase": definitions()[entry]["phases"][0]["id"],
             "request": argument, "branch": current_branch(root), "base_revision": base,
             "start_files": {} if entry == "review" else changed_files(root, base),
             "counters": {"mediation": 0, "review_fix": 0, "ci_fix": 0, "polish": 0, "ci_reruns": {}},
             "roles": [], "selected": {}}
    if entry in {"feature", "pr-feedback"}:
        spec_id = argument.split()[0]
        result = specs.check(root, spec_id)
        if result["errors"] or result["open_questions"] or not is_approved(root, spec_id):
            raise Refused(f"G1: specs/{spec_id} has no approval for its current content; run "
                          "/v2-spec, then type /v2-approve " + spec_id + " "
                          + specs.baseline_digest(specs.read_spec(root, spec_id))[:12])
        state["spec_id"] = spec_id
        _settle(root, spec_id)
    try:
        continuity.archive(root)  # the predecessor and its lineage exist before the successor is written
    except continuity.Gap as error:
        raise Refused(str(error)) from None
    new = save(root, state, digest)
    if typed and session_id:
        _bind(root, state, new, session_id, "start")
    if state.get("spec_id") and entry != "spec" and is_approved(root, state["spec_id"]):
        continuity.write_pin(root, state, specs.read_spec(root, state["spec_id"]), _approval_id(root, state["spec_id"]))
    return state


def _settle(root, spec_id):
    """An approval that still matches ends a revision that changed no approved section."""
    if specs.field(specs.read_spec(root, spec_id), "Status") == "Refining" and is_approved(root, spec_id):
        specs.set_status(root, spec_id, "Approved")


@transaction
def suspend(root, *, abort=False):
    state, digest = load(root)
    if not state or state["status"] not in {"active", "suspended"}:
        raise Refused("there is no run to stop")
    save(root, {**state, "status": "aborted" if abort else "suspended"}, digest)
    return state


@transaction
def resume(root, *, session_id="", typed=False, observed_revision=None, reconcile=False):
    """Restore the original workflow from the checkpoint. No chat history is needed.

    A typed command in a session binds that session as owner, or takes the run over from the previous owner.
    `observed_revision` is the ownership revision that the caller read before it took the lock.
    """
    state, digest = load(root)
    if not state or state["status"] not in {"active", "suspended"}:
        raise Refused("there is no run to resume")
    if current_branch(root) != state["branch"]:
        raise Refused(f"the run belongs to branch {state['branch']}; switch to it first")
    if git(root, "merge-base", "--is-ancestor", state["base_revision"], "HEAD", check=False) is None:
        raise Refused("the base revision of the run is not in the current history")
    binding = bool(typed and session_id)
    owner = read_owner(root, state["run_id"])
    if reconcile and not binding:
        raise Refused("only a typed /v2-resume reconcile accepts a change of the control set")
    if owner and binding and observed_revision is not None and observed_revision != owner["revision"]:
        raise Refused("the ownership changed while this command ran; type /v2-resume again if you still want it")
    changed = drift_of(root, state, owner) if owner else []
    moved = None
    if state.get("spec_id") and state["entry"] != "spec":
        moved = continuity.pin_drift(root, state, specs.read_spec(root, state["spec_id"]))
        if moved and not reconcile:
            raise Refused(f"the governing specification changed: pinned {moved[0][:12]}, now {moved[1][:12]}. "
                          + DRIFT_HELP)
    if changed and not reconcile:
        raise Refused("the control set changed outside the framework: " + ", ".join(changed[:12])
                      + (" and more" if len(changed) > 12 else "") + ". " + DRIFT_HELP)
    state = {**state, "status": "active"}
    if moved and reconcile:
        continuity.reconcile_pin(root, state, specs.read_spec(root, state["spec_id"]),
                                 _approval_id(root, state["spec_id"]), by=session_id, at=now())
    if changed or (reconcile and not owner):
        new = save(root, state, digest, rebaseline=True)
        if owner:
            owner["reconciled"] = owner.get("reconciled", []) + [{"at": now(), "by": session_id, "paths": changed[:50]}]
            owner["fingerprint"] = _fingerprint(root, state, new)
            write_owner(root, owner)
    else:
        new = save(root, state, digest)
    if binding:
        _bind(root, state, new, session_id, "takeover" if owner else "resume")
    return state


@transaction
def attach(root, spec_id):
    state, digest = require(root)
    if state.get("spec_id"):
        raise Refused("the run already has a specification: " + state["spec_id"])
    status = specs.field(specs.read_spec(root, spec_id), "Status")
    if state["entry"] != "spec" and (status not in {"Draft", "Refining"} or is_approved(root, spec_id)):
        raise Refused("only a new draft is attached to a run; an approved specification starts with "
                      "/v2-feature, and a change needs a new specification")
    if status in {"Approved", "Completed"}:
        specs.set_status(root, spec_id, "Refining")
    save(root, {**state, "spec_id": spec_id}, digest)


@transaction
def branch(root):
    """Move the run to its own flow/<date> branch when it sits on the default branch."""
    state, digest = require(root)
    require_clean(root, state)
    default = default_branch(root)
    if state["branch"] and state["branch"] != default:
        return state["branch"]
    base = flowpolicy.run_branch(datetime.now().date().isoformat(), default)
    name = base
    for number in range(2, 100):
        if git(root, "rev-parse", "--verify", "--quiet", "refs/heads/" + name, check=False) is None:
            break
        name = f"{base}-{number}"
    git(root, "switch", "-c", name)
    save(root, {**state, "branch": name}, digest)
    _note_components(root, state, branch=name, head=head(root))
    return name


# Adoption of prior work and human decisions (spec 005) ----------------------------

def _governing_digest(root, state):
    return specs.baseline_digest(specs.read_spec(root, state["spec_id"])) if state.get("spec_id") else ""


@transaction
def adopt(root, prefix, *, session_id, typed):
    """Classify the work of an archived run and set its original base. Writes no product file and promotes no evidence."""
    state, digest = require(root)
    if not (typed and session_id):
        raise Refused("adoption is a typed command of the owner session: /v2-resume adopt <archive>")
    owner = read_owner(root, state["run_id"])
    if owner and owner["owner"]["session_id"] != session_id:
        raise Refused("adoption belongs to the owner session of the run")
    if not state.get("spec_id"):
        raise Refused("adoption needs the specification of the new run: attach it first")
    require_clean(root, state)
    keys = [e["key"] for e in continuity.read_lineage(root)["entries"] if len(prefix) >= 8 and e["key"].startswith(prefix)]
    if len(keys) != 1:
        raise Refused("name one archived run by at least 8 characters of its key (see lineage.json)")
    try:
        old = continuity.read_archived(root, keys[0], "session.json")
        evidence = continuity.read_archived(root, keys[0], "evidence.json") or {"records": []}
    except continuity.Gap as error:
        raise Refused(str(error)) from None
    base = old["base_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(base)):
        raise Refused("the archived base revision is not an object id")
    if git(root, "merge-base", "--is-ancestor", base, "HEAD", check=False) is None:
        raise Refused("the original base revision is not in the current history")
    text = specs.read_spec(root, state["spec_id"])
    now_files = changed_files(root, base)
    current = continuity.criteria(text)
    known = {}
    for record in evidence["records"]:
        changed = current.get(record["criterion"]) != record["criterion_digest"]
        for path, value in record["paths"].items():
            row = known.setdefault(path, {"digest": value, "changed_criteria": []})
            if changed:
                row["changed_criteria"].append(record["criterion"])
    rows = continuity.classify(now_files, load_spec(root, state)["scope_paths"], known, now_files, scope_match)
    status = {r["id"]: continuity.carry(r, text, now_files, verified=True) for r in evidence["records"]}
    lineage = continuity.read_lineage(root)
    for entry in lineage["entries"]:
        if entry["key"] == keys[0]:
            entry["adopted"] = sorted(set(entry.get("adopted", [])) | {state["run_id"]})
    continuity.write(root, "lineage.json", "lineage", lineage)
    save(root, {**state, "base_revision": base}, digest)
    return {"archive": keys[0], "base_revision": base, "paths": rows, "evidence": status}


def _targets(state):
    return sorted({t["role"] for t in delivery.tickets(state) if t["status"] == "open"})


@transaction
def capture_prompt(root, *, session_id, prompt_id, text):
    """UserPromptSubmit of the main session while a specialist runs: record the answer once (AC-019)."""
    state, _ = load(root)
    if not state or not (text or "").strip() or text.lstrip().startswith("/v2-"):
        return None
    if context_of(root, state, {"session_id": session_id}) == "foreign":
        return None
    closed = state["status"] in {"completed", "aborted"}
    if state["status"] != "active" and not closed:
        return None
    roles = [] if closed else _targets(state)
    if not roles and not closed:
        return None
    try:  # an answer after the closure is `late` and changes no closed run (AC-020)
        did, new = decisions.capture(root, state["run_id"], session_id=session_id, prompt_id=prompt_id or "",
                                     text=text, source="prompt", baseline=_governing_digest(root, state),
                                     targets=roles, closed=closed)
    except continuity.Gap as error:
        raise Refused(str(error)) from None
    return did if new else None


@transaction
def decide(root, prefix, disposition, *, session_id, typed):
    """`/v2-approve decision <id> <urgent|deferrable|irrelevant|waived|applied>`."""
    state, _ = load(root)
    if not state:
        raise Refused("there is no run")
    register = decisions.load(root, state["run_id"])
    did = decisions.find(register, prefix)
    if not did:
        raise Refused("name one decision by at least 8 characters of its id (`ai-dev flow status` lists them)")
    source = "typed" if typed and session_id else "prompt"
    try:
        if state["status"] in {"completed", "aborted"}:
            decisions.refuse(root, state["run_id"], did, disposition,
                             "the run is closed: the decision is late and changes nothing; reopen the work first")
        elif disposition in decisions.CLASSES:
            decisions.classify(root, state["run_id"], did, disposition, source=source)
        elif disposition in {"waived", "applied"}:
            decisions.transition(root, state["run_id"], did, disposition, source=source, reason="typed disposition")
        else:
            raise Refused("the disposition is urgent, deferrable, irrelevant, waived or applied")
    except continuity.Gap as error:
        raise Refused(str(error)) from None
    return decisions.state_of(decisions.load(root, state["run_id"]), did)


def frozen(root, state, role):
    """The urgent decisions that freeze a role until it acknowledges them (REQ-021)."""
    try:
        return decisions.urgent(decisions.load(root, state["run_id"]), role)
    except continuity.Gap:
        return ["register"]  # an unreadable register fails closed for the affected role


def brief_decisions(root, state, role, prompt):
    """What a launch brief of `role` shall carry. Return (missing text or None, ids to mark delivered)."""
    try:
        register = decisions.load(root, state["run_id"])
    except continuity.Gap as error:
        return str(error), []
    rows = decisions.deliverable(register, role) + [
        (d, decisions.info_of(register, d)) for d in decisions.urgent(register, role)
        if decisions.state_of(register, d) in {"bound", "undeliverable", "delivered"}]
    missing_rows = [(d, i) for d, i in dict(rows).items() if d[:12] not in prompt]
    if missing_rows:
        return ("a human decision applies to this role. Put it in the brief with its id, then launch again: "
                + "; ".join(f"{d[:12]} (digest {i['digest'][:12]}): {i['excerpt'][:300]}" for d, i in missing_rows),
                [])
    return None, [d for d, _ in dict(rows).items() if decisions.state_of(register, d) != "delivered"]


@transaction
def decisions_delivered(root, ids, call_id):
    state, _ = _active(root)
    if not state:
        return
    for did in ids:
        decisions.transition(root, state["run_id"], did, "delivered", ticket=call_id or "")


def _decision_gate(root, state, ticket, role, message):
    """Acknowledge decisions that the report names, then refuse a report while one still waits (REQ-020)."""
    try:
        register = decisions.load(root, state["run_id"])
        for value in _blocks(message):
            ack = value.get("decision_ack")
            if not isinstance(ack, dict):
                continue
            did = decisions.find(register, str(ack.get("id") or ""))
            info = decisions.info_of(register, did) if did else None
            given = str(ack.get("digest") or "!")
            sent = [e for e in decisions.events_of(register, did) if e["event"] == "delivered"]
            if not did or role not in info["targets"] or len(given) < 12 or not info["digest"].startswith(given) \
                    or decisions.state_of(register, did) != "delivered" \
                    or (sent and sent[-1].get("ticket") and sent[-1]["ticket"] != ticket["call"]):
                continue
            decisions.transition(root, state["run_id"], did, "acknowledged", ticket=ticket["call"])
            register = decisions.load(root, state["run_id"])
        waiting = [d for d, _ in decisions.pending(register, role) if decisions.state_of(register, d) != "acknowledged"]
    except continuity.Gap as error:
        return str(error)
    if waiting:
        return ("a mandatory decision applies to this role and is not acknowledged: "
                + ", ".join(d[:12] for d in waiting) + ". Launch the role again with the decision in the brief")
    return None


def _decisions_applied(root, state, ticket):
    register = decisions.load(root, state["run_id"])
    for did in dict.fromkeys(e["decision"] for e in register["events"]):
        events = decisions.events_of(register, did)
        acked = [e for e in events if e["event"] == "acknowledged"]
        # applied needs a later accepted record of a targeted role, never the report that acknowledged (AC-019)
        if decisions.state_of(register, did) == "acknowledged" and acked and acked[-1].get("ticket") != ticket["call"] \
                and ticket["role"] in decisions.info_of(register, did)["targets"]:
            decisions.transition(root, state["run_id"], did, "applied", source="engine")


# Role records from harness events ------------------------------------------

def participants(state):
    entry = definitions()[state["entry"]]
    return set(entry["mandatory"]) | set(entry["conditional"])


@transaction
def select(root, role, reason):
    state, digest = require(root)
    if role not in definitions()[state["entry"]]["conditional"]:
        raise Refused(f"{role} is not a conditional role of this workflow")
    if not reason.strip():
        raise Refused("give the need or risk that selects this role")
    save(root, {**state, "selected": {**state["selected"], role: reason.strip()}}, digest)


def _lines(text):
    return {" ".join(line.split()) for line in text.split("\n") if len(line.strip()) >= 60}


def leaks_assessment(state, role, prompt):
    """True when a brief for one first assessor carries text of the other one."""
    other = {"analyst": "architect", "architect": "analyst"}.get(role)
    if not other or state["entry"] != "spec" or state["phase"] != "assess":
        return False
    seen = set(state.get("assessments", {}).get(other, {}).get("lines", []))
    for ticket in state.get("tickets", []):  # a report that is not settled yet also counts
        if ticket["role"] == other and ticket["report"]:
            seen |= _lines(ticket["report"]["text"])
    return bool(_lines(prompt) & seen)


def _blocks(message):
    for body in BLOCK.findall(message or ""):
        try:
            value = json.loads(body)
        except ValueError:
            continue
        if isinstance(value, dict):
            yield value


# Delivery events. The harness adapter gives the identifiers; delivery.py decides what counts.

def launch_inputs(root, state, role):
    """What the role is asked to judge, taken when it is launched."""
    inputs = reviewed_inputs(root, state)
    if role in {"reviewer", "security"}:
        inputs["content"] = snapshot(root, state)
        # What the role had seen: parallel launches measure a late finding from the same point.
        inputs["base"] = state.get("review", {}).get("seen", {}).get(role)
    return inputs


def reviewed_inputs(root, state):
    """Lifecycle status and other metadata are outside the baseline digest."""
    return {"run": state["run_id"], "request": sha(state["request"].encode()), "spec": state.get("spec_id"),
            "baseline": specs.baseline_digest(specs.read_spec(root, state["spec_id"]))
            if state.get("spec_id") else None}


def note(state, event, role, ticket, reason="", value=None):
    """Auditable history: identifiers, digests and reasons. Never report text."""
    row = {"at": now(), "event": event, "role": role, "phase": state["phase"], "ticket": ticket, "reason": reason}
    if value:
        row["digest"] = value
    state.setdefault("history", []).append(row)


def _active(root):
    state, digest = load(root)
    return (state, digest) if state and state["status"] == "active" else (None, None)


def _of_current_owner(root, state, ticket):
    """A report of a role that a previous owner launched is not applied by the new owner (spec 002)."""
    owner = read_owner(root, state["run_id"])
    return not owner or ticket.get("session") == owner["owner"]["session_id"]


def _commit(root, state, digest):
    """Apply every report that is complete now, then save once."""
    problems = [_apply(root, state, t) for t in delivery.tickets(state)
                if delivery.ready(t) and _of_current_owner(root, state, t)]
    for ticket in delivery.tickets(state):
        key = [ticket["reason"], (ticket["report"] or {}).get("digest")]
        if ticket["reason"] and ticket.get("noted") != key:
            ticket["noted"] = key
            note(state, "rejected", ticket["role"], ticket["call"], ticket["reason"], key[1])
    save(root, state, digest)
    return "; ".join(p for p in problems if p) or None


@transaction
def open_launch(root, *, call_id, role, session_id, turn_id, transcript):
    state, digest = _active(root)
    if state:
        inputs = launch_inputs(root, state, role)
        if state["entry"] == "spec" and state.get("spec_id") and role in review.ROLES:
            inputs = {**inputs, **(_fixed_basis(state) or _basis(root, state))}  # fixed at the first launch
        delivery.open_ticket(state, call_id=call_id, role=role, session_id=session_id, turn_id=turn_id,
                             transcript=transcript, inputs=inputs)
        save(root, state, digest)


@transaction
def agent_started(root, *, agent_id, role, session_id, turn_id):
    state, digest = _active(root)
    if state:
        delivery.bind(state, agent_id=agent_id, role=role, session_id=session_id, turn_id=turn_id)
        save(root, state, digest)


@transaction
def agent_launched(root, *, call_id, agent_id, rejected, receipt, final=None):
    """The result of the launch tool: the authoritative link between the call and the agent."""
    state, digest = _active(root)
    if not state:
        return None
    ticket = delivery.launched(state, call_id, agent_id)
    if ticket and rejected:
        delivery.reject_delivery(state, ticket, rejected)
    elif ticket and receipt:
        delivery.confirm(state, **receipt)
    elif ticket and final:
        delivery.check_final(state, ticket, final)
    return _commit(root, state, digest)


@transaction
def handback(root, *, agent_id, role, session_id, call_id, text):
    """PreToolUse of the handback: permit it only for the launch it belongs to, and keep the report."""
    state, digest = _active(root)
    if not state:
        return None
    reason = delivery.handback_refusal(state, agent_id=agent_id, role=role.removeprefix("v2-"),
                                       session_id=session_id)
    if reason is None:
        delivery.attempted(state, agent_id, call_id, text)
        save(root, state, digest)
    return reason


@transaction
def handback_delivered(root, *, agent_id, call_id):
    state, digest = _active(root)
    if not state:
        return None
    delivery.sent(state, agent_id, call_id)
    return _commit(root, state, digest)


@transaction
def record_role(root, role, message, *, agent_id, stop_is_report, transcript=None, main_transcript=None):
    """SubagentStop. The message is a report only in a permission mode without handback."""
    state, digest = _active(root)
    if not state:
        return None
    for name, phase, path in ((role, state["phase"], transcript), ("orchestrator", "run", main_transcript)):
        entry = f"{name}|{phase}|{path}"
        if path and not any(t.endswith("|" + path) for t in state.get("transcripts", [])):
            state["transcripts"] = state.get("transcripts", []) + [entry]
    if stop_is_report:
        delivery.stopped(state, agent_id, message)
    return _commit(root, state, digest)


def waiting_transcripts(root):
    """Transcripts that can still confirm a delivery."""
    state, _ = _active(root)
    return sorted({t["transcript"] for t in (state or {}).get("tickets", [])
                   if t["transcript"] and t["status"] == "open" and t["report"]
                   and t["report"]["source"] == "handback" and not t["report"]["confirmed"]})


@transaction
def confirm(root, receipts):
    state, digest = _active(root)
    if not state or not receipts:
        return None
    for receipt in receipts:
        delivery.confirm(state, **receipt)
    return _commit(root, state, digest)


def _apply(root, state, ticket):
    """Record the result of one confirmed report. Return a problem text, or None."""
    report = ticket["report"]
    message, role = report["text"], ticket["role"]
    report["used"], report["text"] = True, ""
    if not (message or "").strip() or len(message) > delivery.REPORT_LIMIT:
        problem = "the report is empty or too large"
    else:
        problem = _record(root, state, ticket, role, message)
    if problem is None:
        ticket["status"], ticket["reason"] = "accepted", ""
        return None
    if ticket["status"] != "accepted":
        delivery.mark_rejected(state, ticket, problem)
    ticket["reason"] = problem
    return f"the {role} result was not recorded: {problem}"


def _record_review(root, state, ticket, role, outcome, message):
    """Write the ledger record of one review report. Return the reason when it cannot be recorded."""
    text = specs.read_spec(root, state["spec_id"])
    digest, kind = specs.baseline_digest(text), specs.parse(text)["kind"]
    if kind != "full":
        return "only a full specification has a review record"
    asked = review.requested(list(_blocks(message)))
    if asked is None:
        return "the review mode is not valid; add " + review.SHAPE_HELP
    fields = {}
    if asked[0] == "delta":
        try:
            base, origin = review.delta_base(reviews(root), state["spec_id"], role, asked[1], digest)
            need = review.closure(base["shape"], origin["shape"], review.shape(text))
        except review.Gap as gap:
            return "the delta review is refused, so a full review is needed: " + str(gap)
        if set(need) - set(asked[2]):
            return "the delta review does not cover " + ", ".join(sorted(set(need) - set(asked[2])))
        fields = {"mode": "delta", "base": base["digest"], "origin": origin["digest"], "covered": asked[2]}
    basis = _fixed_basis(state)
    _store_review(root, review.make(spec_id=state["spec_id"], role=role, digest=digest, run=state["run_id"],
                                    brief=basis["brief"], policy=basis["policy"], agent=ticket["agent"],
                                    outcome=outcome, text=text, **fields))
    return None


def _record(root, state, ticket, role, message):
    problem = _decision_gate(root, state, ticket, role, message)
    if problem:
        return problem
    launched_on = ticket["inputs"].get("content")
    content = snapshot(root, state) if launched_on is None else launched_on
    stale = launched_on is not None and launched_on != snapshot(root, state)
    assessing = role in review.ROLES and ticket["phase"] in {"assess", *review.PHASES}
    finalizing = assessing and state["entry"] == "spec" and ticket["phase"] in review.PHASES
    outcome = assessment_of(message) if assessing else None
    if assessing and outcome is None:
        return "it is not a valid assessment; end with " + ASSESSMENT_SHAPE
    if assessing:
        current = reviewed_inputs(root, state)
        if current["spec"] is None or any(ticket["inputs"].get(k) != v for k, v in current.items()):
            return "the reviewed inputs changed, or no specification was attached when the role was launched"
        basis = _fixed_basis(state) or {}
        for key in ("brief", "policy"):
            if (finalizing or key in ticket["inputs"]) and ticket["inputs"].get(key) != basis.get(key):
                return f"the {key} digest of the launch is not the {key} digest of the run"
    if finalizing:
        problem = _record_review(root, state, ticket, role, outcome, message)
        if problem:
            return problem
    reviewing = role in delivery.REVIEW_ROLES
    superseded = reviewing and delivery.superseded(state, ticket)
    stale = stale or superseded
    if reviewing and not any("review" in value for value in _blocks(message)):
        return "it has no json block with a review result"
    for value in _blocks(message):
        if role in {"reviewer", "security"} and "review" in value:
            try:
                state["review"] = merge_review(root, state, value["review"], role, content,
                                               ticket=ticket, stale=stale)
            except (Refused, KeyError, TypeError, AttributeError) as error:
                return str(error)
        if role == "architect" and "deviations" in value and state.get("review"):
            reasons = {d.get("finding"): d.get("reason") for d in value["deviations"] if isinstance(d, dict)}
            for finding in state["review"]["findings"]:
                if finding.get("level") == "should" and str(reasons.get(finding["id"]) or "").strip():
                    finding["deviation"] = {"accepted_by": "architect", "reason": reasons[finding["id"]].strip()}
    if superseded:
        return "a later launch superseded this one; its findings are kept and it approves nothing"
    if stale and reviewing:
        return "the content changed after the launch; its findings stay open and nothing is approved"
    state["roles"] = state["roles"] + [{"role": role, "phase": ticket["phase"], "agent_id": ticket["agent"],
                                        "ticket": ticket["call"], "at": now(),
                                        "content": sha(json.dumps(content, sort_keys=True).encode())}]
    if assessing and not finalizing:
        old = state.get("assessments", {}).get(role)
        if old and old.get("digest") != sha(message.encode()):
            note(state, "replaced", role, ticket["call"], "a later accepted assessment", old.get("digest"))
        state.setdefault("assessments", {})[role] = {
            "agent_id": ticket["agent"], "outcome": outcome, "inputs": ticket["inputs"],
            "lines": sorted(_lines(message))[:200], "digest": sha(message.encode())}
    _decisions_applied(root, state, ticket)
    return None


ASSESSMENT_SHAPE = ('a fenced json block {"assessment": {"outcome": "findings", "items": [...]}} or '
                    '{"assessment": {"outcome": "no-findings", "reason": "..."}}')


def _filled(value):
    if isinstance(value, dict):
        value = value.get("text")
    return isinstance(value, str) and bool(value.strip())


def assessment_of(message):
    """The outcome of a valid assessment, or None. Length is never a criterion."""
    for value in _blocks(message):
        body = value.get("assessment")
        if not isinstance(body, dict):
            continue
        items = body.get("items")
        if body.get("outcome") == "findings" and isinstance(items, list) and items and all(map(_filled, items)):
            return "findings"
        if body.get("outcome") == "no-findings" and isinstance(body.get("reason"), str) and body["reason"].strip():
            return "no-findings"
    return None


def _protected(finding):
    return finding["status"] == "open" and (finding["severity"] == "critical" or finding["level"] == "must"
                                            or finding.get("raised_by") == "security")


def _place(finding):
    """With the ID, what a finding is: one rule at one location."""
    return str(finding["rule"]).strip(), str(finding["location"]).strip()


def _current(reports):
    """The reports that no other one replaces. A report replaces those recorded before its launch.

    `index` is the launch order. `until` is the number of launches when the report was recorded.
    Parallel launches never replace one another, so the delivery order does not count.
    """
    return [old for old in reports if not any(new["index"] >= old["until"] for new in reports)]


def _criterion_rank(row):
    """The worst is the highest. The gate reads a pass without a reference as missing."""
    weak = row["status"] == "missing" or row["status"] == "pass" and not row["reference"]
    return 2 if row["status"] == "fail" else int(weak), row["reference"]


def merge_review(root, state, review, role, content, *, ticket, stale=False):
    """Full review first, then delta: open findings stay open until a review closes them.

    A `stale` result, for content that changed after the launch, only adds findings.
    """
    previous = state.get("review")
    call, rows = ticket["call"], delivery.tickets(state)
    index, until = rows.index(ticket), len(rows)
    seen = dict((previous or {}).get("seen", {}))
    base = ticket["inputs"].get("base", seen.get(role))
    delta = flowpolicy.snapshot_delta(base, content) if base is not None else None
    touched = set().union(*delta.values()) if delta else set()
    seen[role] = content
    known = {f["id"]: f for f in previous["findings"]} if previous else {}
    for row in review["findings"]:
        missing = [k for k in ("id", "severity", "level", "rule", "location", "evidence", "correction")
                   if not str(row.get(k, "")).strip()]
        if missing or row["severity"] not in SEVERITIES or row["level"] not in LEVELS:
            raise Refused(f"finding {row.get('id')} needs id, severity, level, rule, location, evidence "
                          "and correction")
        status = row.get("status", "open")
        if status not in {"open", "closed"}:
            raise Refused("a finding status is open or closed")
        # An ID that names another rule or location is a different finding, from any role: it
        # never replaces or closes the one that holds the ID.
        given = name = str(row["id"])
        number = 1
        while name in known and _place(known[name]) != _place(row):
            name = f"{given}-{role}" + (f"-{number}" if number > 1 else "")
            number += 1
        old = known.get(name)
        if name != given and old is None:
            if status == "closed":
                note(state, "closure refused", role, call, f"{given} has another rule or location; it stays")
                continue
            note(state, "finding id reused", role, call, f"{given} is kept; the new finding is {name}")
        if status == "closed" and (stale or role != "reviewer"):
            status = old["status"] if old else "open"
        # A new finding outside the delta of a later review is late: critical and MUST still block.
        late = old["late"] if old else base is not None and row["location"].split(":")[0] not in touched
        new = {k: str(row[k]) for k in ("severity", "level", "rule", "location", "evidence", "correction")}
        reports = list((old or {}).get("reports", []))
        if old and any(index < r["until"] for r in reports):  # parallel to an earlier report
            late = old["late"] and (base is not None and row["location"].split(":")[0] not in touched)
        reports.append({"index": index, "until": until, "status": status,
                        "severity": new["severity"], "level": new["level"]})
        current = _current(reports)
        if status == "closed" and any(r["status"] == "open" for r in current):
            note(state, "closure refused", role, call, f"{name} stays open in a parallel review")
        status = "open" if any(r["status"] == "open" for r in current) else "closed"
        for field, order in (("severity", SEVERITIES), ("level", LEVELS)):
            new[field] = min((r[field] for r in current), key=order.index)
        if old and _protected(old):
            for field, order in (("severity", SEVERITIES), ("level", LEVELS)):
                if order.index(new[field]) > order.index(old[field]):
                    note(state, "lowering refused", role, call, f"{name} keeps {field} {old[field]}")
                    new[field] = old[field]
        known[name] = {**(old or {"raised_by": role}), **new, "id": name, "status": status, "late": late,
                       "reports": reports}
    if stale:
        kept = previous or {"kind": "full", "snapshot": None, "criteria": {}, "reviewed": None, "baseline": content}
        return {**kept, "seen": dict((previous or {}).get("seen", {})), "findings": list(known.values()),
                "by": sorted(set((previous or {}).get("by", []))), "bound": kept.get("bound", False)}
    same = previous is not None and previous["snapshot"] == content
    evaluations = list(previous.get("evaluations", [])) if same else []
    if same and not evaluations and previous["criteria"]:  # a record of an earlier release
        evaluations = [{"index": -1, "until": 0, "ticket": "", "criteria": previous["criteria"]}]
    found = {}
    for row in review.get("criteria", []) if role == "reviewer" else []:
        if row.get("status") not in {"pass", "fail", "missing"}:
            raise Refused("a criterion status is pass, fail or missing")
        entry = {"status": row["status"], "reference": str(row.get("reference", ""))}
        name = str(row["id"])
        found[name] = max(found.get(name, entry), entry, key=_criterion_rank)
    if found:
        evaluations.append({"index": index, "until": until, "ticket": call, "criteria": found})
        note(state, "criteria", role, call, ", ".join(f"{k}={v['status']}" for k, v in sorted(found.items())),
             sha(json.dumps(content, sort_keys=True).encode()))
    criteria = {}
    for name in sorted({k for e in evaluations for k in e["criteria"]}):
        current = _current([e for e in evaluations if name in e["criteria"]])
        criteria[name] = max((e["criteria"][name] for e in current), key=_criterion_rank)
    return {"evaluations": evaluations, "seen": seen, "kind": "delta" if base is not None else "full", "snapshot": content, "findings": list(known.values()),
            "criteria": criteria, "by": sorted(set((previous or {}).get("by", [])) | {role}), "bound": True,
            "reviewed": content if role == "reviewer" else (previous or {}).get("reviewed"),
            "baseline": previous["baseline"] if previous else content}


def ran(state, role, *, phase=None):
    return any(r["role"] == role and r.get("ticket") and (phase is None or r["phase"] == phase)
               for r in state["roles"])


# Bounded cycles --------------------------------------------------------------

def _count(root, state, digest, name, what):
    """Use one round, or record the blocker and keep the checkpoint. Counters never reset."""
    limit = limits(root)[name]
    used = state["counters"][name]
    if used >= limit:
        if name == "polish":
            raise Refused("the optional polish limit is reached; defer the remaining suggestions")
        state = {**state, "blocker": f"{what} limit of {limit} reached; human intervention is needed"}
        save(root, state, digest)
        raise Refused(state["blocker"])
    return {**state, "counters": {**state["counters"], name: used + 1}}


@transaction
def mediation_round(root):
    state, digest = require(root)
    if state["phase"] not in {"mediate", "assess"}:
        raise Refused("mediation rounds belong to the specification assessment")
    state = _count(root, state, digest, "mediation", "mediation round")
    save(root, state, digest)
    return state["counters"]["mediation"]


# Mediation -------------------------------------------------------------------

COMPARISON_SHAPE = ('{"version": 1, "reports": {"analyst": "<digest>", "architect": "<digest>"}, "questions": '
                    '[{"id": "Q1", "result": "consensus|resolved", "decision": "..."}]}. `ai-dev flow status` '
                    'prints the digests')


@transaction
def compare(root, relative):
    """Record the comparison of the two accepted assessments (REQ-004)."""
    state, digest = require(root)
    if state["entry"] != "spec" or state["phase"] != "mediate":
        raise Refused("a comparison is recorded in the mediate phase of /v2-spec")
    need = _missing_assessments(root, state)
    if need:
        raise Refused("; ".join(need))
    folder = "specs/" + state["spec_id"] + "/"
    if not relative.startswith(folder):
        raise Refused("the comparison is a file in " + folder)
    value = json.loads(migration_safe_path(root, relative).read_text(encoding="utf-8"))
    refusal = Refused("the comparison is not complete. The file is " + COMPARISON_SHAPE)
    if not isinstance(value, dict) or value.get("version") != 1:
        raise refusal
    reports, rows = value.get("reports"), value.get("questions")
    if not isinstance(reports, dict) or not isinstance(rows, list) or not rows:
        raise refusal
    linked = {}
    for role in ("analyst", "architect"):
        current, named = state["assessments"][role]["digest"], str(reports.get(role) or "")
        if len(named) < 12 or not current.startswith(named):
            raise Refused(f"the comparison does not name the current {role} report ({current[:12]})")
        linked[role] = current
    for row in rows:
        if not (isinstance(row, dict) and _filled(row.get("id")) and _filled(row.get("decision"))
                and row.get("result") in {"consensus", "resolved"}):
            raise Refused("every question needs an id, a decision and the result consensus or resolved; "
                          "an open conflict is not recorded")
    save(root, {**state, "comparison": {"reports": linked, **(_fixed_basis(state) or {}),
                                        "questions": [
        {"id": str(r["id"]), "result": r["result"], "decision": str(r["decision"])} for r in rows]}}, digest)


@transaction
def reassess(root):
    """Return a specification run to the assessment with no evidence. Draft, counters, approvals and history stay."""
    state, digest = require(root)
    if state["entry"] != "spec":
        raise Refused("reassess belongs to a specification run")
    note(state, "reassess", "orchestrator", "", "assessments and comparison are discarded")
    state = {k: v for k, v in state.items() if k not in {"assessments", "comparison", "tickets"}}
    save(root, {**state, "phase": "assess"}, digest)


def _missing_review(root, state):
    """A full specification needs a review of the current digest before approval (REQ-001)."""
    text = specs.read_spec(root, state["spec_id"])
    if specs.parse(text)["kind"] != "full":
        return []
    return review.coverage(reviews(root), state["spec_id"], specs.baseline_digest(text))


def _missing_evidence(state):
    """Past mediation the draft changes, so only the existence and the link of the records are checked."""
    records = state.get("assessments", {})
    bound = all(records.get(r, {}).get("inputs") and records[r].get("outcome") for r in ("analyst", "architect"))
    if bound and not _missing_comparison(state):
        return []
    return ["the run has no compared assessments, as with a run of an earlier release: run `ai-dev flow "
            "reassess`; the draft, counters and approvals stay"]


def _missing_comparison(state):
    record = state.get("comparison")
    current = {role: row.get("digest") for role, row in state.get("assessments", {}).items()}
    if record and all(record["reports"].get(r) == current.get(r) for r in ("analyst", "architect")):
        return []
    return ["record the comparison of the two current assessments: write specs/<id>/mediation.json and run "
            "`ai-dev flow compare <file>`"]


def open_findings(state, *, blocking_only=True):
    rows = []
    for finding in state.get("review", {}).get("findings", []):
        if finding["status"] != "open":
            continue
        blocking = (finding["severity"] == "critical" or finding["level"] == "must"
                    or (finding["level"] == "should" and not finding["late"] and "deviation" not in finding))
        if blocking or not blocking_only:
            rows.append(finding)
    return rows


@transaction
def fix_round(root, kind):
    """Go back to implementation for a review or CI correction, or for one optional polish."""
    state, digest = require(root)
    if "blocker" in state:
        raise Refused("run is blocked: " + state["blocker"])
    if "implement" not in [p["id"] for p in definitions()[state["entry"]]["phases"]]:
        raise Refused("this workflow does not change product code")
    if kind == "review":
        failed = state.get("verification", {}).get("passed") is False
        missing = [k for k, v in state.get("review", {}).get("criteria", {}).items() if v["status"] != "pass"]
        if not (open_findings(state) or missing or failed):
            raise Refused("there is no blocking finding or failed criterion to correct")
        name = "review_fix"
    elif kind == "ci":
        if state.get("ci", {}).get("action") != "fix-round":
            raise Refused("a CI correction needs a failed CI result that `ai-dev flow ci` read")
        name = "ci_fix"
    elif kind == "polish":
        if open_findings(state):
            raise Refused("correct the blocking findings first")
        if not open_findings(state, blocking_only=False):
            raise Refused("there is no optional finding to polish")
        name = "polish"
    else:
        raise Refused("a fix round is review, ci or polish")
    state = _count(root, state, digest, name, kind + " correction round")
    state = {k: v for k, v in state.items() if k not in {"verification", "delivery", "ci"}}
    save(root, {**state, "phase": "implement"}, digest)


@transaction
def block(root, reason):
    state, digest = require(root)
    save(root, {**state, "blocker": reason.strip() or "blocked"}, digest)


# Evidence --------------------------------------------------------------------

@transaction
def diagnose(root, reproduced, evidence):
    state, digest = require(root)
    if state["entry"] != "bugfix":
        raise Refused("a diagnosis belongs to the bugfix workflow")
    if reproduced not in {"yes", "no"} or len(evidence.strip()) < 10:
        raise Refused("give yes or no, then the reproduction evidence or why it is not possible")
    save(root, {**state, "diagnosis": {"reproduced": reproduced, "evidence": evidence.strip()}}, digest)


@transaction
def triage(root, relative):
    state, digest = require(root)
    if state["entry"] != "pr-feedback":
        raise Refused("triage belongs to the pr-feedback workflow")
    value = json.loads(migration_safe_path(root, relative).read_text(encoding="utf-8"))
    if isinstance(value, dict):  # the native run uses only `fix_request`
        value = {"must_exceptions": [], "deviations": [], **value}
    try:
        schema_check("comment-triage", value)
    except ValueError as error:
        raise Refused(f"{error}. The file is {TRIAGE_SHAPE}") from None
    if not value["fix_request"]:
        raise Refused("there is no pending comment to resolve")
    save(root, {**state, "triage": value["fix_request"]}, digest)


def command_environment():
    return {k: v for k, v in os.environ.items() if not SECRET_NAME.search(k)}


def verify(root):
    """Run the project commands on the current content and keep the real result."""
    state, _ = require(root)
    require_clean(root, state)
    if state["phase"] not in {"implement", "verify", "review"}:
        raise Refused("verification runs after implementation starts")
    config = project_config(root)
    if (config.get("testing") or {}).get("data") not in {"synthetic", "disposable"}:
        raise Refused('required safeguard missing: declare "testing": {"data": "synthetic"} or "disposable" in '
                      ".ai-dev/config.json only when tests cannot reach production data or services")
    commands = {n: c for n, c in (config.get("commands") or {}).items() if c and n in {"build", "lint", "test"}}
    if "test" not in commands:
        raise Refused("commands.test is not defined in .ai-dev/config.json")
    results, log = [], []
    for name in ("build", "lint", "test"):
        if name not in commands:
            continue
        command = commands[name]
        environment = command_environment()
        program = shutil.which(command["argv"][0], path=environment.get("PATH"))
        folder = migration_safe_path(root, command["cwd"]) if command.get("cwd") not in {None, "."} else Path(root)
        if program is None:
            code, output = 127, command["argv"][0] + " was not found"
        else:
            try:
                done = subprocess.run([program, *command["argv"][1:]], cwd=folder, capture_output=True,
                                      stdin=subprocess.DEVNULL, env=environment,
                                      timeout=command.get("timeout_seconds", COMMAND_SECONDS))
                code, output = done.returncode, (done.stdout + done.stderr).decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                code, output = 124, "the command did not end in time"
        output = flowpolicy.redact_secrets(output)[0]
        results.append({"command": name, "argv": command["argv"], "exit_code": code, "tail": output[-4000:]})
        log.append(f"== {name} exit {code}\n{output}")
    passed = all(r["exit_code"] == 0 for r in results)
    with locked(root):
        return _keep_verification(root, state["run_id"], passed, results, log)


def _keep_verification(root, run_id, passed, results, log):
    state, digest = require(root)
    if state["run_id"] != run_id:
        raise Refused("the run changed while the commands ran; run `ai-dev flow verify` again")
    save_state = {**state, "verification": {"passed": passed, "at": now(), "revision": head(root),
                                            "snapshot": snapshot(root, state), "results": results}}
    if not passed:
        save_state["failure"] = {"unclassified": True, "instance": secrets.token_hex(6)}
    elif "failure" in save_state:
        save_state["failure"] = {**save_state["failure"], "resolved": True}
    save(root, save_state, digest)
    atomic_write(migration_safe_path(root, ".ai-dev-state") / "verify.log", "\n".join(log).encode())
    return {"passed": passed, "results": results}


@transaction
def classify(root, kind, note):
    """TEST-01: classify a failing run before any further edit."""
    state, digest = require(root)
    if not state.get("failure", {}).get("unclassified"):
        raise Refused("there is no unclassified test failure")
    if kind not in CLASSES or len(note.strip()) < 10:
        raise Refused("classify as new, A (regression), B (rule change) or C (flaky or infrastructure) with a note")
    instance = state["failure"].get("instance")
    if kind == "B" and not any(a["rule"] == "TEST-B" and ("targets" not in a or (
            "test-b" in a["targets"] and a["targets"]["test-b"] in {None, instance}))
                               for a in _exceptions_of(root, state)):
        raise Refused("a changed rule needs the user: /v2-approve exception TEST-B <previous and new rule>")
    save(root, {**state, "failure": {"unclassified": False, "classification": kind, "note": note.strip()}}, digest)


# Delivery ----------------------------------------------------------------------

def delivery_evidence(root, state, spec):
    content = snapshot(root, state)
    revision = head(root)
    review = state.get("review", {})
    verification = state.get("verification", {})
    current = verification.get("passed") is True and verification.get("snapshot") == content
    reviewed = bool(review.get("bound")) and review.get("reviewed") == content
    mandatory = [name for name, row in spec["acceptance"].items() if row["level"] == "MUST"]
    criteria = []
    for name in mandatory:
        row = review.get("criteria", {}).get(name) if reviewed else None
        status = row["status"] if row else "missing"
        if status == "pass" and not (current and row["reference"]):
            status = "missing"
        criteria.append({"id": name, "status": status,
                         "references": [row["reference"], "ai-dev flow verify"] if status == "pass" else []})
    digest = sha(json.dumps(content, sort_keys=True).encode())
    granted = [a for a in _exceptions_of(root, state)
               if a["content"] == digest and ("targets" not in a or "must-finding" in a["targets"])]
    violated = {f["rule"] for f in open_findings(state) if f["level"] == "must" and f["severity"] != "critical"}
    records = [{"rule": a["rule"], "decision": "DA-000", "maintainer": "user", "repository": str(root),
                "revision": revision, "reason": a["reason"], "signature": a["id"]}
               for a in granted if a["rule"] in violated]
    findings = []
    for row in review.get("findings", []):
        kept = {k: row[k] for k in ("id", "severity", "status", "late", "level", "rule") if k in row}
        if "deviation" in row:
            kept["deviation"] = row["deviation"]
        findings.append(kept)
    evidence = {"version": 1, "revision": revision, "criteria": criteria, "findings": findings,
                "isolated_tests_verified": current, "full_review_verified": reviewed and "reviewer" in review.get("by", []),
                "open_critical_decisions": [], "must_exceptions": sorted({r["rule"] for r in records}),
                "approvals": records}
    failure = state.get("failure", {})
    if failure.get("classification") in {"A", "C"} or (failure.get("classification") == "B"):
        evidence["test_failures"] = [{"test": "project test command", "classification": failure["classification"],
                                      "resolved": bool(failure.get("resolved") or current)}]
        if failure["classification"] == "B":
            evidence["test_failures"][0]["decision"] = "DA-000"
    return {"version": 1, "mandatory": mandatory}, evidence, {a["id"] for a in granted}


def _effect_of(root, state, record, digest, kind):
    """None when the record takes effect for `kind` now, else the reason that it does not."""
    rule, legacy = record["rule"], "targets" not in record
    context = None if legacy else record["targets"][kind]
    if kind == "must-finding":
        rows = [f for f in open_findings(state, blocking_only=False) if f.get("rule") == rule and f["level"] == "must"]
        if not rows:
            return "finding closed or absent"
        if all(f["severity"] == "critical" for f in rows):
            return "finding critical"
        return "content changed" if record["content"] != digest else None
    if kind == "test-b":
        failure = state.get("failure", {})
        if not failure.get("unclassified"):
            return "failure classified or absent"
        return "a later failure instance" if context not in {None, failure.get("instance")} else None
    items = [i["id"] for i in _triage_items(state) if i["rule"] == rule]
    if legacy:
        return None if items else "comment absent or changed"
    return None if set(context) & set(items) else "comment absent or changed"


def exception_rows(root, state):
    """AC-025: every exception record of the active run, with its types and whether it still has an effect."""
    digest = _content_digest(root, state)
    rows = []
    for record in _exceptions_of(root, state):
        legacy = "targets" not in record
        kinds = [k for k in TARGET_TYPES if legacy and (k != "test-b" or record["rule"] == "TEST-B")] \
            if legacy else [k for k in TARGET_TYPES if k in record["targets"]]
        reasons = {k: _effect_of(root, state, record, digest, k) for k in kinds}
        if all(v is None for v in reasons.values()) or (legacy and any(v is None for v in reasons.values())):
            effect = "applies"
        elif all(reasons.values()):
            text = "; ".join(v if len(kinds) == 1 else f"{k}: {v}" for k, v in reasons.items())
            effect = "no effect: " + text
        else:
            effect = "applies for " + ", ".join(k for k, v in reasons.items() if v is None) + "; no effect for " \
                + "; ".join(f"{k}: {v}" for k, v in reasons.items() if v)
        rows.append({"rule": record["rule"], "types": "legacy, no target type" if legacy else kinds,
                     "effect": effect, "at": record["at"]})
    return rows


def _criterion_lines(root, state):
    """AC-033: for each mandatory criterion without a pass, its state and the evidence that clears it."""
    review, verification = state.get("review", {}), state.get("verification", {})
    content = snapshot(root, state)
    verified = verification.get("passed") is True and verification.get("snapshot") == content
    bound = bool(review.get("bound")) and "reviewer" in review.get("by", [])
    current = bound and review.get("reviewed") == content
    lines = []
    for name, row in load_spec(root, state)["acceptance"].items():
        if row["level"] != "MUST":
            continue
        result = review.get("criteria", {}).get(name) if current else None
        if result and result["status"] == "fail":
            lines.append(f"criterion {name} fails: fix the product, then run `ai-dev flow verify` and "
                         "v2-reviewer on the new content")
        elif result and result["status"] == "pass" and result["reference"] and verified:
            continue
        else:
            if result and result["status"] == "pass" and result["reference"]:
                cause = "no current passing `ai-dev flow verify`"
            elif not bound:
                cause = "no bound review"
            elif not current:
                cause = "the review describes other content"
            elif result:
                cause = "the review gives the criterion no reference"
            else:
                cause = "the review has no result for it"
            need = ["a v2-reviewer result for this criterion on the current content"] if not (
                result and result["status"] == "pass" and result["reference"]) else []
            if not verified:
                need.append("a passing `ai-dev flow verify` on the current content")
            lines.append(f"criterion {name} is missing ({cause}): " + " and ".join(need))
    if lines:
        lines.append("a criterion is never waived: to change one, amend the specification, approve it again "
                     "and have the new criteria reviewed")
    return lines


def _finding_lines(root, state):
    """An exception is suggested only for an open noncritical MUST finding that no record covers."""
    digest = _content_digest(root, state)
    covered = {a["rule"] for a in _exceptions_of(root, state)
               if a["content"] == digest and ("targets" not in a or "must-finding" in a["targets"])}
    return [f"finding {f['id']} (must/{f['severity']}) breaks rule {f['rule']}: correct it with "
            f"`ai-dev flow fix review`, or ask the user to type /v2-approve exception {f['rule']} <reason>"
            for f in open_findings(state) if f["level"] == "must" and f["severity"] != "critical"
            and f.get("rule") not in covered and RULE_TOKEN.fullmatch(f.get("rule") or "")]


def _uncounted_reviews(state):
    """AC-028: earlier evidence does not stand in for a later result that did not count."""
    return [f"launch v2-{role} again; a result of it did not count ({rows[-1]['reason']})"
            for role in delivery.REVIEW_ROLES for rows in [delivery.uncounted(state, role)] if rows]


def delivery_problems(root, state):
    spec = load_spec(root, state)
    problems = _uncounted_reviews(state)
    if not is_approved(root, state["spec_id"]):
        problems.append("G1/G2: the approval does not match the current specification")
    if state.get("failure", {}).get("unclassified"):
        problems.append("classify the failed test run: ai-dev flow classify <new|A|B|C> <note>")
    outside = out_of_scope(root, state)
    if outside:
        problems.append("changes outside the approved scope: " + ", ".join(outside))
    if not snapshot(root, state):
        problems.append("there is no product change")
    if current_branch(root) != state["branch"]:
        problems.append("the working copy is not on the run branch " + state["branch"])
    if state["branch"] == default_branch(root):
        problems.append("delivery needs a run branch: `ai-dev flow branch`")
    requirements, evidence, granted = delivery_evidence(root, state, spec)
    problems += delivery_errors(requirements, evidence, trusted_revision=evidence["revision"],
                                repository=str(root), approval_checker=lambda a: a["signature"] in granted)
    for role in definitions()[state["entry"]]["mandatory"]:
        if role != "orchestrator" and not ran(state, role):
            problems.append(f"mandatory role did not run: v2-{role}")
    return problems


@transaction
def deliver(root):
    """Check the delivery gate and write the pull request body from the recorded facts."""
    state, digest = require(root)
    require_clean(root, state)
    if state["phase"] != "deliver":
        raise Refused("delivery is not the current phase")
    problems = delivery_problems(root, state)
    if problems:
        raise Refused("delivery blocked: " + "; ".join(problems))
    spec = load_spec(root, state)
    content = snapshot(root, state)
    lines = [f"## Scope\n\nSpecification `specs/{state['spec_id']}/spec.md`, baseline "
             f"`{specs.baseline_digest(specs.read_spec(root, state['spec_id']))[:12]}`.", "", "## Requirements", ""]
    lines += [f"- {name} [{row['level']}]: {row['text']}" for name, row in spec["requirements"].items()]
    lines += ["", "## Tests", ""]
    lines += [f"- `{' '.join(r['argv'])}` exit {r['exit_code']}" for r in state["verification"]["results"]]
    lines += ["", "## Acceptance evidence", ""]
    lines += [f"- {name}: {row['status']} ({row['reference']})" for name, row in state["review"]["criteria"].items()]
    lines += ["", "## Open and deferred findings", ""]
    lines += [f"- {f['id']} [{f['level']}/{f['severity']}] {f['rule']}: {f['location']}"
              + (f" (deviation: {f['deviation']['reason']})" if "deviation" in f else "")
              for f in open_findings(state, blocking_only=False)] or ["- none"]
    lines += ["", "Merge needs explicit human authorization (G3).", ""]
    body = flowpolicy.redact_secrets("\n".join(lines))[0]
    atomic_write(migration_safe_path(root, ".ai-dev-state") / "pr-body.md", body.encode())
    save(root, {**state, "delivery": {"snapshot": content, "at": now(), "body": ".ai-dev-state/pr-body.md"}}, digest)
    return {"ready": True, "body": ".ai-dev-state/pr-body.md", "files": sorted(content)}


def workflow_texts(root):
    folder = Path(root) / ".github" / "workflows"
    if not folder.is_dir():
        return []
    return [p.read_text(encoding="utf-8", errors="replace") for p in sorted(folder.iterdir())
            if p.suffix in {".yml", ".yaml"} and p.is_file() and not p.is_symlink()]


def gh(root, *args):
    program = shutil.which("gh")
    if program is None:
        raise Refused("the GitHub CLI is not available, so CI cannot be read; no success is assumed")
    done = subprocess.run([program, *args], cwd=root, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", stdin=subprocess.DEVNULL, timeout=120)
    if done.returncode:
        raise Refused("gh failed: " + done.stderr.strip()[:500])
    return done.stdout


def ci(root, read=gh):
    """Read the CI result of the committed revision from GitHub and decide the next step."""
    state, _ = require(root)
    if state["phase"] != "deliver" or "delivery" not in state:
        raise Refused("run `ai-dev flow deliver` first")
    if snapshot(root, state) != state["delivery"]["snapshot"]:
        raise Refused("the content changed after the delivery gate; verify, review and deliver again")
    uncommitted = changed_files(root, "HEAD")
    pending = sorted(set(state["delivery"]["snapshot"]) & set(uncommitted))
    if pending:
        raise Refused("commit the delivered files first: " + ", ".join(pending))
    revision = head(root)
    mode = flowpolicy.ci_mode(workflow_texts(root), current_branch(root), default_branch(root))["mode"]
    if mode == "none":
        result = {"revision": revision, "action": "continue", "reason": "no CI configured; local tests are the "
                  "only validation", "source": "none"}
    else:
        runs = json.loads(read(root, "run", "list", "--commit", revision, "--limit", "100", "--json",
                               "databaseId,status,conclusion,headSha,name"))
        runs = [r for r in runs if r.get("headSha") == revision]
        failed = [r for r in runs if r["status"] == "completed"
                  and r["conclusion"] not in {"success", "skipped", "neutral"}]
        if not runs:
            result = {"action": "report", "reason": "no run for this commit; do not assume success"}
        elif any(r["status"] != "completed" for r in runs):
            result = {"action": "wait", "reason": "CI is still running"}
        elif not failed:
            result = {"action": "continue", "reason": "passed"}
        else:
            summary = read(root, "run", "view", str(failed[0]["databaseId"]), "--log-failed")[-4000:]
            used = state["counters"]["ci_reruns"].get(str(failed[0]["databaseId"]), 0)
            result = flowpolicy.ci_decision(
                {"conclusion": failed[0]["conclusion"], "failure_summary": summary},
                reruns_used=0 if used < limits(root)["ci_rerun"] else 1)
            result["run_id"] = failed[0]["databaseId"]
        result = {**result, "revision": revision, "source": "github"}
    with locked(root):
        current, digest = require(root)
        if current["run_id"] != state["run_id"] or current.get("delivery") != state["delivery"]:
            raise Refused("the run changed while CI was read; run `ai-dev flow ci` again")
        save(root, {**current, "ci": result}, digest)
    return result


@transaction
def rerun(root, execute=gh):
    """One infrastructure re-run for each failed CI run."""
    state, digest = require(root)
    result = state.get("ci", {})
    if result.get("action") != "rerun-failed":
        raise Refused("a re-run needs an infrastructure failure that `ai-dev flow ci` read")
    key = str(result["run_id"])
    used = state["counters"]["ci_reruns"]
    if used.get(key, 0) >= limits(root)["ci_rerun"]:
        raise Refused("the re-run limit of this CI run is reached")
    save(root, {**state, "counters": {**state["counters"], "ci_reruns": {**used, key: used.get(key, 0) + 1}},
                "ci": {**result, "action": "wait"}}, digest)
    execute(root, "run", "rerun", key, "--failed")


# Phase gates -----------------------------------------------------------------

def missing(root, state):
    """What the current phase still needs before it can end."""
    if "blocker" in state:
        return ["blocked: " + state["blocker"]]
    phase, entry, need = state["phase"], state["entry"], []
    need += [f"the delivery of v2-{role} is not confirmed; wait for its report. If it cannot arrive, ask the user "
             "to type /v2-resume, then launch it again"
             for role in dict.fromkeys(t["role"] for t in delivery.pending(state))]
    try:
        waiting = decisions.pending(decisions.load(root, state["run_id"]))
        stale = continuity.stale_records(root, state) if phase in {"review", "deliver"} else []
    except continuity.Gap as error:
        return need + [str(error)]
    need += [f"a mandatory human decision is pending ({d[:12]}, {i['class']}): the role shall acknowledge it, or type "
             f"/v2-approve decision {d[:12]} applied|waived|irrelevant" for d, i in waiting]
    if stale:
        need.append("evidence is stale after a changed criterion (" + ", ".join(stale) + "): verify and review again")
    if phase in {"verify", "review", "deliver"} and state.get("failure", {}).get("unclassified"):
        need.append("classify the failed test run: ai-dev flow classify <new|A|B|C> <note>")
    if phase == "assess":
        need += _missing_assessments(root, state)
        if not state.get("spec_id"):
            need.append(NO_SPEC)
    elif phase == "mediate":
        if not state.get("spec_id"):
            need.append("the run needs a specification")
        else:
            missing_reports = _missing_assessments(root, state)
            need += missing_reports or _missing_comparison(state)
            if missing_reports:
                need.append("return to the assessment with `ai-dev flow reassess`; the draft and counters stay")
    elif phase in {"draft", "specify"}:
        need += _missing_evidence(state) if entry == "spec" and phase == "draft" else []
        if not state.get("spec_id"):
            return need + [NO_SPEC]
        result = specs.check(root, state["spec_id"])
        need += result["errors"]
        if result["open_questions"]:
            need.append("open questions remain")
        if phase == "specify" and not need and not is_approved(root, state["spec_id"]):
            if not (entry == "task" and initial_request_covers(state["request"], result)):
                need.append(_approve_line(root, state))
    elif phase == "spec-review":
        need += _missing_evidence(state)
        if not state.get("spec_id"):
            return need + [NO_SPEC]
        need += _missing_review(root, state)
    elif phase == "approval":
        need += _missing_evidence(state) if entry == "spec" else []
        if not is_approved(root, state["spec_id"]):
            need += _missing_review(root, state) or [_approve_line(root, state)]
    elif phase == "diagnose":
        if "diagnosis" not in state:
            need.append("record the diagnosis with `ai-dev flow diagnose`")
    elif phase == "plan":
        if not is_approved(root, state["spec_id"]):
            need.append("G1/G2: " + _approve_line(root, state))
        if not ran(state, "architect") and "architect" in definitions()[entry]["mandatory"]:
            need.append("launch v2-architect to plan the slices")
    elif phase == "triage":
        if "triage" not in state:
            need.append("record the comment triage with `ai-dev flow triage`")
        else:
            records = _exceptions_of(root, state)
            need += [f"comment {i['id']} breaks MUST rule {i.get('rule')}: " + (
                     f"/v2-approve exception {i['rule']} <reason>" if RULE_TOKEN.fullmatch(i.get("rule") or "")
                     else "the command cannot take this rule; correct the code or change the comment")
                     for i in _triage_items(state, ruled=False)
                     if not any(a["rule"] == i.get("rule") and ("targets" not in a or i["id"] in
                                                            a["targets"].get("triage-must", []))
                                for a in records)]
    elif phase == "implement":
        if not ran(state, "developer"):
            need.append("launch v2-developer for the slice")
        if not snapshot(root, state):
            need.append("there is no product change")
        outside = out_of_scope(root, state)
        if outside:
            need.append("changes outside the approved scope (revert them or change the spec and get G2): "
                        + ", ".join(outside))
    elif phase == "verify":
        verification = state.get("verification", {})
        if not (verification.get("passed") and verification.get("snapshot") == snapshot(root, state)):
            need.append("`ai-dev flow verify` must pass on the current content")
        if "tester" in definitions()[entry]["mandatory"] and not ran(state, "tester"):
            need.append("launch v2-tester")
    elif phase == "review":
        review = state.get("review", {})
        need += _uncounted_reviews(state)
        if ("reviewer" not in review.get("by", []) or not review.get("bound")
                or review.get("reviewed") != snapshot(root, state)):
            need.append("launch v2-reviewer; its JSON result must describe the current content")
            if entry != "review" and state.get("spec_id"):
                need += _criterion_lines(root, state)
        elif entry != "review":
            need += [f"open finding {f['id']} ({f['level']}/{f['severity']}): `ai-dev flow fix review`"
                     + (", or v2-architect accepts a justified deviation" if f["level"] == "should"
                        and f["severity"] != "critical" else "")
                     for f in open_findings(state) if f["level"] != "must" or f["severity"] == "critical"]
            problems = [] if need else delivery_problems(root, state)
            need += [p for p in problems if not p.startswith("mandatory criterion lacks passing evidence: ")]
            need += _finding_lines(root, state) + _criterion_lines(root, state)
    elif phase == "deliver":
        need += _uncounted_reviews(state)
        if "delivery" not in state or state["delivery"]["snapshot"] != snapshot(root, state):
            need.append("run `ai-dev flow deliver` on the current content")
        elif state.get("ci", {}).get("action") != "continue" or state["ci"].get("revision") != head(root):
            need.append("`ai-dev flow ci` must report success for the committed revision")
    return need


def valid_assessment(root, state, role):
    """The accepted assessment of `role` for the current inputs, or None."""
    record = state.get("assessments", {}).get(role)
    if not record or not record.get("outcome") or not state.get("spec_id"):
        return None
    current = reviewed_inputs(root, state)
    return record if all(record.get("inputs", {}).get(k) == v for k, v in current.items()) else None


def _missing_assessments(root, state):
    need = []
    for role in ("analyst", "architect"):
        if valid_assessment(root, state, role):
            continue
        why = _last_reason(state, role)
        if not why and role in state.get("assessments", {}):
            why = " (its assessment is for inputs that changed, or is from an earlier release)"
        need.append(f"launch v2-{role} and let it finish{why}")
    return need


def _last_reason(state, role):
    rows = [t for t in state.get("tickets", []) if t["role"] == role and t["phase"] == state["phase"]]
    if rows and rows[-1]["status"] == "rejected":
        return f" (the last report did not count: {rows[-1]['reason']})"
    return ""


def _approve_line(root, state):
    digest = specs.baseline_digest(specs.read_spec(root, state["spec_id"]))[:12]
    return f"the user must type: /v2-approve {state['spec_id']} {digest}"


@transaction
def advance(root):
    """End the current phase when its gate passes, and record the lifecycle state."""
    state, digest = require(root)
    require_clean(root, state)
    need = missing(root, state)
    if need:
        raise Refused("; ".join(need))
    phases = [p["id"] for p in definitions()[state["entry"]]["phases"]]
    index = phases.index(state["phase"])
    spec_id = state.get("spec_id")
    if state["phase"] == "specify" and not is_approved(root, spec_id):
        approve_spec(root, spec_id, specs.baseline_digest(specs.read_spec(root, spec_id)),
                     session_id=state["run_id"], basis="initial-request")
    if state["phase"] in {"specify", "approval"}:
        _settle(root, spec_id)
    if index + 1 == len(phases):
        state = {**state, "status": "completed"}
        if spec_id and state["entry"] in {"feature", "task", "bugfix", "pr-feedback"}:
            _move(root, spec_id, "Completed")
    else:
        state = {**state, "phase": phases[index + 1]}
        if spec_id and state["phase"] in {"mediate", "draft"}:
            _move(root, spec_id, "Refining")
        if spec_id and state["phase"] == "implement":
            _move(root, spec_id, "Implementing")
        if spec_id and state["phase"] == "verify":
            _move(root, spec_id, "Validating")
    save(root, state, digest)
    return state


def _move(root, spec_id, target):
    """Walk the lifecycle to `target` through allowed transitions only."""
    path = {"Refining": ("Draft",), "Implementing": ("Approved", "Validating", "Completed"),
            "Validating": ("Implementing",), "Completed": ("Validating",)}
    status = specs.field(specs.read_spec(root, spec_id), "Status")
    if status == target:
        return
    if target == "Implementing" and status == "Completed":
        specs.set_status(root, spec_id, "Refining")
        specs.set_status(root, spec_id, "Approved")
        status = "Approved"
    if status in path[target]:
        specs.set_status(root, spec_id, target)


CAPABILITIES = {"freeze": "supported: a deny at the next tool call of the affected role",
                "deliver": "supported: the launch brief, the handback and the stop gate; sequential fallback otherwise",
                "inject": "unsupported: no probe confirmed it", "interrupt": "unsupported: a running tool is not cancelled"}


def continuity_status(root, state):
    try:
        pin = continuity.read_pin(root, state)
        register = decisions.load(root, state["run_id"])
        lineage = continuity.read_lineage(root)
    except continuity.Gap as error:
        return {"problem": str(error)}
    value = {"pinned": bool(pin) or state["entry"] == "spec" or not state.get("spec_id"),
             "pinned_late": bool(pin and pin["pinned_late"]), "archives": len(lineage["entries"]),
             "gaps": [e["key"] for e in lineage["entries"] if e["gap"]],
             "decisions": decisions.summary(register), "capabilities": CAPABILITIES}
    return value


def status(root):
    state, _ = load(root)
    if not state:
        return {"run": None}
    result = {"run": state["run_id"], "entry": state["entry"], "status": state["status"], "phase": state["phase"],
              "spec": state.get("spec_id"), "request": state["request"], "counters": state["counters"],
              "limits": limits(root), "selected_roles": state["selected"],
              "roles_run": sorted({r["role"] for r in state["roles"]})}
    if "blocker" in state:
        result["blocker"] = state["blocker"]
    result["continuity"] = continuity_status(root, state)
    if state["entry"] == "spec" and state["status"] == "active" and state.get("spec_id"):
        result["review"] = _missing_review(root, state) or "both roles reviewed the current digest"
    if state["entry"] == "spec" and state["status"] == "active":
        result["assessments"] = {role: state["assessments"][role]["digest"][:12]
                                 for role in ("analyst", "architect") if valid_assessment(root, state, role)}
    verification = state.get("verification")
    if verification:
        result["verification"] = {"passed": verification["passed"], "revision": verification["revision"],
                                  "current": verification["snapshot"] == snapshot(root, state),
                                  "results": [{"command": r["command"], "exit_code": r["exit_code"]}
                                              for r in verification["results"]]}
    result["exceptions"] = exception_rows(root, state)
    owner = read_owner(root, state["run_id"])
    if owner:
        result["owner"] = {"revision": owner["revision"], "bound_by": owner["owner"]["bound_by"],
                           "bound_at": owner["owner"]["bound_at"], "previous_owners": len(owner["owners"])}
        result["drift"] = drift_of(root, state, owner)
    if state["status"] == "active":
        row = phase_of(state)
        entry = definitions()[state["entry"]]
        result.update({"next": row["do"], "skills": ["v2-" + s for s in row["skills"]],
                       "needs": missing(root, state), "mandatory_roles": entry["mandatory"],
                       "conditional_roles": entry["conditional"],
                       "open_findings": [f["id"] for f in open_findings(state, blocking_only=False)]})
        if not result["needs"]:
            result["gate"] = "open: do what `next` still asks, then run `ai-dev flow next`"
    return result
