"""Install and inspect generated assets without touching unmanaged files."""
from __future__ import annotations

import argparse
from datetime import date
import base64
import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

# Code loaded from the verified cache must not write bytecode into it: that changes
# the cache content and fails the next digest check.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "core/scripts"),) if Path(p).is_dir()]
try:
    from runtime import atomic_write, migration_safe_path
except ImportError:  # installed package
    from ai_dev_runtime.runtime import atomic_write, migration_safe_path
from cli import distribution, launcher, project

PROVIDERS = ("claude-code", "github-copilot")
META = ".ai-dev"
MANIFEST = META + "/manifest.json"  # format 1, read only: replaced by config and lock
CONFIG = META + "/config.json"
LOCKFILE = META + "/lock.json"
UNDO = META + "/rollback.json"
SETTINGS = ".claude/settings.json"
HOOK_PREFIX = "ai-dev hook "
SESSION = ".ai-dev-state/session.json"
JOURNAL = META + "/transaction.json"
BUSY = META + "/busy"
SAFE_ASSET = re.compile(
    r"(?:AGENTS\.md|\.claude/agents/v2-[a-z0-9-]+\.md|"
    r"\.github/agents/v2-[a-z0-9-]+\.agent\.md|"
    r"\.claude/skills/v2-[a-z0-9-]+/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*)"
)
GUIDE = b"""# Project agent instructions

Project purpose, conventions and stack notes belong in this file.
Executable build, test, lint and start commands belong in `.ai-dev/config.json`.
Use the applicable source and tests. Review mandatory criteria before delivery.
The version 2 role and skill assets are generated from my-skills.
Use only isolated test environments. Human approval is required before merge.
"""


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    """Return managed text with LF line endings; leave binary content untouched.

    Git may rewrite LF to CRLF on checkout. Rendered assets are LF, so digests
    recorded by earlier releases stay valid.
    """
    if value is None or b"\0" in value:
        return value
    try:
        value.decode("utf-8")
    except UnicodeDecodeError:
        return value
    return value.replace(b"\r\n", b"\n")


def managed_digest(value):
    return digest(canonical(value))


def serialized(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def read(root, name):
    path = migration_safe_path(root, name)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > 8_000_000:
        raise ValueError(f"unexpected or oversized file: {name}")
    return path.read_bytes()


def write(root, name, value):
    path = migration_safe_path(root, name)
    if value is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, value)


def parse_json(root, name):
    data = read(root, name)
    return None if data is None else json.loads(data)


def load_state(root):
    """Return the ownership state: a lock (version 2), a format 1 manifest, or None."""
    lock, manifest = parse_json(root, LOCKFILE), parse_json(root, MANIFEST)
    if lock is not None and manifest is not None:
        raise ValueError("both a lockfile and a legacy manifest exist; inspect .ai-dev")
    if lock is not None:
        config = parse_json(root, CONFIG)
        if config is None:
            raise ValueError("lockfile without " + CONFIG)
        return {"kind": "lock", "lock": lock, "config": config,
                "adapters": lock["adapters"], "files": {r["path"]: r["sha256"] for r in lock["files"]}}
    if manifest is None:
        return None
    if not isinstance(manifest, dict) or set(manifest) != {"format", "release", "adapters", "files"}:
        raise ValueError("invalid ownership manifest")
    if type(manifest["format"]) is not int or manifest["format"] != 1 or not isinstance(manifest["release"], str):
        raise ValueError("unsupported ownership manifest")
    providers = manifest["adapters"]
    if not isinstance(providers, list) or not providers or any(p not in PROVIDERS for p in providers):
        raise ValueError("invalid adapter selection in manifest")
    if sorted(set(providers)) != providers or not isinstance(manifest["files"], dict):
        raise ValueError("invalid ownership manifest")
    for name, value in manifest["files"].items():
        if not SAFE_ASSET.fullmatch(name) or not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError("invalid managed asset in manifest")
    return {"kind": "manifest", "adapters": providers, "files": manifest["files"], "config": None}


def check_managed(root, files):
    errors = []
    for path, expected in sorted(files.items()):
        value = read(root, path)
        if value is None or managed_digest(value) != expected:
            errors.append(path)
    return errors


def framework(config, *, network):
    """Resolve the requested release to a verified cache folder, then load its renderer."""
    source, version = config["framework"]["source"], config["framework"]["version"]
    pin = distribution.cached_pin(source, version)
    if pin is None:
        if not network:
            raise ValueError(f"version {version} is not cached; run: ai-dev fetch {version} --source {source}")
        pin = distribution.fetch(source, version, terminal_confirmation())
    cache = distribution.verify_cached(pin["content_sha256"])
    spec = importlib.util.spec_from_file_location("ai_dev_render_" + pin["content_sha256"][:16],
                                                  cache / "adapters/render.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {"pin": pin, "core": cache / "core", "version": version,
            "render": module.render, "hooks": getattr(module, "hooks", lambda providers, core: {})}


def render_release(fw, config, providers):
    """Render with the project options. Releases before these options take providers only."""
    if "config" in inspect.signature(fw["render"]).parameters:
        return fw["render"](providers, config=config)
    return fw["render"](providers)


def owned_hooks(settings):
    """The hook entries that this CLI manages: every command starts with `ai-dev hook`."""
    found = {}
    for event, entries in (settings.get("hooks") or {}).items():
        mine = [e for e in entries
                if e.get("hooks") and all(h.get("command", "").startswith(HOOK_PREFIX) for h in e["hooks"])]
        if mine:
            found[event] = mine
    return found


def hook_status(root):
    """Compare the managed hooks of the project with those of its pinned release. Names events only."""
    try:
        state = load_state(root)
        if state is None or state["kind"] != "lock":
            return {"status": "not initialized"}
        fw = framework(state["config"], network=False)
        wanted = fw["hooks"](state["adapters"], fw["core"])
        found = owned_hooks(parse_settings(read(root, SETTINGS)))
    except (ValueError, OSError) as error:
        return {"status": "unknown", "reason": str(error)}
    events = sorted(e for e in {*wanted, *found} if wanted.get(e) != found.get(e))
    return {"status": "differ", "events": events} if events else {"status": "ok"}


def parse_settings(data):
    if data is None:
        return {}
    value = json.loads(data.decode("utf-8-sig"))
    if not isinstance(value, dict) or not isinstance(value.get("hooks", {}), dict) or not all(
            isinstance(v, list) and all(isinstance(e, dict) for e in v) for v in value.get("hooks", {}).values()):
        raise ValueError(SETTINGS + " has an unexpected shape; it is not changed")
    return value


def merge_settings(data, wanted):
    """Replace only the managed hook entries. Every other setting stays. None means no file."""
    settings = parse_settings(data)
    if owned_hooks(settings) == wanted:
        return data
    mine = owned_hooks(settings)
    hooks = {event: [e for e in entries if e not in mine.get(event, [])]
             for event, entries in (settings.get("hooks") or {}).items()}
    for event, entries in wanted.items():
        hooks[event] = hooks.get(event, []) + entries
    hooks = {event: entries for event, entries in hooks.items() if entries}
    settings = {k: v for k, v in settings.items() if k != "hooks"}
    if hooks:
        settings["hooks"] = hooks
    return (json.dumps(settings, indent=2) + "\n").encode() if settings else None


def build_lock(config, fw, rendered):
    return {"format": 1, "source": config["framework"]["source"], "version": fw["version"],
            "commit": fw["pin"]["commit"], "content_sha256": fw["pin"]["content_sha256"],
            "adapters": config["adapters"],
            "adapter_versions": dict.fromkeys(config["adapters"], fw["version"]),
            "extensions": config["extensions"],
            "files": [{"path": p, "sha256": managed_digest(b)} for p, b in sorted(rendered.items())]}


def plan(root, command, request):
    """Compute every change as bytes. `request` holds source, version, adapters, network."""
    old = load_state(root)
    if command == "init" and old:
        raise ValueError("already initialized; use upgrade or adapter add")
    if command in {"upgrade", "adapter"} and old is None:
        raise ValueError("not initialized; use init or migrate")
    if command == "migrate" and old:
        raise ValueError("already managed; use upgrade")
    if old:
        errors = check_managed(root, old["files"])
        if errors:
            raise ValueError("managed files changed: " + ", ".join(errors))
    if old and old["kind"] == "lock":
        config = json.loads(json.dumps(old["config"]))
    elif old:  # a format 1 manifest names no commit, so the user must name the release
        if not request.get("version"):
            raise ValueError("legacy manifest: name the release with --to VERSION --source URL")
        config = None
    else:
        config = None
    if config is None:
        if not (request.get("version") and request.get("source")):
            raise ValueError("name the release with --version VERSION --source URL")
        providers = request.get("adapters") or (old["adapters"] if old else ["claude-code"])
        config = project.default_config(request["source"], request["version"], providers)
    elif request.get("version"):
        config["framework"] = {"source": request.get("source") or config["framework"]["source"],
                               "version": request["version"]}
    if command == "adapter":
        config["adapters"] = sorted(set(config["adapters"]) | set(request["adapters"]))
    fw = framework(config, network=request.get("network", False))
    project.validate_config(config, fw["core"])
    rendered = render_release(fw, config, config["adapters"])
    old_paths = set(old["files"]) if old else set()
    for path in rendered:
        if path not in old_paths and read(root, path) is not None:
            raise ValueError("refusing to overwrite unmanaged file: " + path)
    changes = {p: b for p, b in rendered.items() if canonical(read(root, p)) != canonical(b)}
    changes.update({p: None for p in old_paths - rendered.keys()})
    settings = read(root, SETTINGS)
    merged = merge_settings(settings, fw["hooks"](config["adapters"], fw["core"]))
    if canonical(merged) != canonical(settings):
        changes[SETTINGS] = merged
    if command in {"init", "migrate"} and read(root, "AGENTS.md") is None:
        # Create a scaffolding guide but give ownership to the project immediately.
        changes["AGENTS.md"] = GUIDE
    lock = build_lock(config, fw, rendered)
    project.validate_lock(lock, fw["core"])
    for name, doc in ((CONFIG, config), (LOCKFILE, lock)):
        if canonical(read(root, name)) != serialized(doc):
            changes[name] = serialized(doc)
    if old and old["kind"] == "manifest":
        changes[MANIFEST] = None
    return changes


def encode(data):
    return None if data is None else base64.b64encode(data).decode("ascii")


def decode(data):
    return None if data is None else base64.b64decode(data, validate=True)


def preview(changes):
    return [{"path": name, "operation": "delete" if data is None else "write"}
            for name, data in sorted(changes.items())]


def transaction(root, changes, *, remember):
    if not changes:
        return
    before = {name: encode(read(root, name)) for name in changes}
    recovery = serialized(before)
    if len(recovery) > 8_000_000:
        raise ValueError("transaction is too large")
    write(root, JOURNAL, recovery)
    try:
        for name, data in sorted(changes.items()):
            write(root, name, data)
        if remember:
            tracked_before = {p: v for p, v in before.items() if p != "AGENTS.md"}
            after = {p: encode(b) for p, b in changes.items() if p in tracked_before}
            rollback_bytes = serialized({"before": tracked_before, "after": after})
            if len(rollback_bytes) > 8_000_000:
                raise ValueError("rollback document is too large")
            write(root, UNDO, rollback_bytes)
    except Exception:
        for name, data in sorted(before.items()):
            write(root, name, decode(data))
        write(root, JOURNAL, None)
        raise
    write(root, JOURNAL, None)


def rollback_plan(root):
    previous = read(root, UNDO)
    if previous is None:
        raise ValueError("no rollback checkpoint")
    undo = json.loads(previous)
    if not isinstance(undo, dict) or set(undo) != {"before", "after"} or not all(
        isinstance(undo[k], dict) for k in ("before", "after")
    ) or set(undo["before"]) != set(undo["after"]):
        raise ValueError("invalid rollback record")
    for p, after in undo["after"].items():
        if p not in {MANIFEST, CONFIG, LOCKFILE, SETTINGS} and (p == "AGENTS.md" or not SAFE_ASSET.fullmatch(p)):
            raise ValueError("invalid rollback path")
        if p != SETTINGS and canonical(read(root, p)) != canonical(decode(after)):
            raise ValueError("refusing to roll back a changed file: " + p)
    result = {p: decode(b) for p, b in undo["before"].items()} | {UNDO: None}
    if SETTINGS in result:  # the user owns the rest of this file: later edits of it stay
        current, after = read(root, SETTINGS), decode(undo["after"][SETTINGS])
        if canonical(current) != canonical(after):
            if owned_hooks(parse_settings(current)) != owned_hooks(parse_settings(after)):
                raise ValueError("refusing to roll back changed framework hooks in " + SETTINGS)
            result[SETTINGS] = merge_settings(current, owned_hooks(parse_settings(result[SETTINGS])))
    return result


def terminal_confirmation():
    """Return the first-use prompt, or None when no person can answer.

    A terminal does not prove that a person answered. Pins that the user
    writes into trust.json before the first use are the stronger path.
    """
    if not sys.stdin.isatty():
        return None

    def confirm(commit, content):
        print(f"First use of this release.\ncommit  {commit}\ncontent {content}\n"
              "Compare the commit with a record that does not come from this source.\n"
              "Type the full commit to trust it: ", end="", file=sys.stderr, flush=True)
        return sys.stdin.readline().strip() == commit

    return confirm


def pinned_modules(scripts, names):
    """Import host modules from the verified cache, apart from the CLI's own copies."""
    related = {"runtime", "engine", "reference_host", "simulator", "approvals", "runner", "usage",
               "flowpolicy", "epics", "specs", "workflow", "guard", "delivery", "continuity", "decisions",
               "review"}
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n in related}
    sys.path.insert(0, str(scripts))
    try:
        loaded = [importlib.import_module(n) for n in names]
    finally:
        sys.path.remove(str(scripts))
        for n in related:
            sys.modules.pop(n, None)
        sys.modules.update(saved)
    return loaded


def git_head(root):
    run = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    if run.returncode or not re.fullmatch(r"[0-9a-f]{40}", run.stdout.strip()):
        raise ValueError("a run needs a Git revision: commit the project first")
    return run.stdout.strip()


def git_default_branch(root):
    """The default branch that the clone records for `origin`, else None.

    None means unknown: the host does not guess `main`. A CI mode that depends on the default
    branch is then `unknown`, and a push names only flow/<date> branches.
    """
    run = subprocess.run(["git", "-C", str(root), "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"],
                         capture_output=True, text=True)
    name = run.stdout.strip()
    if run.returncode or not re.fullmatch(r"origin/[A-Za-z0-9._/-]+", name):
        return None
    return name[len("origin/"):]


MAX_WORKFLOW_BYTES = 256_000
MAX_WORKFLOWS = 100


def ci_workflows(root):
    """Read the texts of `.github/workflows/*.yml` and `*.yaml` for the CI mode. Nothing in them runs.

    A link, a file that is not regular, a file that is too large or that is not UTF-8 text stops
    the run: a workflow that the host skips could hide the CI of the run branch.
    """
    folder = root / ".github" / "workflows"
    if not os.path.lexists(folder):
        return []
    if folder.resolve() != root.resolve() / ".github" / "workflows" or not folder.is_dir():
        raise ValueError("the CI workflows folder must be a real folder in the project, not a link")
    texts = []
    for path in sorted(folder.iterdir()):
        if path.suffix not in {".yml", ".yaml"}:
            continue
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"CI workflow {path.name} is not a regular file; the host reads no linked workflow")
        if info.st_size > MAX_WORKFLOW_BYTES or len(texts) >= MAX_WORKFLOWS:
            raise ValueError(f"CI workflow {path.name} is over the read limit")
        try:
            texts.append(path.read_bytes().decode("utf-8"))
        except UnicodeDecodeError:
            raise ValueError(f"CI workflow {path.name} is not UTF-8 text") from None
    return texts


def project_root(value):
    """The project of a hook or workflow command: the named folder, else the nearest pinned one."""
    if value is not None:
        return value.absolute()
    start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).absolute()
    for folder in (start, *start.parents):
        if (folder / LOCKFILE).is_file():
            return folder
    return start


def pinned_release(root):
    """The verified release that the project pins. Offline."""
    state = load_state(root)
    if state is None or state["kind"] != "lock":
        raise ValueError("not initialized: run init first")
    lock = state["lock"]
    pin = distribution.cached_pin(lock["source"], lock["version"])
    if not pin or pin["content_sha256"] != lock["content_sha256"]:
        raise ValueError("lockfile does not match the trusted pin of its version")
    cache = distribution.verify_cached(lock["content_sha256"])
    if not (cache / "core/scripts/guard.py").is_file():
        raise ValueError("the pinned release has no native workflows; upgrade the project")
    return cache


def run_hook(args):
    """Entry of the harness hooks. It reads one JSON event and prints at most one decision."""
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    root = project_root(args.root or Path(os.environ.get("CLAUDE_PROJECT_DIR") or event["cwd"]))
    if args.event == "prompt":
        hint = prompt_hint(root, event)
        return hint or capture_decision(root, event)
    if args.event != "command" and not (root / SESSION).exists():
        return None  # no run: the framework does not restrict ordinary use
    cache = pinned_release(root)
    guard, workflow = pinned_modules(cache / "core/scripts", ("guard", "workflow"))
    if args.event == "pre-tool":
        return guard.pre_tool(root, event)
    if args.event in {"subagent-start", "subagent-stop", "post-tool"}:
        adapter = delivery_adapter(cache)
        if adapter is None:
            return None
        problem = delivery_event(args.event, adapter, workflow, root, event)
        return {"systemMessage": "my-skills v2: " + problem} if problem else None
    try:
        context = guard.command(root, event)
    except (OSError, ValueError, KeyError) as error:
        return {"decision": "block", "reason": "my-skills v2: " + str(error)}
    if context is None:
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptExpansion", "additionalContext": context}}


def capture_decision(root, event):
    """While a specialist runs, a prompt of the main session is a human answer. A failure is shown, never silent."""
    if not (root / SESSION).exists() or not str(event.get("prompt") or "").strip():
        return None
    try:
        cache = pinned_release(root)
        workflow, = pinned_modules(cache / "core/scripts", ("workflow",))
        found = getattr(workflow, "capture_prompt", None)
        did = found(root, session_id=str(event.get("session_id") or ""), prompt_id=str(event.get("prompt_id") or ""),
                    text=str(event.get("prompt"))) if found else None
    except (OSError, ValueError, KeyError) as error:
        return {"systemMessage": "my-skills v2: the answer was not recorded as a decision: " + str(error)}
    if not did:
        return None
    note = (f"my-skills v2: this answer is decision {did[:12]} while a specialist runs. Tell the user to set it with "
            f"/v2-approve decision {did[:12]} urgent|deferrable|irrelevant if it is not mandatory and deferrable.")
    return {"systemMessage": note, "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}


def prompt_hint(root, event):
    """A hint only: no run, approval, state change or log of the prompt."""
    guard, = pinned_modules(pinned_release(root) / "core/scripts", ("guard",))
    check = getattr(guard, "unexpanded_command", None)
    if check is None or not check(event.get("prompt")):
        return None
    return {"systemMessage": guard.HINT, "hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": guard.HINT + " No workflow started. Tell the user this in their language, and do "
        "not carry out the command yourself."}}


def delivery_adapter(cache):
    """The Claude Code delivery reader of the pinned release, or None for a release without it."""
    path = cache / "adapters/claude_delivery.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("ai_dev_claude_delivery", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def delivery_event(name, adapter, workflow, root, event):
    """Translate one harness event into the neutral calls of the workflow. Return a problem or None."""
    role = str(event.get("agent_type") or "")
    agent = event.get("agent_id")
    if name == "post-tool":
        tool = event.get("tool_name")
        if tool in adapter.LAUNCH_TOOLS:
            result = adapter.launch_result(event.get("tool_response"))
            if result:
                return workflow.agent_launched(root, call_id=event.get("tool_use_id"), **result)
        elif tool == adapter.HANDBACK_TOOL and role.startswith("v2-"):
            response = event.get("tool_response")
            if isinstance(response, dict) and response.get("success") is True:
                return workflow.handback_delivered(root, agent_id=agent, call_id=event.get("tool_use_id"))
        return None
    if not role.startswith("v2-"):
        return None
    if name == "subagent-start":
        return workflow.agent_started(root, agent_id=agent, role=role[3:], session_id=event.get("session_id"),
                                      turn_id=event.get("prompt_id"))
    return workflow.record_role(root, role[3:], event.get("last_assistant_message"), agent_id=agent,
                                stop_is_report=adapter.stop_is_report(event.get("permission_mode")),
                                transcript=event.get("agent_transcript_path"),
                                main_transcript=event.get("transcript_path"))


def confirm_deliveries(cache, workflow, root):
    """Before a flow command, read the delivery records that the harness wrote since the last event."""
    adapter = delivery_adapter(cache)
    if adapter is None:
        return
    for path in workflow.waiting_transcripts(root):
        workflow.confirm(root, adapter.receipts(path))


def usage_report(cache, workflow, root):
    state, _ = workflow.load(root)
    if not state:
        raise ValueError("there is no run")
    spec = importlib.util.spec_from_file_location("ai_dev_claude_usage", cache / "adapters/claude_usage.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    usage, = pinned_modules(cache / "core/scripts", ("usage",))
    rows = []
    for entry in state.get("transcripts", []):
        role, stage, path = entry.split("|", 2)
        rows += reader.rows(path, role, stage)
    return {"run": state["run_id"], "available": bool(rows), "groups": usage.aggregate(rows),
            "note": None if rows else "usage is unknown: no transcript metrics are available"}


def flow_command(args):
    root = project_root(args.root)
    cache = pinned_release(root)
    workflow, specs = pinned_modules(cache / "core/scripts", ("workflow", "specs"))
    action, rest = args.action, args.values
    text = " ".join(rest)
    confirm_deliveries(cache, workflow, root)

    def one():
        if len(rest) != 1:
            raise ValueError(f"flow {action} takes one value")
        return rest[0]

    if args.command == "spec":
        if action == "new":
            spec_id = specs.create(root, one(), "full" if args.full else "reduced", cache / "core/templates")
            state, _ = workflow.load(root)
            if state and state["status"] == "active" and not state.get("spec_id"):
                workflow.attach(root, spec_id)
            return {"spec": spec_id, "folder": "specs/" + spec_id}
        if action == "check":
            result = specs.check(root, one())
            if result["errors"]:
                raise ValueError("; ".join(result["errors"]))
            return {"spec": rest[0], "status": result["status"], "open_questions": result["open_questions"],
                    "digest": specs.baseline_digest(specs.read_spec(root, rest[0]))[:12],
                    "approved": workflow.is_approved(root, rest[0])}
        if action == "digest":
            return {"digest": specs.baseline_digest(specs.read_spec(root, one()))[:12]}
        raise ValueError("spec takes new, check or digest")
    if action == "status":
        return workflow.status(root)
    if action == "next":
        workflow.advance(root)
        return workflow.status(root)
    if action == "diff":
        state, _ = workflow.require(root)
        names = sorted(workflow.snapshot(root, state))
        review = state.get("review")
        return {"base_revision": state["base_revision"], "changed": names,
                "changed_since_review": workflow.flowpolicy.snapshot_delta(
                    review["reviewed"], workflow.snapshot(root, state))
                if review and review.get("reviewed") is not None else None,
                "open_findings": workflow.open_findings(state, blocking_only=False)}
    if action == "verify":
        return workflow.verify(root)
    if action == "usage":
        return usage_report(cache, workflow, root)
    if action == "deliver":
        return workflow.deliver(root)
    if action == "ci":
        return workflow.ci(root)
    if action == "branch":
        return {"branch": workflow.branch(root)}
    if action == "abort":
        if not sys.stdin.isatty():
            raise ValueError("abort is a human action: run it in a terminal, or type /v2-stop abort")
        workflow.suspend(root, abort=True)
    elif action == "rerun":
        workflow.rerun(root)
    elif action == "round" and one() == "mediation":
        workflow.mediation_round(root)
    elif action == "fix":
        workflow.fix_round(root, one())
    elif action == "select" and len(rest) >= 2:
        workflow.select(root, rest[0], " ".join(rest[1:]))
    elif action == "attach":
        workflow.attach(root, one())
    elif action == "compare":
        workflow.compare(root, one())
    elif action == "reassess" and not rest:
        workflow.reassess(root)
    elif action == "block" and text:
        workflow.block(root, text)
    elif action == "diagnose" and len(rest) >= 2:
        workflow.diagnose(root, rest[0], " ".join(rest[1:]))
    elif action == "triage":
        workflow.triage(root, one())
    elif action == "classify" and len(rest) >= 2:
        workflow.classify(root, rest[0], " ".join(rest[1:]))
    else:
        raise ValueError(f"unknown or incomplete flow action: {action}")
    return workflow.status(root)


def run_workflow(root, args):
    """Drive a workflow from the project lock. Native sessions are disabled until validated.

    Each invocation reads the CI workflow files again and stores the CI mode in the run.
    """
    state = load_state(root)
    if state is None or state["kind"] != "lock":
        raise ValueError("not initialized: run init first")
    execute(argparse.Namespace(command="check", root=root))  # offline integrity check first
    revision = git_head(root)
    key = hashlib.sha256(str(root).encode()).hexdigest()[:16]
    state_dir = distribution.home() / "runs" / key
    fw = framework(state["config"], network=False)
    if args.simulate is None:
        plan = launcher.launch_plan(
            role="developer", project=root, state_dir=state_dir, revision=revision,
            scope=["README.md"], broker_script=ROOT / "prototypes/e13/broker_mcp.py")
        plan["files"] = sorted(plan["files"])
        if args.dry_run:
            return {"dry_run": True, "native_broker": launcher.capabilities()["native-broker"],
                    "launch_plan": plan}
        raise ValueError("native sessions are disabled: the broker bypass tests are not validated. "
                         "Use --simulate for a scripted run or --dry-run to see the launch plan")
    engine, reference_host, runtime, simulator = pinned_modules(
        fw["core"] / "scripts", ("engine", "reference_host", "runtime", "simulator"))
    default_branch = git_default_branch(root)
    workflows = ci_workflows(root)
    state_dir.mkdir(parents=True, exist_ok=True)
    host = reference_host.ReferenceHost(state_dir, root, revision)
    if runtime.state_read(state_dir, "run")[0] is None:
        branch = engine.flowpolicy.run_branch(date.today().isoformat(), default_branch)
        host.begin(engine.workflow_state("run-" + revision[:12], branch, revision, args.workflow))
    host.record_ci(runtime.TrustedContext("orchestrator"), workflows, default_branch=default_branch)
    script = json.loads(args.simulate.read_text(encoding="utf-8"))
    agents = {}
    for path in sorted((fw["core"] / "agents").glob("*.json")):
        agents[path.stem] = json.loads(path.read_text(encoding="utf-8"))["accepts"]
    order = simulator.Simulator(host, script, agents).run()
    return {"simulated": True, "workflow": args.workflow, "revision": revision, "stages": order,
            "ci": host.run_state()["ci"]}


def parser():
    p = argparse.ArgumentParser(prog="ai-dev", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for action in ("init", "migrate", "upgrade", "rollback", "check", "doctor", "adapter", "command"):
        sp = sub.add_parser(action)
        if action == "adapter":
            sp.add_argument("verb", choices=["add"])
            sp.add_argument("provider", choices=PROVIDERS)
        if action == "command":
            sp.add_argument("name", choices=project.COMMANDS)
        sp.add_argument("--root", type=Path, default=Path.cwd())
        if action in ("init", "migrate"):
            sp.add_argument("--version")
            sp.add_argument("--source")
        if action == "upgrade":
            sp.add_argument("--to", dest="version", help="release to move to (may use the network)")
            sp.add_argument("--source")
        if action in ("init", "migrate", "upgrade"):
            sp.add_argument("--adapter", choices=PROVIDERS, action="append")
        if action in ("init", "migrate", "upgrade", "rollback", "adapter"):
            sp.add_argument("--dry-run", action="store_true")
    sp = sub.add_parser("run", help="opt-in v2 launcher: run a workflow through the trusted host")
    sp.add_argument("workflow")
    sp.add_argument("--root", type=Path, default=Path.cwd())
    sp.add_argument("--simulate", type=Path, help="scripted stage results; no model is used")
    sp.add_argument("--dry-run", action="store_true", help="print the native launch plan only")
    sp = sub.add_parser("hook", help="harness hook entry (reads one JSON event)")
    sp.add_argument("event", choices=["pre-tool", "post-tool", "command", "prompt", "subagent-start", "subagent-stop"])
    sp.add_argument("--root", type=Path)
    for name, help_text in (("flow", "gates and state of the active native run"),
                            ("spec", "specification folders")):
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("action")
        sp.add_argument("values", nargs="*")
        sp.add_argument("--root", type=Path)
        if name == "spec":
            sp.add_argument("--full", action="store_true")
            sp.add_argument("--reduced", action="store_true")
    sp = sub.add_parser("fetch", help="download one version into the user cache")
    sp.add_argument("version")
    sp.add_argument("--source", required=True)
    return p


def execute(args):
    command = args.command
    if command == "fetch":
        return distribution.fetch(args.source, args.version, terminal_confirmation())
    if command in {"flow", "spec"}:
        return flow_command(args)
    root = args.root.absolute()
    if command == "run":
        return run_workflow(root, args)
    if command == "doctor":
        cache = distribution.home() / "cache"
        return {"python": ".".join(map(str, sys.version_info[:3])),
                "native_cli_on_path": {"claude-code": bool(shutil.which("claude")),
                                       "github-copilot": bool(shutil.which("copilot"))},
                "git_on_path": bool(shutil.which("git")),
                "docker_on_path": bool(shutil.which("docker")),
                "bash_on_path": bool(shutil.which("bash")),
                "ai_dev_on_path": bool(shutil.which("ai-dev")),
                "capabilities": launcher.capabilities(),
                "cached_versions": len([p for p in cache.iterdir() if not p.name.startswith(".")])
                if cache.is_dir() else 0,
                "native_workflows": "Claude Code: project hooks gate the /v2-* commands; they need bash "
                                    "and ai-dev on PATH. GitHub Copilot: not validated",
                "interrupted_transaction": read(root, JOURNAL) is not None,
                "installed": load_state(root) is not None,
                "project_hooks": hook_status(root)}
    if read(root, JOURNAL) is not None or migration_safe_path(root, BUSY).exists():
        raise ValueError("installation interrupted or busy; inspect doctor and transaction record")
    if command == "check":
        state = load_state(root)
        if state is None:
            raise ValueError("not initialized")
        if state["kind"] != "lock":
            raise ValueError("legacy manifest: run upgrade --to VERSION --source URL")
        lock, config = state["lock"], state["config"]
        cache = distribution.verify_cached(lock["content_sha256"])
        project.validate_lock(lock, cache / "core")
        project.validate_config(config, cache / "core")
        if (config["framework"] != {"source": lock["source"], "version": lock["version"]}
                or config["adapters"] != lock["adapters"] or config["extensions"] != lock["extensions"]):
            raise ValueError("configuration and lockfile differ; run upgrade")
        pin = distribution.cached_pin(lock["source"], lock["version"])
        if not pin or (pin["commit"], pin["content_sha256"]) != (lock["commit"], lock["content_sha256"]):
            raise ValueError("lockfile does not match the trusted pin of its version")
        fw = framework(config, network=False)
        expected = {p: managed_digest(b) for p, b in render_release(fw, config, lock["adapters"]).items()}
        drift = check_managed(root, state["files"])
        if drift or state["files"] != expected:
            raise ValueError("adapter drift or release mismatch: " + ", ".join(drift))
        if owned_hooks(parse_settings(read(root, SETTINGS))) != fw["hooks"](lock["adapters"], fw["core"]):
            raise ValueError("framework hooks in " + SETTINGS + " differ from the pinned release; run upgrade")
        return {"status": "ok", "version": lock["version"], "commit": lock["commit"],
                "adapters": lock["adapters"], "managed_files": len(expected)}
    if command == "command":
        state = load_state(root)
        if state is None or state["kind"] != "lock":
            raise ValueError("not initialized")
        return project.command_argv(state["config"], args.name)
    network = command == "upgrade" and bool(args.version) and not args.dry_run
    request = {"version": getattr(args, "version", None), "source": getattr(args, "source", None),
               "adapters": [args.provider] if command == "adapter" else getattr(args, "adapter", None),
               "network": network}
    make_plan = lambda: rollback_plan(root) if command == "rollback" else plan(root, command, request)
    results = make_plan()
    if args.dry_run or not results:
        return {"dry_run": args.dry_run, "changes": preview(results)}
    lock = migration_safe_path(root, BUSY)
    lock.parent.mkdir(exist_ok=True)
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    try:
        request["network"] = False  # the plan is repeated under the lock from the cache
        if read(root, JOURNAL) is not None or make_plan() != results:
            raise ValueError("installation state changed; inspect and retry")
        transaction(root, results, remember=command != "rollback")
    finally:
        lock.unlink()
    return {"dry_run": False, "changes": preview(results)}


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "hook":
            decision = run_hook(args)
            if decision is not None:
                print(json.dumps(decision))
            return 0
        print(json.dumps(execute(args), sort_keys=True, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"ai-dev: {error}", file=sys.stderr)
        return 2
    return 0
