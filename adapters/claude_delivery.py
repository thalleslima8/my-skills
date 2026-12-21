"""Claude Code facts about report delivery. The core receives neutral values only.

Sources, each written by the harness: the result of the launch tool, the permission mode of
a hook event, and the structured origin of a message in the main session transcript. Message
text is never read as a confirmation. The transcript format is not a stable interface: an
entry that does not match confirms nothing.

Each source also carries the text that the caller received. The reader gives the core a
`matches` test: is that text the report that the core holds?
"""
from __future__ import annotations

import json
from pathlib import Path

LAUNCH_TOOLS = ("Agent", "Task")
HANDBACK_TOOL = "SubagentHandback"
# Modes in which a probe saw no handback: the stop message is the report.
STOP_REPORT_MODES = {"default", "acceptEdits", "dontAsk", "plan"}
# A block that the harness puts before a report that it neutralized.
HARNESS_NOTE = "[harness:"


def _neutralizes(text, at):
    """True when the backslash at `at` is one that the harness inserts: `<\\tag`, `<\\/tag`, `Human\\:`."""
    after = text[at + 1:at + 2]
    if text[:at].endswith("<"):
        return after == "/" or after.isalpha()
    return after == ":" and text[:at].endswith("Human")


def same_text(sent, delivered):
    """True when `delivered` is `sent`, with nothing changed except harness neutralization.

    Probes saw only inserted backslashes. A removed, replaced, added or cut character is a
    different report.
    """
    if not isinstance(delivered, str):
        return False
    position = 0
    for at, char in enumerate(delivered):
        if position < len(sent) and char == sent[position]:
            position += 1
        elif not (char == "\\" and _neutralizes(delivered, at)):
            return False
    return position == len(sent)


def _handback_match(delivered):
    return lambda sent: same_text(sent, delivered)


def _final_match(content):
    """The stop message has no outer white space; the content of the launch result can have it."""
    blocks = [b.get("text") if isinstance(b, dict) else None for b in content] if isinstance(content, list) else []
    if len(blocks) > 1 and str(blocks[0]).startswith(HARNESS_NOTE):
        blocks = blocks[1:]
    delivered = "".join(blocks).strip() if blocks and all(isinstance(b, str) for b in blocks) else None
    return lambda sent: same_text(sent.strip(), delivered)


def stop_is_report(permission_mode):
    return permission_mode in STOP_REPORT_MODES


def launch_result(response):
    """What the launch tool result says. `receipt` is set for a completed, delivered handback.

    `final` is set for a completed launch without handback: its content is what the caller got.
    """
    if not isinstance(response, dict):
        return None
    result = {"agent_id": response.get("agentId"), "rejected": None, "receipt": None, "final": None}
    outcome = response.get("handback")
    if outcome in ("withheld", "flagged"):
        result["rejected"] = f"the harness reports the handback as {outcome}"
    elif outcome == "send" and response.get("status") == "completed":
        report = response.get("handbackReport")
        call = report.get("toolUseId") if isinstance(report, dict) else None
        if call:
            result["receipt"] = {"agent_id": response.get("agentId"), "call_id": call,
                                 "warned": bool(report.get("warning")),
                                 "matches": _handback_match(report.get("text"))}
    elif outcome is None and response.get("status") == "completed":
        result["final"] = _final_match(response.get("content"))
    return result


def receipts(path):
    """Delivery records of the main transcript: one for each handback that reached the caller."""
    path = Path(path)
    if not path.is_file():
        return []
    found = []
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if '"handback"' not in line:
                continue
            try:
                entry = json.loads(line)
                if entry.get("isSidechain"):
                    continue
                if entry.get("type") == "user":
                    origin = entry.get("origin")
                elif entry.get("type") == "attachment":
                    origin = entry["attachment"].get("origin")
                else:
                    continue
                if not (origin and origin.get("kind") == "peer" and origin.get("handback") is True):
                    continue
                found.append({"agent_id": str(origin["senderTaskId"]), "call_id": str(origin["handbackToolUseId"]),
                              "warned": bool(origin.get("flagged") or origin.get("handbackNote")),
                              "matches": _handback_match(origin.get("handbackReportText"))})
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return found
