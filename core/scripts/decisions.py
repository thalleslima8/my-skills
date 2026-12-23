"""Register of human decisions while specialists run (spec 005; REQ-019 to REQ-022, REQ-024).

An append-only event log in `.ai-dev-state/decisions.json`. A decision has one state at a time, folded from its
events. Transitions only go forward; an illegal one is refused and recorded. No transcript is stored: a decision
holds the digest of its text and an excerpt of at most 1000 characters after the redaction of secrets.
Pure of the run lock: `workflow.py` holds it when it calls a writer.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import continuity
import flowpolicy

EXCERPT = 1000
LIMIT_EVENTS = 5000
CLASSES = ("urgent", "deferrable", "irrelevant")
# State changes. `classified` and `refused` are records that change no state.
GRAPH = {
    None: {"received", "late"},
    "received": {"bound", "rejected", "superseded"},
    "bound": {"delivered", "undeliverable", "superseded", "waived", "applied"},
    "delivered": {"acknowledged", "undeliverable", "superseded", "waived", "applied"},
    "acknowledged": {"applied", "superseded", "waived"},
    "undeliverable": {"delivered", "superseded", "waived"},
}
OPEN = {"received", "bound", "delivered", "acknowledged", "undeliverable"}
TYPED_ONLY = {"waived"}


class Refused(continuity.Gap):
    """An illegal transition or an input that is not accepted. The register records it."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def decision_id(session_id, prompt_id, text):
    return digest(f"{session_id}\n{prompt_id}\n{digest(text)}")


def load(root, run_id):
    return continuity.read(root, "decisions.json", "decisions", run_id) or {
        "version": 1, "run_id": run_id, "events": []}


def save(root, register):
    if len(register["events"]) > LIMIT_EVENTS:
        raise Refused("the decision register is full; stop the run and start a new one")
    continuity.write(root, "decisions.json", "decisions", register)


def events_of(register, did):
    return [e for e in register["events"] if e["decision"] == did]


def state_of(register, did):
    state = None
    for event in events_of(register, did):
        if event["event"] not in {"classified", "refused"}:
            state = event["event"]
    return state


def info_of(register, did):
    """The class, the roles it applies to and whether it is mandatory, from the latest records."""
    value = {"class": "deferrable", "mandatory": True, "targets": [], "digest": "", "excerpt": "", "baseline": ""}
    for event in events_of(register, did):
        for key in ("class", "mandatory", "targets", "digest", "excerpt", "baseline"):
            if key in event:
                value[key] = event[key]
    return value


def find(register, prefix):
    """The decision id that starts with `prefix` (at least 8 characters), or None."""
    if len(prefix or "") < 8:
        return None
    found = {e["decision"] for e in register["events"] if e["decision"].startswith(prefix)}
    return found.pop() if len(found) == 1 else None


def _append(register, did, event, **fields):
    row = {"seq": len(register["events"]) + 1, "at": _now(), "decision": did, "event": event, **fields}
    register["events"].append(row)
    return row


def transition(root, run_id, did, event, *, source="engine", **fields):
    """Record one state change. An illegal one is refused, recorded as `refused` and raised."""
    register = load(root, run_id)
    state = state_of(register, did)
    if (event in TYPED_ONLY or (event == "applied" and state != "acknowledged")) and source != "typed":
        reason = f"{event} needs a typed command"
    elif event not in GRAPH.get(state, set()):
        reason = f"{event} is not allowed after {state or 'nothing'}"
    else:
        _append(register, did, event, source=source, **fields)
        save(root, register)
        return register
    _append(register, did, "refused", source=source, attempted=event, reason=reason)
    save(root, register)
    raise Refused(reason)


def refuse(root, run_id, did, attempted, reason):
    """Record a refused act that changes no state, then raise."""
    register = load(root, run_id)
    _append(register, did, "refused", source="engine", attempted=attempted, reason=reason)
    save(root, register)
    raise Refused(reason)


def capture(root, run_id, *, session_id, prompt_id, text, source, baseline, targets, closed=False):
    """Record a human answer once. A repeat of the same answer changes nothing. Return (id, new)."""
    did = decision_id(session_id, prompt_id, text)
    register = load(root, run_id)
    if events_of(register, did):
        return did, False
    excerpt = flowpolicy.redact_secrets(text or "")[0][:EXCERPT]
    base = {"source": source, "session": session_id, "digest": digest(text), "excerpt": excerpt,
            "baseline": baseline or "", "targets": sorted(set(targets)), "class": "deferrable", "mandatory": True}
    _append(register, did, "late" if closed else "received", **base)
    if not closed:
        _append(register, did, "bound", source="engine")
    save(root, register)
    return did, True


def classify(root, run_id, did, cls, *, source):
    """Set the class. Only a typed command makes a mandatory decision irrelevant (REQ-019)."""
    if cls not in CLASSES:
        raise Refused("the class is urgent, deferrable or irrelevant")
    register = load(root, run_id)
    state = state_of(register, did)
    if state not in OPEN:
        raise Refused(f"the decision is {state or 'unknown'}; it cannot be classified")
    if cls == "irrelevant" and source != "typed" and info_of(register, did)["mandatory"]:
        _append(register, did, "refused", source=source, attempted="classified",
                reason="irrelevant for a mandatory decision needs a typed command")
        save(root, register)
        raise Refused("irrelevant for a mandatory decision needs a typed command")
    _append(register, did, "classified", source=source, **{"class": cls})
    save(root, register)


def pending(register, role=None):
    """Mandatory decisions that still apply: open and not irrelevant."""
    rows = []
    for did in dict.fromkeys(e["decision"] for e in register["events"]):
        info = info_of(register, did)
        if state_of(register, did) in OPEN and info["mandatory"] and info["class"] != "irrelevant" and (
                role is None or role in info["targets"]):
            rows.append((did, info))
    return rows


def urgent(register, role):
    """Urgent decisions that freeze the role: open and not yet acknowledged."""
    return [did for did, info in pending(register, role)
            if info["class"] == "urgent" and state_of(register, did) != "acknowledged"]


def deliverable(register, role):
    """Deferrable decisions that a launch brief of this role shall carry."""
    return [(did, info) for did, info in pending(register, role)
            if info["class"] == "deferrable" and state_of(register, did) in {"bound", "undeliverable", "delivered"}]


def summary(register):
    rows = []
    for did in dict.fromkeys(e["decision"] for e in register["events"]):
        info = info_of(register, did)
        rows.append({"id": did[:12], "state": state_of(register, did), "class": info["class"],
                     "mandatory": info["mandatory"], "targets": info["targets"]})
    return rows
