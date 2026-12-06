"""Build bounded work requests and advance authenticated workflow stages."""
from __future__ import annotations

from collections.abc import Mapping
import json

import flowpolicy
from runtime import CORE, delivery_errors, ready_stages, schema_check

MAX_HANDOFF_BYTES = 24_000


def load_workflow(name):
    if name not in {"mediate", "plan", "implement-slice", "review-full",
                    "review-delta", "delivery", "resume"}:
        raise ValueError("unknown workflow")
    return json.loads((CORE / "workflows" / (name + ".json")).read_text())


def load_compositions():
    return json.loads((CORE / "workflows" / "compositions.json").read_text())["compositions"]


def start_composition(run_id, branch, revision, name):
    """Begin a top-level workflow made of the permanent workflow graphs, in order."""
    sequence = load_compositions().get(name)
    if sequence is None:
        raise ValueError("unknown composition")
    state = workflow_state(run_id, branch, revision, sequence[0])
    state["composition"] = {"name": name, "index": 0}
    schema_check("run", state)
    return state


def advance(state, role):
    """Move to the next workflow once every stage of the current one is done."""
    schema_check("run", state)
    _not_blocked(state)
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator advances a composition")
    position = state.get("composition")
    if position is None:
        raise ValueError("the run is not a composition")
    flow = load_workflow(state["workflow"])
    if any(state["reports"].get(s["id"], {}).get("status") != "done" for s in flow["stages"]):
        raise ValueError("current workflow is not complete")
    sequence = load_compositions()[position["name"]]
    # After a CI fix round the delta review is followed by the delivery gate again.
    index = position["index"] if position.get("detour") == "ci" else position["index"] + 1
    if index >= len(sequence):
        return {**state, "completed": True}
    result = {**state, "workflow": sequence[index], "reports": {},
              "composition": {"name": position["name"], "index": index}}
    if flowpolicy.session_action(state.get("agent_calls", 0), mediation=state["workflow"] == "mediate") \
            == "stop-at-boundary":
        result["paused"] = "session call budget reached; resume in a new session"
    schema_check("run", result)
    return result


def resume_session(state, role):
    """A new session continues a paused run at its boundary with a fresh call budget."""
    schema_check("run", state)
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator resumes a paused run")
    if "blocker" in state:
        raise ValueError("run is blocked: " + state["blocker"])
    return {k: v for k, v in state.items() if k not in {"paused", "agent_calls"}}


def ci_transition(state, run, role):
    """Decide the next step for the CI result of the run revision.

    A result for another commit is stale and counts as no result. One re-run is
    allowed for an infrastructure failure. A real failure goes to a fix round.
    Returns (state, decision). Only a decision of `rerun-failed` changes the state.
    """
    schema_check("run", state)
    _not_blocked(state)
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator reads CI results")
    if run is not None and run.get("head_sha") != state["revision"]:
        run = None
    used = state.get("ci_reruns", 0)
    decision = flowpolicy.ci_decision(run, reruns_used=used)
    if decision["action"] == "rerun-failed":
        state = {**state, "ci_reruns": used + 1}
        schema_check("run", state)
    return state, decision


def model_for(call, requested=None):
    """The model tier of one call. Only a request from the user changes it."""
    tiers = json.loads((CORE / "policies" / "models.json").read_text())["tiers"]
    if call not in tiers:
        raise ValueError("unknown call: every call names its model tier")
    if requested is None:
        return tiers[call]
    if requested not in set(tiers.values()):
        raise ValueError("unknown model tier")
    return requested


def begin_run(run_id, *, date, default_branch, revision, porcelain, resumable, epics, all_epics,
              composition, session_agent_calls, github, run_here=False, names=()):
    """Start a run: a clean session, GitHub access, one run branch, a clean tree, a scope and an order."""
    branch = flowpolicy.run_branch(date, default_branch)
    problems = (flowpolicy.clean_session_errors(session_agent_calls, run_here=run_here)
                + flowpolicy.github_errors(authenticated=github["authenticated"], has_remote=github["remote"])
                + flowpolicy.tree_errors(porcelain, resumable=resumable))
    if problems:
        raise ValueError("; ".join(problems))
    scope = flowpolicy.select_epics(epics, names)
    ordered, skipped, nothing = flowpolicy.order_epics(scope, all_epics)
    if not ordered:
        raise ValueError("nothing pending in scope")
    state = start_composition(run_id, branch, revision, composition)
    return state, {"epics": [e["slug"] for e in ordered], "skipped": skipped, "nothing_pending": nothing}


def begin_feedback_run(run_id, *, branch, revision, threads, reviews, comments, user, requested):
    """Start a feedback run only when the user asked and there is something new to answer."""
    if requested is not True:
        raise ValueError("never poll the pull request: a feedback run starts when the user asks")
    waiting = flowpolicy.pending_feedback(threads, reviews, comments, user=user)
    if not (waiting["threads"] or waiting["reviews"] or waiting["comments"]):
        raise ValueError("no unresolved feedback")
    return start_composition(run_id, branch, revision, "pr-feedback"), waiting


def workflow_state(run_id, branch, revision, workflow):
    load_workflow(workflow)
    state = dict(version=1, run_id=run_id, branch=branch, revision=revision,
                 workflow=workflow, reports={})
    schema_check("run", state)
    return state


def get_requests(state, context, role_scopes):
    """Host supplies minimal identifiers and context, not full transcripts."""
    schema_check("run", state)
    if not isinstance(context, Mapping):
        raise ValueError("context must be a mapping")
    _not_blocked(state)
    flow = load_workflow(state["workflow"])
    if {k for k, v in state["reports"].items() if v["status"] == "done"} - {
        stage["id"] for stage in flow["stages"]
    }:
        raise ValueError("unknown stored stage")
    done = {k for k, v in state["reports"].items() if v["status"] == "done"}
    pending = ready_stages(flow, done)
    requests = []
    for stage in pending:
        if stage["id"] in state["reports"]:
            continue  # Host must explicitly retry or resume a non-done stage.
        role = stage["role"]
        allowed_context = set(role_scopes.get(role, ()))
        if state["workflow"] == "mediate" and stage["id"] in {"analyst-initial", "architect-initial"}:
            allowed_context &= {"question", "rules", "scope", "source_refs"}
        visible = {k: context[k] for k in sorted(allowed_context) if k in context}
        prior = {k: state["reports"][k]["evidence"] for k in stage["after"]}
        request = dict(id=stage["id"], role=role, procedure=stage["procedure"],
                       context=visible, prior=prior, revision=state["revision"],
                       run_id=state["run_id"], expected=stage["evidence"])
        if len(json.dumps(request).encode()) > MAX_HANDOFF_BYTES:
            raise ValueError("stage context is over budget; use narrower artifact references")
        requests.append(request)
    return requests


def submit(state, stage_id, role, report, *, trusted_evidence,
           gate_context=None):
    """Accept normalized results only from the host-bound role channel."""
    schema_check("run", state)
    schema_check("stage-report", report)
    _not_blocked(state)
    if report["revision"] != state["revision"]:
        raise ValueError("stale stage result")
    flow = load_workflow(state["workflow"])
    done = {k for k, v in state["reports"].items() if v["status"] == "done"}
    available = {s["id"]: s for s in ready_stages(flow, done)}
    if stage_id not in available or stage_id in state["reports"]:
        raise ValueError("stage is not open")
    stage = available[stage_id]
    if role != stage["role"]:
        raise PermissionError("wrong role for the stage")
    if len(json.dumps(report).encode()) > MAX_HANDOFF_BYTES:
        raise ValueError("stage result is over budget")
    if report["status"] == "done":
        actual = set(report["evidence"])
        if actual != set(stage["evidence"]) or not actual <= set(trusted_evidence):
            raise ValueError("missing host-verified stage evidence")
        if stage_id in {"full-gate", "delta-gate", "check-evidence"}:
            if not gate_context:
                raise ValueError("gate stages require trusted delivery facts")
            facts = gate_context.get("policy")
            if not isinstance(facts, Mapping):
                raise ValueError("gate stages require trusted workspace facts")
            check = flowpolicy.delivery_policy_errors if stage_id == "check-evidence" \
                else flowpolicy.workspace_errors
            problems = check(facts, run_branch=state["branch"], revision=state["revision"])
            if problems:
                raise ValueError("delivery policy: " + "; ".join(problems))
            errors = delivery_errors(
                gate_context["requirements"], gate_context["evidence"],
                trusted_revision=state["revision"], repository=gate_context["repository"],
                approval_key=gate_context.get("approval_key"), maintainers=gate_context.get("maintainers", ()),
                approval_checker=gate_context.get("approval_checker"),
            )
            if errors:
                raise ValueError("delivery blocked: " + "; ".join(errors))
        if stage_id == "counter-round":
            rounds = trusted_evidence["counter-round-disposition"]
            if type(rounds) is not int or not 0 <= rounds <= 1:
                raise ValueError("a question permits at most one counter-argument")
        if stage_id == "approve-readiness" and trusted_evidence["readiness-record"] is not True:
            raise ValueError("critical prerequisites for implementation are unresolved")
    result = {**state, "reports": {**state["reports"], stage_id: report},
              "agent_calls": state.get("agent_calls", 0) + 1}
    schema_check("run", result)
    return result


MAX_FIX_ROUNDS = 2


def record_fix_round(state, kind, role):
    """Count a review or CI correction round; the third attempt stops the run."""
    schema_check("run", state)
    if role != "orchestrator" or kind not in {"review", "ci"}:
        raise PermissionError("only the host's orchestrator records a review or CI round")
    rounds = dict(state.get("fix_rounds", {}))
    if rounds.get(kind, 0) >= MAX_FIX_ROUNDS:
        raise ValueError(f"{kind} fix rounds are exhausted; stop the run")
    rounds[kind] = rounds.get(kind, 0) + 1
    return {**state, "fix_rounds": rounds}


GATE_STAGES = ("full-gate", "delta-gate", "check-evidence")


def _not_blocked(state):
    if "blocker" in state:
        raise ValueError("run is blocked: " + state["blocker"])
    if "paused" in state:
        raise ValueError("run is paused: " + state["paused"])


def next_fix_round(state, kind, role, revision):
    """Open the delta review of a corrected revision, or record a blocker.

    A review round follows a blocked gate. A CI round follows a passed or
    blocked gate. The counters stay with the run; only the stage reports reset.
    The returned state has a "blocker" when the budget is exhausted.
    """
    schema_check("run", state)
    _not_blocked(state)
    accepted = {"review": {"blocked"}, "ci": {"blocked", "done"}}.get(kind, set())
    if not any(state["reports"].get(s, {}).get("status") in accepted for s in GATE_STAGES):
        raise ValueError("no gate result permits this fix round")
    if revision == state["revision"]:
        raise ValueError("a fix round needs a new revision")
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator opens a fix round")
    if state.get("fix_rounds", {}).get(kind, 0) >= MAX_FIX_ROUNDS:
        return {**state, "blocker": f"{kind} fix rounds are exhausted"}
    result = {**record_fix_round(state, kind, role), "revision": revision,
              "workflow": "review-delta", "reports": {}}
    position = state.get("composition")
    if position:
        sequence = load_compositions()[position["name"]]
        # A CI round is judged again by the delivery gate; a review round by the delta gate.
        index = sequence.index("delivery") if kind == "ci" and "delivery" in sequence else position["index"]
        result["composition"] = {"name": position["name"], "index": index, "detour": kind}
    schema_check("run", result)
    return result


def reopen(state, stage_id, role):
    """Explicitly resume the same blocked or handed-off stage, never a done one."""
    schema_check("run", state)
    _not_blocked(state)
    if role != "orchestrator" or state["reports"].get(stage_id, {}).get("status") not in {
        "blocked", "handoff"
    }:
        raise PermissionError("only the host's orchestrator may reopen an incomplete stage")
    return {**state, "reports": {k: v for k, v in state["reports"].items() if k != stage_id}}
