"""Build bounded work requests and advance authenticated workflow stages."""
from __future__ import annotations

from collections.abc import Mapping
import json

import flowpolicy
from runtime import CORE, delivery_errors, ready_stages, schema_check

MAX_HANDOFF_BYTES = 24_000


def check_run(state):
    """Validate a run against `run.json`, plus what the schema vocabulary cannot say.

    A run of the `task` composition carries its task text, and no other run carries one.
    """
    schema_check("run", state)
    if (state.get("composition", {}).get("name") == "task") != ("task" in state):
        raise ValueError("a task run, and only a task run, carries the task text")


def load_workflow(name):
    if name not in {"mediate", "plan", "implement-slice", "review-full",
                    "review-delta", "delivery", "resume"}:
        raise ValueError("unknown workflow")
    return json.loads((CORE / "workflows" / (name + ".json")).read_text())


def load_compositions():
    return json.loads((CORE / "workflows" / "compositions.json").read_text())["compositions"]


def start_composition(run_id, branch, revision, name, *, task=None):
    """Begin a top-level workflow made of the permanent workflow graphs, in order.

    A `task` run stores its task text, so a resumed session still has it. No other run has one.
    """
    sequence = load_compositions().get(name)
    if sequence is None:
        raise ValueError("unknown composition")
    if (name == "task") != (task is not None):
        raise ValueError("a task run, and only a task run, carries the task text")
    if task is not None and (not isinstance(task, str) or not task.strip()):
        raise ValueError("a task run needs the task text")
    state = workflow_state(run_id, branch, revision, sequence[0])
    state["composition"] = {"name": name, "index": 0}
    if task is not None:
        state["task"] = task
    check_run(state)
    return state


def advance(state, role):
    """Move to the next workflow once every stage of the current one is done."""
    check_run(state)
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
    if position["name"] == "task" and sequence[index] != "plan" and "requirements" not in state:
        raise ValueError("a task run needs its acceptance criteria before implementation")
    result = {**state, "workflow": sequence[index], "reports": {},
              "composition": {"name": position["name"], "index": index}}
    if flowpolicy.session_action(state.get("agent_calls", 0), mediation=state["workflow"] == "mediate") \
            == "stop-at-boundary":
        result["paused"] = "session call budget reached; resume in a new session"
    check_run(result)
    return result


def resume_session(state, role):
    """A new session continues a paused run at its boundary with a fresh call budget."""
    check_run(state)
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
    A run whose stored CI mode is `none` has no CI result to read: local tests are its
    only validation. A stored mode `unknown` expects CI, as `push` does. A run without a stored
    mode judges the result it gets.
    """
    check_run(state)
    _not_blocked(state)
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator reads CI results")
    ci = state.get("ci", {})
    if ci.get("mode") == "none":
        return state, {"action": "report", "reason": "no CI configured; local tests are the only validation"}
    if run is not None and run.get("head_sha") != state["revision"]:
        run = None
    used = state.get("ci_reruns", 0)
    decision = flowpolicy.ci_decision(run, reruns_used=used)
    if run is None and ci.get("mode") == "unknown":
        decision = {**decision, "reason": "no run for this commit, and the host could not read the CI "
                                          "triggers with certainty; do not assume success"}
    elif run is None and ci.get("may_have_no_run"):
        decision = {**decision, "reason": "no run for this commit: a paths filter can skip CI; "
                                          "do not assume success"}
    if decision["action"] == "rerun-failed":
        state = {**state, "ci_reruns": used + 1}
        check_run(state)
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


def record_ci(state, workflows, *, default_branch, role):
    """Store the CI mode that the workflow texts give for the run branch. A host fact, never a question.

    `workflows` holds the texts of the project's `.github/workflows/*.yml` and `*.yaml` files. The
    host reads them again in every session, because they are never remembered. Nothing in them is
    executed. `default_branch` is None when the host found no default branch; a mode that depends
    on it is then `unknown`, never `none`. Only a changed mode changes the state.
    """
    check_run(state)
    if role != "orchestrator":
        raise PermissionError("only the host's orchestrator records the CI mode")
    return _with_ci(state, workflows, default_branch)


def _with_ci(state, workflows, default_branch):
    if not isinstance(workflows, (list, tuple)) or not all(isinstance(t, str) for t in workflows):
        raise ValueError("the CI workflows must be a list of workflow texts")
    found = flowpolicy.ci_mode(workflows, state["branch"], default_branch)
    if state.get("ci") == found:
        return state
    result = {**state, "ci": found}
    check_run(result)
    return result


def begin_run(run_id, *, date, default_branch, revision, porcelain, resumable, epics, all_epics,
              composition, session_agent_calls, github, workflows, run_here=False, names=()):
    """Start a run: a clean session, GitHub access, one run branch, a clean tree, a scope and an order.

    The run stores its CI mode from `workflows`, the texts of the project's workflow files.
    """
    if composition == "task":
        raise ValueError("a run with epics is never a task run; start a task run without epics")
    branch = _run_branch(date=date, default_branch=default_branch, porcelain=porcelain, resumable=resumable,
                         session_agent_calls=session_agent_calls, github=github, run_here=run_here)
    scope = flowpolicy.select_epics(epics, names)
    ordered, skipped, nothing = flowpolicy.order_epics(scope, all_epics)
    if not ordered:
        raise ValueError("nothing pending in scope")
    state = _with_ci(start_composition(run_id, branch, revision, composition), workflows, default_branch)
    return state, {"epics": [e["slug"] for e in ordered], "skipped": skipped, "nothing_pending": nothing}


def begin_task_run(run_id, *, task, date, default_branch, revision, porcelain, resumable,
                   session_agent_calls, github, workflows, run_here=False):
    """Start a direct task run without an epic: the same start checks as an epic run.

    The run stores the task text, and every request of the run carries it as the `question`
    context. The `specify` stage then writes the acceptance criteria before any implementation.
    The run stores its CI mode from `workflows`, as `begin_run` does.
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("a task run needs the task text")
    branch = _run_branch(date=date, default_branch=default_branch, porcelain=porcelain, resumable=resumable,
                         session_agent_calls=session_agent_calls, github=github, run_here=run_here)
    return _with_ci(start_composition(run_id, branch, revision, "task", task=task), workflows, default_branch)


def _run_branch(*, date, default_branch, porcelain, resumable, session_agent_calls, github, run_here):
    branch = flowpolicy.run_branch(date, default_branch)
    problems = (flowpolicy.clean_session_errors(session_agent_calls, run_here=run_here)
                + flowpolicy.github_errors(authenticated=github["authenticated"], has_remote=github["remote"])
                + flowpolicy.tree_errors(porcelain, resumable=resumable))
    if problems:
        raise ValueError("; ".join(problems))
    return branch


def begin_feedback_run(run_id, *, branch, revision, threads, reviews, comments, user, requested,
                       fix_request, must_exceptions=None, deviations=None):
    """Start a feedback run only when the user asked and there is something new to answer.

    `fix_request` has one triage entry per pending comment, valid against `comment-triage.json`:
    {id, kind, rule?, level?}. A flagged comment is applied only as a `contradicts-standard` item
    that the user confirmed in its review thread; the confirmation comes from the thread, never
    from the item. `must_exceptions` lists rule IDs; `deviations` lists {rule, justification}.
    The run stores the rules of the confirmed contradictions, and its gates check them again.
    """
    if requested is not True:
        raise ValueError("never poll the pull request: a feedback run starts when the user asks")
    waiting = flowpolicy.pending_feedback(threads, reviews, comments, user=user)
    if not (waiting["threads"] or waiting["reviews"] or waiting["comments"]):
        raise ValueError("no unresolved feedback")
    triage = {"fix_request": fix_request,
              "must_exceptions": [] if must_exceptions is None else must_exceptions,
              "deviations": [] if deviations is None else deviations}
    try:
        schema_check("comment-triage", triage)
    except ValueError as error:
        raise ValueError("comment round: " + str(error)) from None
    problems = flowpolicy.comment_round_errors(triage, waiting, user=user)
    if problems:
        raise ValueError("comment round: " + "; ".join(problems))
    state = start_composition(run_id, branch, revision, "pr-feedback")
    flagged = [i for i in fix_request if i["kind"] == "contradicts-standard"]
    rules = {level: sorted({i["rule"] for i in flagged if i["level"] == level}) for level in flowpolicy.LEVELS}
    if flagged:
        state["contradicted_rules"] = {level: ids for level, ids in rules.items() if ids}
        check_run(state)
    return state, waiting


def workflow_state(run_id, branch, revision, workflow):
    load_workflow(workflow)
    state = dict(version=1, run_id=run_id, branch=branch, revision=revision,
                 workflow=workflow, reports={})
    check_run(state)
    return state


def get_requests(state, context, role_scopes):
    """Host supplies minimal identifiers and context, not full transcripts."""
    check_run(state)
    if not isinstance(context, Mapping):
        raise ValueError("context must be a mapping")
    _not_blocked(state)
    if "task" in state:
        if context.get("question", state["task"]) != state["task"]:
            raise ValueError("a task run asks its stored task text, never another question")
        context = {**context, "question": state["task"]}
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
    check_run(state)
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
    recorded = {}
    if report["status"] == "done":
        actual = set(report["evidence"])
        if actual != set(stage["evidence"]) or not actual <= set(trusted_evidence):
            raise ValueError("missing host-verified stage evidence")
        if stage_id in {"full-gate", "delta-gate", "check-evidence"}:
            if not gate_context:
                raise ValueError("gate stages require trusted delivery facts")
            _same_requirements(state, gate_context)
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
            _contradicted_rules_recorded(state, gate_context, final=stage_id == "check-evidence")
        if stage_id == "counter-round":
            rounds = trusted_evidence["counter-round-disposition"]
            if type(rounds) is not int or not 0 <= rounds <= 1:
                raise ValueError("a question permits at most one counter-argument")
        if stage_id == "approve-readiness" and trusted_evidence["readiness-record"] is not True:
            raise ValueError("critical prerequisites for implementation are unresolved")
        if stage_id == "record-decision":
            _check_decision_register(trusted_evidence["decision-register"])
        if stage_id == "specify" and state.get("composition", {}).get("name") == "task":
            recorded["requirements"] = _task_requirements(trusted_evidence["acceptance-spec"])
    result = {**state, **recorded, "reports": {**state["reports"], stage_id: report},
              "agent_calls": state.get("agent_calls", 0) + 1}
    check_run(result)
    return result


def _check_decision_register(register):
    """Every technical decision states its test strategy."""
    try:
        schema_check("decision-register", register)
    except ValueError as error:
        raise ValueError("decision register: " + str(error)) from None
    names = [d["id"] for d in register["decisions"]]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        raise ValueError("decision register: duplicate decision: " + ", ".join(twice))
    missing = [d["id"] for d in register["decisions"] if d["kind"] == "technical" and "test_strategy" not in d]
    if missing:
        raise ValueError("a technical decision needs a test strategy: " + ", ".join(missing))


def _task_requirements(spec):
    """A task run writes its acceptance criteria first, in the shape the delivery gate judges."""
    try:
        schema_check("requirements", spec)
    except ValueError as error:
        raise ValueError("a task run needs acceptance criteria first: " + str(error)) from None
    return json.loads(json.dumps(spec))


def _same_requirements(state, gate_context):
    """A gate judges the criteria the run recorded, never criteria supplied later."""
    stored = state.get("requirements")
    if stored is None:
        if state.get("composition", {}).get("name") == "task":
            raise ValueError("a task run has no recorded acceptance criteria")
        return
    if gate_context.get("requirements") != stored:
        raise ValueError("the gate must judge the acceptance criteria the run recorded")


def _contradicted_rules_recorded(state, gate_context, *, final):
    """An applied comment that breaks a MUST rule stays a MUST exception at every gate.

    The delivery rules then demand authenticated human approval for it. At the final gate, an
    applied comment that breaks a SHOULD rule is a deviation that the commit body names and the
    pull request description justifies. Rule IDs match whole list items, never substrings.
    """
    stored = state.get("contradicted_rules", {})
    exceptions = gate_context["evidence"]["must_exceptions"]  # a list of rule IDs: `evidence.json`
    missing = [r for r in stored.get("must", ()) if r not in exceptions]
    if missing:
        raise ValueError("an applied comment breaks MUST rules without a MUST exception: " + ", ".join(missing))
    if not final:
        return
    deviations = gate_context["policy"].get("deviations", [])
    if type(deviations) is not list or not all(isinstance(d, str) for d in deviations):
        raise ValueError("the deviations of the delivery facts must be a list of strings")
    missing = [r for r in stored.get("should", ()) if r not in deviations]
    if missing:
        raise ValueError("an applied comment breaks SHOULD rules without a recorded deviation: "
                         + ", ".join(missing))
    errors = flowpolicy.deviation_justification_errors(gate_context["policy"].get("description"),
                                                       stored.get("should", ()))
    if errors:
        raise ValueError("; ".join(errors))


MAX_FIX_ROUNDS = 2


def record_fix_round(state, kind, role):
    """Count a review or CI correction round; the third attempt stops the run."""
    check_run(state)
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
    check_run(state)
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
    # A corrected revision is not delivered yet: a CI round after a completed run runs its gates again.
    result = {**{k: v for k, v in record_fix_round(state, kind, role).items() if k != "completed"},
              "revision": revision, "workflow": "review-delta", "reports": {}}
    position = state.get("composition")
    if position:
        sequence = load_compositions()[position["name"]]
        # A CI round is judged again by the delivery gate; a review round by the delta gate.
        index = sequence.index("delivery") if kind == "ci" and "delivery" in sequence else position["index"]
        result["composition"] = {"name": position["name"], "index": index, "detour": kind}
    check_run(result)
    return result


def reopen(state, stage_id, role):
    """Explicitly resume the same blocked or handed-off stage, never a done one."""
    check_run(state)
    _not_blocked(state)
    if role != "orchestrator" or state["reports"].get(stage_id, {}).get("status") not in {
        "blocked", "handoff"
    }:
        raise PermissionError("only the host's orchestrator may reopen an incomplete stage")
    return {**state, "reports": {k: v for k, v in state["reports"].items() if k != stage_id}}
