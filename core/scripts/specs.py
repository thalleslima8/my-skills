"""Parse and check a specification folder: IDs, EARS shape, Gherkin coverage, lifecycle.

The checks are structural. An agent judges meaning, atomicity, ambiguity and testability.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

from runtime import atomic_write, migration_safe_path

LIFECYCLE = ("Draft", "Refining", "Approved", "Implementing", "Validating", "Completed")
TRANSITIONS = {
    "Draft": {"Refining"},
    "Refining": {"Approved", "Draft"},
    "Approved": {"Implementing", "Refining"},
    "Implementing": {"Validating", "Refining"},
    "Validating": {"Completed", "Implementing", "Refining"},
    "Completed": {"Refining"},
}
SPEC_ID = re.compile(r"[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*")
FULL_FILES = ("spec.md", "decisions.md", "plan.md", "tasks.md", "evidence.md")
# The approved baseline is these sections of spec.md. Status, approval notes, plan,
# checklist and evidence can change without a new approval.
BASELINE = ("context", "objectives", "scope", "scope paths", "requirements",
            "business rules", "acceptance", "constraints")
REQUIRED = {"full": ("context", "objectives", "scope", "requirements", "business rules",
                     "acceptance", "dependencies", "constraints", "scope paths",
                     "open questions", "approval"),
            "reduced": ("objectives", "scope", "requirements", "acceptance", "scope paths",
                        "open questions")}
REQUIREMENT = re.compile(r"^- (REQ-[0-9]{3,}) \[(MUST|SHOULD|MAY)\]: (.+)$")
ACCEPTANCE = re.compile(r"^(?:### |- )(AC-[0-9]{2,}) \[(MUST|SHOULD|MAY)\] \(([^)]*)\)(?::\s*(.*))?$")
VERB = re.compile(r"\b(shall|deve|devem)\b", re.I)
EARS_IF = re.compile(r"^(if|se)\b", re.I)
EARS_THEN = re.compile(r"\b(then|então)\b", re.I)
EARS_START = re.compile(r"^(the|when|while|if|where|o|a|os|as|quando|enquanto|se|onde)\b", re.I)
NO_QUESTION = re.compile(r"(?i)^(none|nenhuma)\b\s*([.:;(]|$)")
GHERKIN = ((r"\b(given|dado|dada)\b", "Given"), (r"\b(when|quando)\b", "When"), (r"\b(then|então)\b", "Then"))


def spec_dir(root, spec_id):
    if not isinstance(spec_id, str) or not SPEC_ID.fullmatch(spec_id):
        raise ValueError("a specification ID has the form 001-short-name")
    return migration_safe_path(root, "specs/" + spec_id)


def read_spec(root, spec_id):
    spec_dir(root, spec_id)
    path = migration_safe_path(root, f"specs/{spec_id}/spec.md")
    if not path.is_file():
        raise ValueError(f"specs/{spec_id}/spec.md does not exist")
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def sections(text):
    """Map each lower-case level-2 heading to its body."""
    found, name = {}, None
    fenced = False
    for line in text.split("\n"):
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            name = line[3:].strip().lower()
            if name in found:
                raise ValueError("duplicate section: " + name)
            found[name] = []
        elif name is not None:
            found[name].append(line)
    return {k: "\n".join(v).strip() for k, v in found.items()}


def field(text, name):
    match = re.search(rf"(?m)^{name}: *(.*?) *$", text.split("\n## ")[0])
    return match[1] if match else None


def bullets(body):
    return [line[2:].strip().strip("`") for line in body.split("\n") if line.startswith("- ")]


def parse(text):
    """Return the parsed specification. Structural problems go to `errors`."""
    errors = []
    parts = sections(text)
    kind = (field(text, "Kind") or "").lower()
    if kind not in REQUIRED:
        errors.append("the header needs 'Kind: full' or 'Kind: reduced'")
        kind = "full"
    status = field(text, "Status")
    if status not in LIFECYCLE:
        errors.append("the header needs a 'Status:' line with one of: " + ", ".join(LIFECYCLE))
    errors += ["missing section: " + name for name in REQUIRED[kind] if name not in parts]

    requirements = {}
    for line in parts.get("requirements", "").split("\n"):
        if not line.startswith("- "):
            continue
        match = REQUIREMENT.match(line)
        if not match:
            errors.append("a requirement line has the form '- REQ-001 [MUST]: ...': " + line)
            continue
        name, level, sentence = match.groups()
        if name in requirements:
            errors.append("duplicate requirement ID: " + name)
        requirements[name] = {"level": level, "text": sentence}
        if not EARS_START.match(sentence) or not VERB.search(sentence):
            errors.append(f"{name} is not in an EARS form (The/When/While/If-then/Where ... shall ...)")
        elif EARS_IF.match(sentence) and not EARS_THEN.search(sentence):
            errors.append(f"{name}: an unwanted-behaviour requirement needs 'then'")

    acceptance, current = {}, None
    for line in parts.get("acceptance", "").split("\n"):
        match = ACCEPTANCE.match(line)
        if match:
            name, level, refs, inline = match.groups()
            if name in acceptance:
                errors.append("duplicate acceptance ID: " + name)
            current = acceptance[name] = {
                "level": level, "text": (inline or "").strip(),
                "requirements": [r.strip() for r in refs.split(",") if r.strip()]}
        elif current is not None and line.strip() and not line.startswith("```"):
            current["text"] += ("\n" if current["text"] else "") + line.strip()
        elif line.startswith(("- AC", "### AC")):
            errors.append("an acceptance line has the form 'AC-01 [MUST] (REQ-001)': " + line)
    covered = set()
    for name, row in acceptance.items():
        if not row["requirements"]:
            errors.append(f"{name} names no requirement")
        for ref in row["requirements"]:
            if ref not in requirements:
                errors.append(f"{name} names an unknown requirement: {ref}")
            if row["level"] == "MUST":
                covered.add(ref)
        for pattern, word in GHERKIN:
            if not re.search(pattern, row["text"], re.I):
                errors.append(f"{name} has no {word} step")
    errors += [f"{name} [MUST] has no mandatory acceptance criterion"
               for name, row in requirements.items() if row["level"] == "MUST" and name not in covered]
    if not requirements:
        errors.append("there is no requirement")
    if not any(row["level"] == "MUST" for row in acceptance.values()):
        errors.append("there is no mandatory acceptance criterion")

    paths = bullets(parts.get("scope paths", ""))
    for path in paths:
        pieces = path.split("/")
        if (not path or path.startswith(("/", "~")) or "\\" in path or ":" in path
                or ".." in pieces or pieces[0] in {"", ".", "*", "**"}):
            errors.append("a scope path is a relative path or pattern below a named top folder or file: " + path)
    if not paths:
        errors.append("there is no scope path")
    questions = [q for q in bullets(parts.get("open questions", "")) if not NO_QUESTION.match(q)]
    return {"kind": kind, "status": status, "requirements": requirements, "acceptance": acceptance,
            "scope_paths": paths, "open_questions": questions, "errors": errors}


def check(root, spec_id):
    text = read_spec(root, spec_id)
    result = parse(text)
    if result["kind"] == "full":
        folder = spec_dir(root, spec_id)
        result["errors"] += [f"a full specification needs {name}" for name in FULL_FILES
                             if not (folder / name).is_file()]
    return result


def baseline_digest(text):
    """Digest of the approved scope, requirements and acceptance."""
    parts = sections(text)
    rows = []
    for name in BASELINE:
        if name in parts:
            body = "\n".join(line.rstrip() for line in parts[name].split("\n") if line.strip())
            rows.append(f"## {name}\n{body}")
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def set_status(root, spec_id, new, *, expected=None):
    """Move the lifecycle state. A stale `expected` state or a skipped step is refused."""
    text = read_spec(root, spec_id)
    old = field(text, "Status")
    if expected is not None and old != expected:
        raise ValueError(f"stale write: the status is {old}, not {expected}")
    if old == new:
        return old
    if old not in TRANSITIONS or new not in TRANSITIONS[old]:
        raise ValueError(f"lifecycle does not allow {old} -> {new}")
    updated = re.sub(r"(?m)^Status:.*$", "Status: " + new, text, count=1)
    path = migration_safe_path(root, f"specs/{spec_id}/spec.md")
    if path.read_bytes().decode("utf-8").replace("\r\n", "\n") != text:
        raise ValueError("stale write: spec.md changed")
    atomic_write(path, updated.encode(), mode=0o644)
    return new


def create(root, name, kind, templates):
    """Create specs/<next>-<name>/ from the canonical templates."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 40:
        raise ValueError("a specification name uses lower-case words joined by '-'")
    if kind not in REQUIRED:
        raise ValueError("kind is full or reduced")
    base = migration_safe_path(root, "specs")
    base.mkdir(exist_ok=True)
    numbers = [int(p.name[:3]) for p in base.iterdir() if p.is_dir() and SPEC_ID.fullmatch(p.name)]
    spec_id = f"{max(numbers, default=0) + 1:03d}-{name}"
    folder = base / spec_id
    folder.mkdir()
    for filename in (FULL_FILES if kind == "full" else ("spec.md",)):
        source = Path(templates) / kind / filename
        atomic_write(folder / filename, source.read_bytes().replace(b"\r\n", b"\n")
                     .replace(b"{{id}}", spec_id.encode()), mode=0o644)
    return spec_id
