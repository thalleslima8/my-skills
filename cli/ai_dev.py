"""Install and inspect generated assets without touching unmanaged files."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "core/scripts"), str(ROOT / "adapters")]
from runtime import atomic_write, migration_safe_path
from render import CORE, PROVIDERS, render
from cli.distribution import fetch

META = ".ai-dev"
MANIFEST = META + "/manifest.json"
UNDO = META + "/rollback.json"
JOURNAL = META + "/transaction.json"
LOCK = META + "/lock"
SAFE_ASSET = re.compile(
    r"(?:AGENTS\.md|\.claude/agents/v2-[a-z0-9-]+\.md|"
    r"\.github/agents/v2-[a-z0-9-]+\.agent\.md|"
    r"\.claude/skills/v2-[a-z0-9-]+/SKILL\.md)"
)
GUIDE = b"""# Project agent instructions

Project purpose, build commands and stack conventions belong in this file.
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


def load_manifest(root):
    data = read(root, MANIFEST)
    if data is None:
        return None
    doc = json.loads(data)
    if not isinstance(doc, dict) or set(doc) != {"format", "release", "adapters", "files"}:
        raise ValueError("invalid ownership manifest")
    if type(doc["format"]) is not int or doc["format"] != 1 or not isinstance(doc["release"], str):
        raise ValueError("unsupported ownership manifest")
    providers = doc["adapters"]
    if not isinstance(providers, list) or not providers or any(p not in PROVIDERS for p in providers):
        raise ValueError("invalid adapter selection in manifest")
    if sorted(set(providers)) != providers or not isinstance(doc["files"], dict):
        raise ValueError("invalid ownership manifest")
    for name, digest_value in doc["files"].items():
        if not SAFE_ASSET.fullmatch(name) or not isinstance(digest_value, str) or not re.fullmatch(
            r"[0-9a-f]{64}", digest_value
        ):
            raise ValueError("invalid managed asset in manifest")
    return doc


def check_managed(root, doc):
    errors = []
    for path, expected in sorted(doc["files"].items()):
        value = read(root, path)
        if value is None or managed_digest(value) != expected:
            errors.append(path)
    return errors


def plan(root, command, providers):
    old = load_manifest(root)
    if command == "init" and old:
        raise ValueError("already initialized; use upgrade or adapter add")
    if command in {"upgrade", "adapter"} and old is None:
        raise ValueError("not initialized; use init or migrate")
    if command == "migrate" and old:
        raise ValueError("already managed; use upgrade")
    if old:
        errors = check_managed(root, old)
        if errors:
            raise ValueError("managed files changed: " + ", ".join(errors))
    requested = set(providers or (old["adapters"] if old else ("claude-code",)))
    if command == "adapter":
        requested |= set(old["adapters"])
    providers = sorted(requested)
    new = render(providers)
    old_paths = set(old["files"]) if old else set()
    if "AGENTS.md" in old_paths:
        new["AGENTS.md"] = read(root, "AGENTS.md")
    for path in new:
        if path not in old_paths and read(root, path) is not None:
            raise ValueError("refusing to overwrite unmanaged file: " + path)
    changes = {p: b for p, b in new.items() if canonical(read(root, p)) != canonical(b)}
    changes.update({p: None for p in old_paths - new.keys()})
    if command in {"init", "migrate"} and read(root, "AGENTS.md") is None:
        # Create a scaffolding guide but give ownership to the project immediately.
        changes["AGENTS.md"] = GUIDE
    release = json.loads((CORE / "manifest.json").read_text())["version"]
    manifest = {"format": 1, "release": release, "adapters": providers,
                "files": {p: managed_digest(b) for p, b in new.items()}}
    if canonical(read(root, MANIFEST)) != serialized(manifest):
        changes[MANIFEST] = serialized(manifest)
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
        if p != MANIFEST and (p == "AGENTS.md" or not SAFE_ASSET.fullmatch(p)):
            raise ValueError("invalid rollback path")
        if canonical(read(root, p)) != canonical(decode(after)):
            raise ValueError("refusing to roll back a changed file: " + p)
    return {p: decode(b) for p, b in undo["before"].items()} | {UNDO: None}


def terminal_confirmation():
    """Return the first-use prompt, or None when no person can answer."""
    if not sys.stdin.isatty():
        return None

    def confirm(commit, content):
        print(f"First use of this release.\ncommit  {commit}\ncontent {content}\n"
              "Compare the commit with a record that does not come from this source.\n"
              "Type the full commit to trust it: ", end="", file=sys.stderr, flush=True)
        return sys.stdin.readline().strip() == commit

    return confirm


def parser():
    p = argparse.ArgumentParser(prog="ai-dev", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for action in ("init", "migrate", "upgrade", "rollback", "check", "doctor", "adapter"):
        sp = sub.add_parser(action)
        if action == "adapter":
            sp.add_argument("verb", choices=["add"])
            sp.add_argument("provider", choices=PROVIDERS)
        sp.add_argument("--root", type=Path, default=Path.cwd())
        if action in ("init", "migrate", "upgrade"):
            sp.add_argument("--adapter", choices=PROVIDERS, action="append")
        if action in ("init", "migrate", "upgrade", "rollback", "adapter"):
            sp.add_argument("--dry-run", action="store_true")
    sp = sub.add_parser("fetch", help="download one version into the user cache")
    sp.add_argument("version")
    sp.add_argument("--source", required=True)
    return p


def execute(args):
    command = args.command
    if command == "fetch":
        return fetch(args.source, args.version, terminal_confirmation())
    root = args.root.absolute()
    if command == "doctor":
        return {"python": ".".join(map(str, sys.version_info[:3])),
                "native_cli_on_path": {"claude-code": bool(shutil.which("claude")),
                                       "github-copilot": bool(shutil.which("copilot"))},
                "unattended_execution": "not configured by these read-only adapters",
                "interrupted_transaction": read(root, JOURNAL) is not None,
                "installed": load_manifest(root) is not None}
    if read(root, JOURNAL) is not None or migration_safe_path(root, LOCK).exists():
        raise ValueError("installation interrupted or busy; inspect doctor and transaction record")
    if command == "check":
        manifest = load_manifest(root)
        if manifest is None:
            raise ValueError("not initialized")
        drift = check_managed(root, manifest)
        expected = {p: managed_digest(data) for p, data in render(manifest["adapters"]).items()}
        current = {p: d for p, d in manifest["files"].items() if p != "AGENTS.md"}
        if drift or current != expected:
            raise ValueError("adapter drift or release mismatch: " + ", ".join(drift))
        return {"status": "ok", "adapters": manifest["adapters"], "managed_files": len(current)}
    providers = [args.provider] if command == "adapter" else getattr(args, "adapter", None)
    make_plan = lambda: rollback_plan(root) if command == "rollback" else plan(root, command, providers)
    results = make_plan()
    if args.dry_run or not results:
        return {"dry_run": args.dry_run, "changes": preview(results)}
    lock = migration_safe_path(root, LOCK)
    lock.parent.mkdir(exist_ok=True)
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    try:
        if read(root, JOURNAL) is not None or make_plan() != results:
            raise ValueError("installation state changed; inspect and retry")
        transaction(root, results, remember=command != "rollback")
    finally:
        lock.unlink()
    return {"dry_run": False, "changes": preview(results)}


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        print(json.dumps(execute(args), sort_keys=True, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"ai-dev: {error}", file=sys.stderr)
        return 2
    return 0
