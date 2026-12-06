#!/usr/bin/env python3
"""Detect unapproved changes to the legacy (v1) surface.

`check` compares the legacy files with the committed lock. `approve` rewrites
the lock for an intended maintenance change and records the reason. The lock
diff makes the change visible to the human reviewer; it does not authenticate
the approver.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

LOCK = "evals/baseline/legacy-lock.json"
PATHS = ("plugins", ".claude-plugin", "scripts/usage-report.ps1")


def legacy_files(root):
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard", "--", *PATHS], check=True, capture_output=True).stdout
    result = {}
    for name in sorted(set(listed.decode("utf-8").split("\0")) - {""}):
        path = root / name
        if "__pycache__" in name.split("/") or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" not in data:
            data = data.replace(b"\r\n", b"\n")
        result[name] = hashlib.sha256(data).hexdigest()
    return result


def differences(expected, actual):
    return ([f"added: {p}" for p in sorted(actual.keys() - expected.keys())]
            + [f"removed: {p}" for p in sorted(expected.keys() - actual.keys())]
            + [f"modified: {p}" for p in sorted(expected.keys() & actual.keys())
               if expected[p] != actual[p]])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "approve"])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--reason")
    parser.add_argument("--approved-by")
    args = parser.parse_args(argv)
    lock = args.root / LOCK
    doc = json.loads(lock.read_text(encoding="utf-8"))
    changed = differences(doc["files"], legacy_files(args.root))
    if args.command == "check":
        if changed:
            print("Unapproved legacy changes:\n  " + "\n  ".join(changed), file=sys.stderr)
            print("For intended maintenance, see docs/v2/legacy-maintenance.md.", file=sys.stderr)
            return 1
        print(f"legacy surface matches the lock ({len(doc['files'])} files)")
        return 0
    if not (args.reason or "").strip() or not (args.approved_by or "").strip():
        parser.error("approve requires --reason and --approved-by")
    if not changed:
        print("nothing to approve")
        return 0
    doc["approvals"].append({"approved_by": args.approved_by, "reason": args.reason,
                             "changes": changed})
    doc["files"] = legacy_files(args.root)
    lock.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
