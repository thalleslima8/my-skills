"""Identity, authorization and confirmed delivery of role reports.

A ticket stands for one launch of one role. The harness hooks give the identifiers: the
launch call, the agent, the handback call. No identifier comes from a model brief or from
report text. These functions change the state dictionary; the caller holds the state lock.

A report counts only when the launch is confirmed (the launch result named the agent) and
the delivery is confirmed (a harness record, or the stop message in a mode without handback).
The confirmation must carry the same text as the report. A provisional report never counts
(REQ-005, REQ-008).

Replacement policy: a launch of a role in a later prompt supersedes the earlier ones. Every
other launch stays relevant until it is accepted or, after a rejection, a launch made later
is accepted.
"""
from __future__ import annotations

import hashlib

REPORT_LIMIT = 200_000
# Every invocation of these roles is read by the review and delivery gates, in any phase.
REVIEW_ROLES = ("reviewer", "security")


def digest(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def tickets(state):
    return state.setdefault("tickets", [])


def by_call(state, call_id):
    return next((t for t in tickets(state) if t["call"] == call_id), None)


def by_agent(state, agent_id):
    return next((t for t in tickets(state) if agent_id and t["agent"] == agent_id), None)


def open_ticket(state, *, call_id, role, session_id, turn_id, transcript, inputs):
    if not call_id or by_call(state, call_id):
        return
    tickets(state).append({"call": call_id, "role": role, "run": state["run_id"], "phase": state["phase"],
                           "session": session_id, "turn": turn_id, "transcript": transcript, "inputs": inputs,
                           "agent": None, "launched": False, "report": None, "status": "open", "reason": ""})


def bind(state, *, agent_id, role, session_id, turn_id):
    """SubagentStart has no launch call ID: take the oldest free ticket. The launch result settles it."""
    if not agent_id or by_agent(state, agent_id):
        return
    for ticket in tickets(state):
        if (ticket["agent"] is None and ticket["role"] == role and ticket["session"] == session_id
                and ticket["turn"] == turn_id):
            ticket["agent"] = agent_id
            return


def launched(state, call_id, agent_id):
    """The launch result names the agent of this call. It corrects a binding made by order."""
    ticket = by_call(state, call_id)
    if not ticket or not agent_id:
        return None
    other = by_agent(state, agent_id)
    if other and other is not ticket:
        if other["role"] != ticket["role"]:
            return None
        other["agent"], ticket["agent"] = ticket["agent"], agent_id
        other["report"], ticket["report"] = ticket["report"], other["report"]
    elif ticket["agent"] not in (None, agent_id):
        return None
    ticket["agent"], ticket["launched"] = agent_id, True
    return ticket


def superseded(state, ticket):
    """A later turn launched the same role again. Parallel launches of one turn stay valid."""
    rows = tickets(state)
    return any(t["role"] == ticket["role"] and t["turn"] != ticket["turn"] for t in rows[rows.index(ticket) + 1:])


def handback_refusal(state, *, agent_id, role, session_id):
    """Why this handback is not permitted, or None."""
    ticket = by_agent(state, agent_id)
    if ticket is None:
        return "this agent is not a role that this run launched"
    if ticket["role"] != role:
        return "the agent type does not match the role of the launch"
    if ticket["run"] != state["run_id"] or ticket["session"] != session_id:
        return "the launch belongs to another run or session"
    if ticket["phase"] != state["phase"]:
        return f"the launch belongs to the {ticket['phase']} phase; the run is in {state['phase']}"
    if superseded(state, ticket):
        return "a later launch of the same role supersedes this one"
    return None


def _report(ticket, source, call_id, text):
    old = ticket["report"]
    if old and old["digest"] == digest(text) and old["call"] == call_id:
        return
    ticket["report"] = {"source": source, "call": call_id, "digest": digest(text),
                        "text": (text or "")[:REPORT_LIMIT + 1], "sent": False, "confirmed": False, "used": False}


def attempted(state, agent_id, call_id, text):
    ticket = by_agent(state, agent_id)
    if ticket and call_id:
        _report(ticket, "handback", call_id, text)


def sent(state, agent_id, call_id):
    ticket = by_agent(state, agent_id)
    if ticket and ticket["report"] and ticket["report"]["call"] == call_id:
        ticket["report"]["sent"] = True


def stopped(state, agent_id, message):
    """A stop message is a report only in a mode without handback, and never after a handback call."""
    ticket = by_agent(state, agent_id)
    if ticket and not (ticket["report"] and ticket["report"]["source"] == "handback"):
        _report(ticket, "stop", None, message)


def confirm(state, *, agent_id, call_id, warned, matches):
    """A harness record that the handback reached the caller. `matches` tests the text it delivered."""
    ticket = by_agent(state, agent_id)
    report = ticket and ticket["report"]
    if not report or report["used"] or report["source"] != "handback" or report["call"] != call_id:
        return
    if warned:
        reject_delivery(state, ticket, "the harness delivered the report with a warning")
    elif not matches(report["text"]):
        reject_delivery(state, ticket, "the delivered text is absent or differs from the report of the handback call")
    else:
        report["confirmed"] = True


def check_final(state, ticket, matches):
    """A foreground launch without handback: its result must carry the stop message."""
    report = ticket["report"]
    if report and report["source"] == "stop" and not report["used"] and not matches(report["text"]):
        reject_delivery(state, ticket, "the launch result delivered a text that is not the stop message")


def mark_rejected(state, ticket, reason):
    """Keep the number of launches at this time: only a later one can make up for this rejection."""
    ticket["status"], ticket["reason"] = "rejected", reason
    ticket.setdefault("rejected_at", len(tickets(state)))


def reject_delivery(state, ticket, reason):
    if ticket["status"] == "open":
        mark_rejected(state, ticket, reason)
        if ticket["report"]:
            ticket["report"].update(text="", used=True)


def ready(ticket):
    report = ticket["report"]
    if not report or report["used"] or not ticket["launched"] or ticket["status"] == "rejected" and not report["text"]:
        return False
    return report["source"] == "stop" or (report["sent"] and report["confirmed"])


def relevant(state):
    """The launches of this run that no later prompt superseded."""
    return [t for t in tickets(state) if t["run"] == state["run_id"] and not superseded(state, t)]


def pending(state):
    """Every relevant launch that has nothing settled yet."""
    return [t for t in relevant(state)
            if t["status"] == "open" and (t["phase"] == state["phase"] or t["role"] in REVIEW_ROLES)]


def uncounted(state, role):
    """Rejected launches of `role` that no launch made after the rejection has replaced."""
    rows = tickets(state)
    return [t for t in relevant(state) if t["role"] == role and t["status"] == "rejected"
            and not any(later["role"] == role and later["status"] == "accepted"
                        for later in rows[t.get("rejected_at", len(rows)):])]
