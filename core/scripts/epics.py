"""Epic bookkeeping that a host performs: moves between states and shared briefs.

Paths are checked against the project root. The functions never run Git; a host
that wants history calls `git mv` itself and passes the same arguments.
"""
from __future__ import annotations

from pathlib import Path
import re

from runtime import atomic_write, migration_safe_path

STATES = ("backlog", "in-progress", "done")
SLUG = re.compile(r"[a-z0-9][a-z0-9._-]{0,80}")


def epic_path(root, state, slug):
    if state not in STATES or not SLUG.fullmatch(slug):
        raise ValueError("unknown state or unsafe slug")
    return f"docs/epics/{state}/{slug}.md"


def move_epic(root, slug, source, target, *, index="docs/README.md"):
    """Move an epic file between states and rewrite its path in the index, if there is one."""
    if (STATES.index(target) if target in STATES else -1) < 0 or source == target:
        raise ValueError("an epic moves to a different known state")
    old, new = epic_path(root, source, slug), epic_path(root, target, slug)
    src, dst = migration_safe_path(root, old), migration_safe_path(root, new)
    if not src.is_file() or dst.exists():
        raise ValueError("epic file is missing or the target already exists")
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.replace(dst)
    updated = False
    path = migration_safe_path(root, index)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        relative_old = old.removeprefix("docs/")
        replaced = text.replace(relative_old, new.removeprefix("docs/"))
        if replaced != text:
            atomic_write(path, replaced.encode("utf-8"), 0o644)
            updated = True
    return {"from": old, "to": new, "index_updated": updated}


def write_shared_brief(root, run_id, name, text):
    """Write a prompt that goes to several agents once and return its path.

    The same name with the same text returns the same path. Different text under
    the same name is refused, so two agents never receive different versions.
    """
    if not SLUG.fullmatch(name) or not SLUG.fullmatch(run_id):
        raise ValueError("unsafe name")
    relative = f".flow/{run_id}/briefs/{name}.md"
    path = migration_safe_path(root, relative)
    data = text.encode("utf-8")
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("a shared brief is written once")
        return relative
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, data, 0o644)
    return relative


def create_epic(root, slug, text, *, user_consent, state="backlog"):
    """Formalize a confirmed result as an epic only when the user agreed."""
    if user_consent is not True:
        raise PermissionError("an epic is created or updated only with the user's consent")
    relative = epic_path(root, state, slug)
    path = migration_safe_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, text.encode("utf-8"), 0o644)
    return relative
