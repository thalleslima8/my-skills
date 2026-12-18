"""Claude Code facts about report delivery. The core receives neutral values only.

Sources, each written by the harness: the result of the launch tool, the permission mode of
a hook event, and the structured origin of a message in the main session transcript. Message
text is never read as a confirmation. The transcript format is not a stable interface: an
entry that does not match confirms nothing.
"""
from __future__ import annotations

import json
from pathlib import Path

LAUNCH_TOOLS = ("Agent", "Task")
HANDBACK_TOOL = "SubagentHandback"
# Modes in which a probe saw no handback: the stop message is the report.
STOP_REPORT_MODES = {"default", "acceptEdits", "dontAsk", "plan"}


def stop_is_report(permission_mode):
    return permission_mode in STOP_REPORT_MODES


def launch_result(response):
    """What the launch tool result says. `receipt` is set for a completed, delivered handback."""
    if not isinstance(response, dict):
        return None
    result = {"agent_id": response.get("agentId"), "rejected": None, "receipt": None}
    outcome = response.get("handback")
    if outcome in ("withheld", "flagged"):
        result["rejected"] = f"the harness reports the handback as {outcome}"
    elif outcome == "send" and response.get("status") == "completed":
        report = response.get("handbackReport")
        call = report.get("toolUseId") if isinstance(report, dict) else None
        if call:
            result["receipt"] = {"agent_id": response.get("agentId"), "call_id": call, "warned": False}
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
                              "warned": bool(origin.get("flagged") or origin.get("handbackNote"))})
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return found
