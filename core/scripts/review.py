"""Review evidence of the final candidate of a full specification (spec 004).

Pure functions: no file or lock is used here. `workflow.py` owns the ledger file, the locks and the gates.
A record binds identifiers and digests. It never holds report text.
"""
from __future__ import annotations

import hashlib
import json
import re

import specs

ROLES = ("analyst", "architect")
PHASES = ("spec-review", "approval")  # where a report of the final candidate is recorded
IDENTIFIED = ("requirements", "acceptance")
BLOCK_KEY = "spec_review"
SHAPE_HELP = ('a json block {"spec_review": {"mode": "full"}} or {"spec_review": {"mode": "delta", "base": '
              '"<baseline digest of an earlier review>", "covered": ["REQ-001", "AC-001"]}} next to the assessment')


class Gap(ValueError):
    """The review evidence is missing or not valid. The message says what is missing."""


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def record_id(record):
    return _sha({k: v for k, v in record.items() if k != "id"})


def shape(text):
    """The comparable form of a baseline: a digest for each identifier and for each other part."""
    parts = specs.sections(text)
    parsed = specs.parse(text)
    other = {}
    for name in specs.BASELINE:
        body = parts.get(name)
        if body is None:
            continue
        if name == "requirements":
            body = "\n".join(line for line in body.split("\n") if line.strip() and not line.startswith("- REQ-"))
        elif name == "acceptance":
            lines, inside = [], False
            for line in body.split("\n"):
                inside = inside or bool(specs.ACCEPTANCE.match(line))
                if not inside and line.strip():
                    lines.append(line)
            body = "\n".join(lines)
        other[name] = _sha(" ".join(body.split()))
    ids = {}
    for name, row in parsed["requirements"].items():
        ids[name] = {"level": row["level"], "sha": _sha(["requirement", row["level"], " ".join(row["text"].split())]),
                     "section": "requirements", "refs": []}
    for name, row in parsed["acceptance"].items():
        ids[name] = {"level": row["level"],
                     "sha": _sha(["acceptance", row["level"], sorted(row["requirements"]), " ".join(row["text"].split())]),
                     "section": "acceptance", "refs": sorted(row["requirements"])}
    return {"other": other, "ids": ids}


def _changed(old, new):
    return sorted(name for name in new["ids"] if old["ids"][name]["sha"] != new["ids"][name]["sha"])


def closure(base, origin, target):
    """The identifiers that a delta review shall cover. Raise Gap when only a full review is allowed."""
    if base["other"] != target["other"]:
        raise Gap("a part outside the requirements and the acceptance criteria changed")
    for earlier in (base, origin):
        if set(earlier["ids"]) != set(target["ids"]):
            raise Gap("an identifier was added or removed")
        for name, row in earlier["ids"].items():
            if row["level"] == "MUST" and target["ids"][name]["level"] != "MUST":
                raise Gap(f"{name} is a MUST that was weakened")
    changed = _changed(base, target)
    if not changed:
        raise Gap("the base and the target have the same content")
    if len(_changed(origin, target)) * 2 > len(target["ids"]):
        raise Gap("more than half of the identifiers changed since the last full review")
    ids = target["ids"]
    found = set(changed)
    for name in changed:
        if ids[name]["section"] == "acceptance":
            found |= set(ids[name]["refs"])
        else:
            found |= {other for other, row in ids.items()
                      if row["section"] == "acceptance" and name in row["refs"]}
            found |= {other for other, row in ids.items() if row["section"] == "requirements"}
    return sorted(found)


def make(*, spec_id, role, digest, run, brief, policy, agent, outcome, text, mode="full", base=None, origin=None,
         covered=()):
    return {"spec_id": spec_id, "role": role, "digest": digest, "run": run, "brief": brief, "policy": policy,
            "agent_id": agent, "outcome": outcome, "kind": mode, "base": base, "origin": origin,
            "covered": sorted(covered), "shape": shape(text)}


def valid(record):
    return isinstance(record, dict) and record.get("id") == record_id(record)


def coverage(records, spec_id, digest):
    """What the ledger still lacks for this candidate. An empty list means that both roles reviewed it."""
    found, need = {}, []
    for record in records:
        if valid(record) and record.get("spec_id") == spec_id and record.get("digest") == digest:
            found[record["role"]] = record
    for role in ROLES:
        if role not in found:
            need.append(f"the {role} has no review of the digest {digest[:12]}")
    if need:
        return need
    one, two = found["analyst"], found["architect"]
    for key in ("run", "brief", "policy"):
        if one[key] != two[key]:
            need.append(f"the two reviews have different {key} digests; review again in one run")
    if one["agent_id"] == two["agent_id"]:
        need.append("the two reviews come from one agent")
    return need


def requested(message_blocks):
    """The review mode that a report asks for: ("full",) or ("delta", base, covered). None when it is not valid."""
    for value in message_blocks:
        body = value.get(BLOCK_KEY)
        if body is None:
            continue
        if not isinstance(body, dict):
            return None
        if body.get("mode") == "full":
            return ("full",)
        base, covered = body.get("base"), body.get("covered")
        if (body.get("mode") == "delta" and isinstance(base, str) and len(base) >= 12 and isinstance(covered, list)
                and all(isinstance(c, str) and re.fullmatch(r"(REQ|AC)-[0-9]+", c) for c in covered)):
            return ("delta", base, covered)
        return None
    return ("full",)


def delta_base(records, spec_id, role, prefix, digest):
    """The base and the origin records of a delta review, or a Gap that requires a full review."""
    def of(role_name, name):  # the last record, as `coverage` reads it
        return next((r for r in reversed(records) if valid(r) and r["spec_id"] == spec_id
                     and r["role"] == role_name and r["digest"] == name), None)
    names = {r["digest"] for r in records if valid(r) and r["spec_id"] == spec_id and r["digest"].startswith(prefix)}
    if len(names) != 1:
        raise Gap("the base digest names no review of this specification, so a full review is needed")
    name = names.pop()
    if name == digest:
        raise Gap("the base and the target are the same digest")
    if any(of(r, name) is None for r in ROLES) or coverage(records, spec_id, name):
        raise Gap("the base was not reviewed by both roles in one run with one brief, so a full review is needed")
    base = of(role, name)
    origin = base if base["kind"] == "full" else of(role, base["origin"])
    if origin is None:
        raise Gap("the last full review of the chain is missing, so a full review is needed")
    return base, origin
