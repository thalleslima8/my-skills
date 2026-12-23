"""Execution continuity (spec 005): the pinned baseline, the archive and lineage of terminal runs, the
evidence ledger and the read-only classification of prior work.

Every file lives in `.ai-dev-state/` and is written with the atomic write. `workflow.py` holds the run lock
when it calls a function that writes. These files are not signed: a program that runs as the user can
rewrite them (RR-002-1, RR-004-1). Nothing here deletes an archive.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil

import review
import specs
from runtime import atomic_write, migration_safe_path, schema_check

STATE = ".ai-dev-state"
ARCHIVE = STATE + "/archive"
MAX_BYTES = 2_000_000


class Gap(ValueError):
    """A sidecar cannot be used. The message says what to do."""


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _dump(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def path_of(root, name):
    return migration_safe_path(root, f"{STATE}/{name}")


def read(root, name, schema, run_id=None):
    """A sidecar of this run, or None. A corrupt file is a Gap, never silently replaced."""
    path = path_of(root, name)
    if not path.is_file():
        return None
    if path.stat().st_size > MAX_BYTES:
        raise Gap(f"{name} is over the size limit; restore it or stop the run")
    try:
        value = json.loads(path.read_bytes().decode("utf-8"))
        schema_check(schema, value)
    except (OSError, ValueError) as error:
        raise Gap(f"{name} is not valid ({error}); restore it from the archive or stop the run") from None
    return None if run_id and value.get("run_id") != run_id else value


def write(root, name, schema, value):
    schema_check(schema, value)
    folder = migration_safe_path(root, STATE)
    folder.mkdir(exist_ok=True)
    atomic_write(path_of(root, name), _dump(value))


# Pinned baseline (REQ-008) ----------------------------------------------------

def criteria(text):
    """The meaning of each requirement and criterion is its digest, so a changed text under one ID differs."""
    return {name: row["sha"] for name, row in review.shape(text)["ids"].items()}


def pin_value(state, text, approval_id, *, late):
    return {"version": 1, "run_id": state["run_id"], "spec_id": state["spec_id"],
            "spec_digest": specs.baseline_digest(text), "approval_id": approval_id or "",
            "items": criteria(text), "base_revision": state["base_revision"], "pinned_late": late,
            "reconciliations": []}


def read_pin(root, state):
    return read(root, "baseline.json", "baseline", state["run_id"])


def write_pin(root, state, text, approval_id, *, late=False):
    write(root, "baseline.json", "baseline", pin_value(state, text, approval_id, late=late))


def pin_drift(root, state, text):
    """None, or (old digest, new digest) when the governing specification is not the pinned one."""
    pin = read_pin(root, state)
    now_digest = specs.baseline_digest(text)
    return (pin["spec_digest"], now_digest) if pin and pin["spec_digest"] != now_digest else None


def reconcile_pin(root, state, text, approval_id, *, by, at):
    """Accept the current specification. Record both digests and mark the dependent evidence stale."""
    pin = read_pin(root, state)
    if not pin:
        return []
    new = criteria(text)
    changed = sorted(name for name in pin["items"].keys() | new.keys() if pin["items"].get(name) != new.get(name))
    pin["reconciliations"] = pin["reconciliations"] + [{
        "at": at, "by": by, "old": pin["spec_digest"], "new": specs.baseline_digest(text), "changed": changed[:100]}]
    pin.update({"spec_digest": specs.baseline_digest(text), "approval_id": approval_id or "", "items": new})
    write(root, "baseline.json", "baseline", pin)
    mark_stale(root, state, changed)
    return changed


# Evidence ledger (REQ-015) ----------------------------------------------------

def read_evidence(root, state):
    return read(root, "evidence.json", "evidence-ledger", state["run_id"]) or {
        "version": 1, "run_id": state["run_id"], "records": []}


def refresh_evidence(root, state, text, snapshot_now):
    """Derive one record for each criterion that the review passed, from the run state. No second writer."""
    result = (state.get("review") or {}).get("criteria") or {}
    current = criteria(text)
    ledger = read_evidence(root, state)
    known = {r["id"] for r in ledger["records"]}
    reviewed = state["review"].get("reviewed") if state.get("review") else None
    added = False
    seen = _reviews_seen(state)
    for name, row in sorted(result.items()):
        if row.get("status") != "pass" or name not in current or not isinstance(reviewed, dict):
            continue
        if any(r["criterion"] == name and r["status"] == "stale" and seen <= r.get("fence", -1)
               for r in ledger["records"]):
            continue  # the pass is the old review of the old text: a new review is needed (AC-015)
        record = {"kind": "review", "criterion": name, "criterion_digest": current[name],
                  "paths": {p: d for p, d in sorted(reviewed.items())}, "status": "valid",
                  "ticket": state["run_id"], "review_no": seen}
        record["id"] = _sha(json.dumps(record, sort_keys=True).encode())
        if record["id"] not in known:
            ledger["records"].append(record)
            added = True
    if added:
        write(root, "evidence.json", "evidence-ledger", ledger)
    return ledger


def _reviews_seen(state):
    return sum(1 for h in state.get("history", []) if h.get("event") == "criteria")


def mark_stale(root, state, changed):
    ledger = read(root, "evidence.json", "evidence-ledger", state["run_id"])
    if not ledger:
        return
    for record in ledger["records"]:
        if record["criterion"] in changed and record["status"] == "valid":
            record["status"] = "stale"
            record["fence"] = _reviews_seen(state)
    write(root, "evidence.json", "evidence-ledger", ledger)


def stale_records(root, state):
    ledger = read(root, "evidence.json", "evidence-ledger", state["run_id"])
    if not ledger:
        return []
    valid = {r["criterion"] for r in ledger["records"] if r["status"] == "valid"}
    return sorted({r["criterion"] for r in ledger["records"] if r["status"] == "stale"} - valid)


def carry(record, text, snapshot_now, *, verified):
    """The status of an archived record for the current content: valid, stale or unknown (REQ-015)."""
    if not verified:
        return "unknown"
    current = criteria(text)
    if current.get(record["criterion"]) != record["criterion_digest"]:
        return "stale"
    if any(snapshot_now.get(path) != digest for path, digest in record["paths"].items()):
        return "stale"
    return "valid"


# Archive and lineage (REQ-009) -------------------------------------------------

SIDECARS = (("owner.json", None), ("baseline.json", "baseline"), ("evidence.json", "evidence-ledger"),
            ("decisions.json", "decisions"))


def _run_files(root, run_id, session_bytes):
    files = {"session.json": session_bytes}
    for name, _ in SIDECARS:
        path = path_of(root, name)
        if path.is_file() and path.stat().st_size <= MAX_BYTES:
            data = path.read_bytes()
            try:
                if json.loads(data.decode("utf-8")).get("run_id") == run_id:
                    files[name] = data
            except (ValueError, UnicodeDecodeError):
                continue
    return files


def read_lineage(root):
    return read(root, "lineage.json", "lineage") or {"version": 1, "entries": []}


def archive(root, reason=None):
    """Archive a terminal checkpoint exactly once. Return its key, or None when no terminal checkpoint exists.

    Order: a temporary folder with a manifest, the rename, then the lineage entry. The caller writes the
    successor checkpoint after this call returns. A repeat with the same key checks equality and changes nothing.
    """
    session = path_of(root, "session.json")
    if not session.is_file():
        return None
    data = session.read_bytes()
    try:
        state = json.loads(data.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise Gap("session.json is not valid; restore it before a new run starts") from None
    if state.get("status") not in {"completed", "aborted"}:
        return None
    key = f"{state['run_id']}-{_sha(data)[:16]}"
    final = migration_safe_path(root, f"{ARCHIVE}/{key}")
    files = _run_files(root, state["run_id"], data)
    manifest = {"version": 1, "run_id": state["run_id"], "key": key,
                "files": {name: _sha(content) for name, content in sorted(files.items())}}
    if final.is_dir():
        verify(root, key)
    else:
        temporary = final.with_name(key + ".tmp")
        if temporary.exists():
            shutil.rmtree(temporary)
        temporary.mkdir(parents=True)
        for name, content in files.items():
            atomic_write(temporary / name, content)
        schema_check("archive", manifest)
        atomic_write(temporary / "MANIFEST.json", _dump(manifest))
        os.replace(temporary, final)
    lineage = read_lineage(root)
    if not any(entry["key"] == key for entry in lineage["entries"]):
        lineage["entries"].append({"run_id": state["run_id"], "key": key, "reason": reason or state["status"],
                                   "gap": "baseline.json" not in files})
        write(root, "lineage.json", "lineage", lineage)
    return key


def verify(root, key):
    """The manifest of an archive and the digests of its files. Raise Gap when one differs."""
    folder = migration_safe_path(root, f"{ARCHIVE}/{key}")
    try:
        manifest = json.loads((folder / "MANIFEST.json").read_bytes().decode("utf-8"))
        schema_check("archive", manifest)
        for name, digest in manifest["files"].items():
            if _sha((folder / name).read_bytes()) != digest:
                raise Gap(f"the archive {key} differs from its manifest in {name}; it is left intact")
    except (OSError, ValueError, KeyError) as error:
        if isinstance(error, Gap):
            raise
        raise Gap(f"the archive {key} cannot be verified ({error}); it is left intact") from None
    return manifest


def read_archived(root, key, name):
    folder = migration_safe_path(root, f"{ARCHIVE}/{key}")
    verify(root, key)
    path = folder / name
    return json.loads(path.read_bytes().decode("utf-8")) if path.is_file() else None


# Classification of prior work (REQ-010) ------------------------------------------

def classify(paths, scope_patterns, archived, snapshot_now, scope_match):
    """Reusable, impacted, pending or unrelated for each changed path. Read-only.

    `archived` maps a path to the digest that an archived review or verification recorded, and to the
    criteria that map to it (when known). Missing data gives pending.
    """
    rows = {"reusable": [], "impacted": [], "pending": [], "unrelated": []}
    for name in sorted(paths):
        if not scope_match(scope_patterns, name):
            rows["unrelated"].append(name)
            continue
        record = archived.get(name)
        if record is None:
            rows["pending"].append(name)
        elif snapshot_now.get(name) == record["digest"] and not record.get("changed_criteria"):
            rows["reusable"].append(name)
        elif record.get("changed_criteria"):
            rows["impacted"].append(name)
        else:
            rows["pending"].append(name)
    return rows
