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
MAX_EPIC_BYTES = 1_000_000
# `Depends on:`, `**Depends on:**`, `- Depends on:` and `**Depends on**:`, in any letter case.
DEPENDS_ON = re.compile(r"(?:[-*+]\s+)?(?:\*\*|__)?depends on(?:\*\*|__)?:(?:\*\*|__)?(?P<names>.*)", re.IGNORECASE)
PENDING_ITEM = re.compile(r"\s*[-*] \[ \]")


def epic_path(root, state, slug):
    if state not in STATES or not SLUG.fullmatch(slug):
        raise ValueError("unknown state or unsafe slug")
    return f"docs/epics/{state}/{slug}.md"


def read_epics(root):
    """Read the epics below `docs/epics/{state}/` for a run. The function reads; it never writes.

    Each epic is {"slug", "title", "path", "state", "depends_on", "pending"}: the title is the first
    `# ` heading (else the slug), `depends_on` lists the slugs of a `Depends on:` line (DEPENDS_ON
    forms; `none` or `-` is no dependency), and `pending` counts the unchecked `- [ ]` items. A link
    or junction in the path (`docs`, `docs/epics`, the state folder, the file), a file that is not
    regular or UTF-8 text, a file over MAX_EPIC_BYTES or an unsafe file name stops the read.
    """
    if not Path(root).is_dir():
        return []
    epics = []
    for state in STATES:
        folder = migration_safe_path(root, f"docs/epics/{state}")
        if not folder.exists():
            continue
        if not folder.is_dir():
            raise ValueError(f"docs/epics/{state} must be a folder")
        for found_path in sorted(folder.glob("*.md")):
            slug = found_path.stem
            relative = f"docs/epics/{state}/{found_path.name}"
            if not SLUG.fullmatch(slug):
                raise ValueError(f"epic file is not a safe, regular text file: {relative}")
            path = migration_safe_path(root, relative)
            if not path.is_file():
                raise ValueError(f"epic file is not a safe, regular text file: {relative}")
            with path.open("rb") as handle:
                data = handle.read(MAX_EPIC_BYTES + 1)
            if len(data) > MAX_EPIC_BYTES:
                raise ValueError(f"epic file is over the {MAX_EPIC_BYTES}-byte read limit: {relative}")
            lines = data.decode("utf-8").splitlines()
            title = next((line[2:].strip() for line in lines if line.startswith("# ")), "") or slug
            depends_on = []
            for line in lines:
                found = DEPENDS_ON.match(line.strip())
                if found:
                    for name in (n.strip().strip("`*") for n in found["names"].split(",")):
                        if name and name.lower() not in {"none", "-"} and name not in depends_on:
                            depends_on.append(name)
            epics.append({"slug": slug, "title": title, "path": epic_path(root, state, slug), "state": state,
                          "depends_on": depends_on, "pending": sum(1 for line in lines if PENDING_ITEM.match(line))})
    return epics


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
