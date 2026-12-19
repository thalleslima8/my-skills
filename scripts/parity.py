#!/usr/bin/env python3
"""Validate the E12 parity data and its review verdicts, and render docs/v2/parity.md."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evals/parity/obligations.txt"
REVIEW = "evals/parity/review.txt"
OUTPUT = ROOT / "docs/v2/parity.md"
# Copies of architect.md under the old name; tests/v2/test_naming.py keeps them equal.
DEPRECATED_ALIASES = {"plugins/workflow/agents/arquiteto.md", "plugins/workflow/commands/arquiteto.md"}
STATUSES = ("missing", "partial", "equivalent-unverified", "verified", "scope-change-approved")
ENFORCEMENT = ("code", "prompt", "none")
FIELDS = ("id", "source", "anchor", "obligation", "destination", "enforcement", "evaluation", "status",
          "native")
NATIVE = ("yes", "no")
REVIEW_FIELDS = ("id", "verdict", "native", "reviewer", "legacy_evidence", "v2_evidence", "note")
VERDICTS = (("gap",) + tuple("confirmed-" + s for s in STATUSES)
            + tuple("status-corrected:" + s for s in STATUSES))
CITATION_CORRECTED = "citation corrected"


def load(data=DATA):
    aliases, rows = {}, []
    for line in data.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            alias, path = line.split(" ", 1)
            aliases[alias] = path
            continue
        parts = line.split("|")
        if len(parts) != len(FIELDS):
            raise ValueError("wrong field count: " + line)
        row = dict(zip(FIELDS, parts))
        row["source"] = aliases[row["source"]]
        rows.append(row)
    return rows


def load_review(path=ROOT / REVIEW):
    verdicts = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) != len(REVIEW_FIELDS):
            raise ValueError("wrong review field count: " + line)
        verdicts.append(dict(zip(REVIEW_FIELDS, parts)))
    return verdicts


def statuses_for(verdict):
    """Return the matrix statuses that a review verdict allows."""
    if verdict["verdict"] == "gap":
        corrected = verdict["note"].startswith(CITATION_CORRECTED)
        return ("missing", "partial") if corrected else ("missing",)
    return (verdict["verdict"].split(":", 1)[1] if ":" in verdict["verdict"]
            else verdict["verdict"].removeprefix("confirmed-"),)


def review_errors(rows, verdicts):
    found = [f"duplicate verdict: {k}" for k, n in Counter(v["id"] for v in verdicts).items() if n > 1]
    by_id = {v["id"]: v for v in verdicts}
    row_ids = {r["id"] for r in rows}
    found += [f"{v['id']}: verdict for an unknown obligation" for v in verdicts if v["id"] not in row_ids]
    for row in rows:
        verdict = by_id.get(row["id"])
        if verdict is None:
            found.append(f"{row['id']}: no independent verdict in {REVIEW}")
            continue
        problems = []
        if verdict["verdict"] not in VERDICTS:
            problems.append("unknown verdict")
        elif row["status"] not in statuses_for(verdict):
            problems.append(f"status {row['status']} does not match verdict {verdict['verdict']}")
        if verdict["native"] != row["native"]:
            problems.append("native marker does not match the verdict")
        if not verdict["reviewer"].startswith("R") or not verdict["reviewer"][1:].isdigit():
            problems.append("verdict has no reviewer slice")
        if not verdict["legacy_evidence"] or not verdict["v2_evidence"]:
            problems.append("verdict has no evidence")
        found += [f"{row['id']}: {text}" for text in problems]
    return found


def evaluation_exists(name, root=ROOT):
    module, _, method = name.split(".")
    path = root / "tests/v2" / (module + ".py")
    return path.is_file() and f"def {method}(" in path.read_text(encoding="utf-8")


def errors(rows, root=ROOT):
    found = [f"duplicate id: {k}" for k, n in Counter(r["id"] for r in rows).items() if n > 1]
    for row in rows:
        problems = []
        source = root / row["source"]
        if not source.is_file() or row["anchor"] not in source.read_text(encoding="utf-8"):
            problems.append("anchor not found in the legacy source")
        if row["destination"] != "-" and not (root / row["destination"]).is_file():
            problems.append("destination does not exist")
        if row["status"] not in STATUSES or row["enforcement"] not in ENFORCEMENT:
            problems.append("unknown status or enforcement")
        if row["evaluation"] != "-" and not evaluation_exists(row["evaluation"], root):
            problems.append("evaluation does not exist")
        if row["status"] == "missing" and (row["enforcement"], row["evaluation"]) != ("none", "-"):
            problems.append("a missing obligation has no enforcement or evaluation")
        if row["status"] != "missing" and row["destination"] == "-":
            problems.append("a covered obligation needs a destination")
        if row["status"] == "verified" and (row["enforcement"] != "code" or row["evaluation"] == "-"):
            problems.append("verified needs code enforcement and an evaluation")
        if row["native"] not in NATIVE:
            problems.append("unknown native marker")
        if row["status"] == "verified" and row["native"] == "yes":
            problems.append("a native-required obligation cannot be verified without native evidence")
        found += [f"{row['id']}: {text}" for text in problems]
    found += review_errors(rows, load_review(root / REVIEW))
    legacy = {p.relative_to(root).as_posix() for p in (root / "plugins").rglob("*.md")
              if p.name == "SKILL.md" or p.parent.name in {"agents", "commands"}}
    found += [f"legacy source without obligations: {p}"
              for p in sorted(legacy - DEPRECATED_ALIASES - {r["source"] for r in rows})]
    return found


def counts(rows):
    found = Counter({s: 0 for s in STATUSES})
    found.update(r["status"] for r in rows)
    found["total"] = len(rows)
    found["native-required"] = sum(r["native"] == "yes" for r in rows)
    found["no-evaluation"] = sum(r["evaluation"] == "-" for r in rows)
    return found


def render(rows):
    found = counts(rows)
    lines = [
        "# E12 functional parity matrix", "",
        "Generated by `python scripts/parity.py render` from `evals/parity/obligations.txt`.",
        "Do not edit this file.", "",
        f"{len(rows)} obligations. " + ", ".join(f"{s}: {found[s]}" for s in STATUSES)
        + f". Native-required: {found['native-required']}.", "",
        "Status meaning: `missing` has no v2 equivalent, or the review found a gap in the",
        "named destination. `partial` covers part of the obligation. `equivalent-unverified`",
        "covers it, without native evidence. `verified` needs native evidence and no row has",
        "it. An evaluation named here tests a v2 contract or code, not model behavior. Scope",
        "changes need maintainer approval.", "",
        "Native `yes` marks an obligation that needs a real model, a native session or the",
        "native harness boundary. It goes to step 4 (native validation) and cannot be",
        "`verified` without native evidence. Each row has one independent review verdict in",
        "`evals/parity/review.txt`; `scripts/parity.py check` refuses a status that differs",
        "from its verdict.", "",
        "| ID | Legacy source (anchor) | Obligation | V2 destination | Enforcement | Evaluation | Status | Native |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        anchor = r["anchor"].replace("`", "'")
        lines.append(f"| {r['id']} | `{r['source']}` — “{anchor}” | {r['obligation']} | "
                     f"{r['destination']} | {r['enforcement']} | {r['evaluation']} | {r['status']} | "
                     f"{r['native']} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "render"])
    command = parser.parse_args(argv).command
    rows = load()
    found = errors(rows)
    if command == "check" and not found and OUTPUT.read_text(encoding="utf-8") != render(rows):
        found = ["docs/v2/parity.md is stale; run render"]
    if found:
        print("\n".join(found))
        return 1
    if command == "render":
        OUTPUT.write_text(render(rows), encoding="utf-8", newline="\n")
    print(dict(Counter(r["status"] for r in rows)), len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
