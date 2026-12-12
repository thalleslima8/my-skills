"""The delivery rules act on real engine transitions, not only as free functions."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import engine
import flowpolicy

REV = "a" * 40
NEW = "b" * 40
BRANCH = "flow/2026-12-06"
ORCH = "orchestrator"


def facts(**changes):
    value = dict(branch=BRANCH, head=REV, porcelain="", default_branch="main",
                 commit_message="feat(core): add the delivery", decisions=[], deviations=[],
                 pull_requests=[], complete=True, description=chr(10).join(flowpolicy.SECTIONS))
    return {**value, **changes}


def context(**policy):
    return dict(repository="owner/repo", requirements={"version": 1, "mandatory": ["AC-1"]},
                evidence=dict(version=1, revision=REV, criteria=[dict(id="AC-1", status="pass", references=["t"])],
                              findings=[], isolated_tests_verified=True, full_review_verified=True,
                              open_critical_decisions=[], must_exceptions=[], approvals=[]),
                policy=facts(**policy))


def report(revision, evidence, status="done"):
    return dict(revision=revision, status=status, evidence=list(evidence), next_action="continue")


def finish(state, workflow, revision=REV):
    """Mark every stage of a workflow done, as a host that already accepted them would."""
    reports = {s["id"]: report(revision, s["evidence"]) for s in engine.load_workflow(workflow)["stages"]}
    return {**state, "reports": reports}


class DeliveryGateTest(unittest.TestCase):
    def submit(self, **policy):
        state = engine.workflow_state("run-1", BRANCH, REV, "delivery")
        return engine.submit(state, "check-evidence", ORCH, report(REV, ["final-gate"]),
                             trusted_evidence={"final-gate": True}, gate_context=context(**policy))

    def refused(self, text, **policy):
        with self.assertRaisesRegex(ValueError, text):
            self.submit(**policy)

    def test_a_clean_run_on_its_branch_passes_and_counts_the_call(self):
        self.assertEqual(self.submit()["agent_calls"], 1)

    def test_every_workspace_and_delivery_rule_blocks_the_transition(self):
        self.refused("not on the run branch", branch="feature/other")
        self.refused("stale evidence", head=NEW)
        self.refused("do not belong to a run", porcelain=" M core/x.py")
        self.refused("imperative verb", commit_message="feat(core): added the delivery")
        self.refused("known type", commit_message="Added stuff")
        self.refused("more than one pull request", pull_requests=[{"head": BRANCH, "draft": False}] * 2)
        self.refused("draft", pull_requests=[{"head": BRANCH, "draft": False}], complete=False)
        self.refused("missing section", description="## Summary")
        self.refused("out of order", description=chr(10).join(reversed(flowpolicy.SECTIONS)))
        self.refused("Decisions:", decisions=["pick A"])

    def test_the_run_branch_must_be_a_flow_branch(self):
        state = engine.workflow_state("run-1", "main", REV, "delivery")
        with self.assertRaisesRegex(ValueError, "flow/<date>"):
            engine.submit(state, "check-evidence", ORCH, report(REV, ["final-gate"]),
                          trusted_evidence={"final-gate": True},
                          gate_context=context(branch="main", default_branch="main"))

    def test_other_gates_check_the_workspace_too(self):
        state = engine.workflow_state("run-1", BRANCH, REV, "review-full")
        for stage in engine.load_workflow("review-full")["stages"]:
            if stage["id"] == "full-gate":
                break
            state = {**state, "reports": {**state["reports"], stage["id"]: report(REV, stage["evidence"])}}
        for bad in (dict(porcelain="?? new.py"), dict(head=NEW)):
            with self.assertRaises(ValueError):
                engine.submit(state, "full-gate", ORCH, report(REV, ["final-gate"]),
                              trusted_evidence={"final-gate": True}, gate_context=context(**bad))


class CiTransitionTest(unittest.TestCase):
    def state(self, **extra):
        return {**engine.workflow_state("run-1", BRANCH, REV, "delivery"), **extra}

    def run_(self, conclusion, sha=REV, summary=""):
        return dict(conclusion=conclusion, head_sha=sha, failure_summary=summary)

    def test_success_continues_and_changes_nothing(self):
        state, decision = engine.ci_transition(self.state(), self.run_("success"), ORCH)
        self.assertEqual(decision["action"], "continue")
        self.assertNotIn("ci_reruns", state)

    def test_a_result_for_another_commit_is_stale_and_never_counts_as_success(self):
        _, decision = engine.ci_transition(self.state(), self.run_("success", sha=NEW), ORCH)
        self.assertEqual(decision["action"], "report")
        _, decision = engine.ci_transition(self.state(), None, ORCH)
        self.assertEqual(decision["action"], "report")

    def test_one_rerun_for_infrastructure_then_a_fix_round_and_the_counter_survives_restart(self):
        flaky = self.run_("failure", summary="runner lost network")
        state, decision = engine.ci_transition(self.state(), flaky, ORCH)
        self.assertEqual((decision["action"], state["ci_reruns"]), ("rerun-failed", 1))
        restarted = json.loads(json.dumps(state))
        again, decision = engine.ci_transition(restarted, flaky, ORCH)
        self.assertEqual(decision["action"], "fix-round")
        self.assertEqual(again["ci_reruns"], 1)

    def test_a_real_failure_goes_to_a_fix_round_and_the_third_round_blocks(self):
        failed = self.run_("failure", summary="assertion failed in test_x")
        state = finish(self.state(), "delivery")
        self.assertEqual(engine.ci_transition(state, failed, ORCH)[1]["action"], "fix-round")
        revisions = ["c" * 40, "d" * 40, "e" * 40]
        for revision in revisions[:2]:
            state = engine.next_fix_round(state, "ci", ORCH, revision)
            state = finish({**state, "workflow": "review-delta"}, "review-delta", revision)
        state = engine.next_fix_round(state, "ci", ORCH, revisions[2])
        self.assertIn("exhausted", state["blocker"])
        with self.assertRaisesRegex(ValueError, "blocked"):
            engine.ci_transition(state, failed, ORCH)

    def test_only_the_orchestrator_reads_ci(self):
        with self.assertRaises(PermissionError):
            engine.ci_transition(self.state(), self.run_("success"), "developer")

    def test_the_stored_ci_mode_decides_the_transition(self):
        none = engine.record_ci(self.state(), [], default_branch="main", role=ORCH)
        for run in (None, self.run_("success"), self.run_("failure", summary="runner lost network")):
            state, decision = engine.ci_transition(none, run, ORCH)
            self.assertEqual(decision, {"action": "report",
                                        "reason": "no CI configured; local tests are the only validation"})
            self.assertEqual(state, none)
        filtered = engine.record_ci(self.state(), ["on:\n  push:\n    paths-ignore: ['docs/**']\n"],
                                    default_branch="main", role=ORCH)
        decision = engine.ci_transition(filtered, None, ORCH)[1]
        self.assertEqual(decision["action"], "report")
        self.assertIn("paths filter", decision["reason"])
        self.assertEqual(engine.ci_transition(filtered, self.run_("success"), ORCH)[1]["action"], "continue")
        unknown = engine.record_ci(self.state(), ["on: *events\n"], default_branch="main", role=ORCH)
        self.assertEqual(unknown["ci"], {"mode": "unknown", "may_have_no_run": True})
        decision = engine.ci_transition(unknown, None, ORCH)[1]  # CI is expected, never "no CI configured"
        self.assertEqual(decision["action"], "report")
        self.assertIn("could not read the CI triggers", decision["reason"])
        self.assertEqual(engine.ci_transition(unknown, self.run_("success"), ORCH)[1]["action"], "continue")
        no_default = engine.record_ci(self.state(), ["on:\n  pull_request:\n    branches: [master]\n"],
                                      default_branch=None, role=ORCH)
        self.assertEqual(no_default["ci"]["mode"], "unknown")

    def test_record_ci_is_the_orchestrators_and_changes_only_a_changed_mode(self):
        with self.assertRaises(PermissionError):
            engine.record_ci(self.state(), [], default_branch="main", role="developer")
        push = engine.record_ci(self.state(), ["on: push"], default_branch="main", role=ORCH)
        self.assertIs(engine.record_ci(push, ["on: [push]"], default_branch="main", role=ORCH), push)
        pull = engine.record_ci(push, ["on: pull_request"], default_branch="main", role=ORCH)
        self.assertEqual(pull["ci"]["mode"], "pull-request")
        for bad in ({"mode": "nightly", "may_have_no_run": False}, {"mode": "push"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                engine.check_run({**push, "ci": bad})


class SessionBudgetTest(unittest.TestCase):
    def composition(self, name, workflow, calls):
        state = engine.start_composition("run-1", BRANCH, REV, name)
        return {**finish({**state, "workflow": workflow}, workflow), "agent_calls": calls}

    def test_a_run_pauses_at_the_boundary_after_sixteen_calls(self):
        below = engine.advance(self.composition("bug-fix", "plan", 15), ORCH)
        self.assertNotIn("paused", below)
        paused = engine.advance(self.composition("bug-fix", "plan", 16), ORCH)
        self.assertIn("paused", paused)
        with self.assertRaisesRegex(ValueError, "paused"):
            engine.get_requests(paused, {}, {})

    def test_a_mediation_session_pauses_after_twelve(self):
        self.assertNotIn("paused", engine.advance(self.composition("feature", "mediate", 11), ORCH))
        self.assertIn("paused", engine.advance(self.composition("feature", "mediate", 12), ORCH))

    def test_a_new_session_resumes_with_a_fresh_budget_and_cannot_clear_a_blocker(self):
        paused = engine.advance(self.composition("bug-fix", "plan", 16), ORCH)
        with self.assertRaises(PermissionError):
            engine.resume_session(paused, "developer")
        resumed = engine.resume_session(json.loads(json.dumps(paused)), ORCH)
        self.assertNotIn("paused", resumed)
        self.assertNotIn("agent_calls", resumed)
        self.assertTrue(engine.get_requests(resumed, {}, {}))
        with self.assertRaisesRegex(ValueError, "blocked"):
            engine.resume_session({**paused, "blocker": "review fix rounds are exhausted"}, ORCH)


class BeginRunTest(unittest.TestCase):
    EPICS = [dict(slug="a", title="A", path="e/a", state="backlog", depends_on=[], pending=True),
             dict(slug="b", title="B", path="e/b", state="backlog", depends_on=["a"], pending=True),
             dict(slug="c", title="C", path="e/c", state="in-progress", depends_on=[], pending=True)]

    def begin(self, **changes):
        args = dict(date="2026-12-06", default_branch="main", revision=REV, porcelain="", resumable=False,
                    epics=self.EPICS, all_epics=self.EPICS, composition="feature",
                    session_agent_calls=0, github=dict(authenticated=True, remote=True), workflows=[])
        return engine.begin_run("run-1", **{**args, **changes})

    def test_a_run_gets_its_branch_scope_and_dependency_order(self):
        state, plan = self.begin()
        self.assertEqual((state["branch"], state["workflow"]), (BRANCH, "mediate"))
        self.assertEqual(plan["epics"], ["c", "a", "b"])

    def test_a_dirty_tree_stops_the_run_unless_it_resumes_one(self):
        with self.assertRaisesRegex(ValueError, "do not belong"):
            self.begin(porcelain=" M x")
        self.assertEqual(self.begin(porcelain=" M x", resumable=True)[0]["branch"], BRANCH)

    def test_an_unknown_epic_name_a_cycle_and_an_empty_scope_stop_the_run(self):
        with self.assertRaisesRegex(ValueError, "no epic matches"):
            self.begin(names=("zzz",))
        cycle = [dict(self.EPICS[0], depends_on=["b"]), self.EPICS[1]]
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.begin(epics=cycle, all_epics=cycle)
        idle = [dict(e, pending=False) for e in self.EPICS]
        with self.assertRaisesRegex(ValueError, "nothing pending"):
            self.begin(epics=idle, all_epics=idle)

    def test_the_default_branch_cannot_be_the_run_branch(self):
        with self.assertRaises(ValueError):
            self.begin(default_branch="flow/2026-12-06")

    def test_a_session_with_agent_calls_or_missing_github_access_cannot_start_a_run(self):
        with self.assertRaisesRegex(ValueError, "already carries"):
            self.begin(session_agent_calls=1)
        self.assertEqual(self.begin(session_agent_calls=1, run_here=True)[0]["branch"], BRANCH)
        with self.assertRaisesRegex(ValueError, "not authenticated"):
            self.begin(github=dict(authenticated=False, remote=True))
        with self.assertRaisesRegex(ValueError, "no GitHub remote"):
            self.begin(github=dict(authenticated=True, remote=False))

    def begin_task(self, **changes):
        args = dict(task="Export the orders as CSV", date="2026-12-06", default_branch="main", revision=REV,
                    porcelain="", resumable=False, session_agent_calls=0,
                    github=dict(authenticated=True, remote=True), workflows=[])
        return engine.begin_task_run("run-1", **{**args, **changes})

    def test_a_run_stores_the_ci_mode_of_its_workflow_files_at_start(self):
        push = "on:\n  push:\n    branches: ['flow/**']\n"
        pull = "on:\n  pull_request:\n    branches: [main]\n"
        for workflows, mode in (([push], "push"), ([pull], "pull-request"), ([], "none"), ([pull, push], "push")):
            with self.subTest(mode=mode):
                self.assertEqual(self.begin(workflows=workflows)[0]["ci"], {"mode": mode, "may_have_no_run": False})
                self.assertEqual(self.begin_task(workflows=workflows)["ci"]["mode"], mode)
        filtered = "on:\n  push:\n    paths: ['src/**']\n"
        self.assertEqual(self.begin(workflows=[filtered])[0]["ci"], {"mode": "push", "may_have_no_run": True})
        for bad in (None, "on: push", [b"on: push"]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "workflow texts"):
                self.begin(workflows=bad)

    def test_a_task_run_starts_without_an_epic_but_not_without_a_task(self):
        state = self.begin_task()
        self.assertEqual((state["branch"], state["workflow"], state["composition"]),
                         (BRANCH, "plan", {"name": "task", "index": 0}))
        for task in ("", "   ", None):
            with self.subTest(task=task), self.assertRaisesRegex(ValueError, "needs the task text"):
                self.begin_task(task=task)
        with self.assertRaisesRegex(ValueError, "do not belong"):
            self.begin_task(porcelain=" M x")
        with self.assertRaisesRegex(ValueError, "already carries"):
            self.begin_task(session_agent_calls=1)
        with self.assertRaisesRegex(ValueError, "not authenticated"):
            self.begin_task(github=dict(authenticated=False, remote=True))
        with self.assertRaisesRegex(ValueError, "never a task run"):
            self.begin(composition="task")

    def test_a_task_run_never_reaches_implementation_without_criteria(self):
        planned = finish(self.begin_task(), "plan")
        with self.assertRaisesRegex(ValueError, "acceptance criteria before implementation"):
            engine.advance(planned, ORCH)
        recorded = {**planned, "requirements": {"version": 1, "mandatory": ["AC-1"]}}
        self.assertEqual(engine.advance(recorded, ORCH)["workflow"], "implement-slice")

    def test_a_task_run_keeps_its_task_text_for_a_resumed_session(self):
        state = self.begin_task()
        self.assertEqual(state["task"], "Export the orders as CSV")
        plan = engine.load_workflow("plan")["stages"]
        scopes = {s["role"]: ["question", "rules"] for s in plan}
        register = next(s for s in plan if s["id"] == "register")
        state["reports"] = {"register": report(REV, register["evidence"])}

        def specify(run):
            """The request the analyst gets in a new session that reads only the stored run."""
            stored = engine.resume_session(json.loads(json.dumps(run)), ORCH)
            return {r["id"]: r for r in engine.get_requests(stored, {}, scopes)}["specify"]
        self.assertEqual(specify(state)["context"], {"question": "Export the orders as CSV"})
        blocked = engine.submit(state, "specify", "analyst", report(REV, [], status="blocked"), trusted_evidence={})
        self.assertEqual(specify(engine.reopen(blocked, "specify", ORCH))["context"],
                         {"question": "Export the orders as CSV"})
        with self.assertRaisesRegex(ValueError, "stored task text"):
            engine.get_requests(state, {"question": "Delete the orders"}, scopes)
        self.assertEqual(engine.get_requests(state, {"question": "Export the orders as CSV"}, scopes)[0]["context"],
                         {"question": "Export the orders as CSV"})
        self.assertNotIn("task", engine.start_composition("run-1", BRANCH, REV, "feature"))
        for name, task in (("feature", "Export"), ("task", None)):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "only a task run"):
                engine.start_composition("run-1", BRANCH, REV, name, task=task)
        with self.assertRaisesRegex(ValueError, "needs the task text"):
            engine.start_composition("run-1", BRANCH, REV, "task", task=" ")
        # A stored run that lost its task text, or a non-task run that carries one, is refused, not skipped.
        textless = {k: v for k, v in state.items() if k != "task"}
        foreign = dict(engine.start_composition("run-1", BRANCH, REV, "feature"), task="Delete the orders")
        for stored in (textless, foreign):
            with self.subTest(composition=stored["composition"]["name"]):
                with self.assertRaisesRegex(ValueError, "only a task run"):
                    engine.get_requests(stored, {"question": "Delete the orders"}, scopes)
                with self.assertRaisesRegex(ValueError, "only a task run"):
                    engine.resume_session(stored, ORCH)

    def test_feedback_never_starts_by_polling(self):
        with self.assertRaisesRegex(ValueError, "never poll"):
            engine.begin_feedback_run("run-2", branch=BRANCH, revision=REV, threads=[], reviews=[],
                                      comments=[], user="me", requested=False, fix_request=[])

    def test_feedback_runs_start_only_with_something_new(self):
        with self.assertRaisesRegex(ValueError, "no unresolved feedback"):
            engine.begin_feedback_run("run-2", branch=BRANCH, revision=REV, threads=[], reviews=[],
                                      comments=[], user="me", requested=True, fix_request=[])
        thread = dict(id="t1", isResolved=False, comments=[dict(author="rev", body="fix this",
                                                                createdAt="2026-12-06T10:00:00Z", url="u")])
        state, waiting = engine.begin_feedback_run("run-2", branch=BRANCH, revision=REV, threads=[thread],
                                                    reviews=[], comments=[], user="me", requested=True,
                                                    fix_request=[dict(id="t1", kind="change")])
        self.assertEqual(state["workflow"], "implement-slice")
        self.assertEqual(len(waiting["threads"]), 1)

    def feedback(self, thread, item, **changes):
        args = dict(branch=BRANCH, revision=REV, threads=[thread], reviews=[], comments=[], user="me",
                    requested=True, fix_request=[item])
        return engine.begin_feedback_run("run-2", **{**args, **changes})

    def test_a_comment_against_a_standard_is_not_applied_before_confirmation(self):
        def note(author, body, at):
            return dict(author=author, body=body, createdAt=at, url="u")

        def answered(body, author="me", rule="R-7"):
            flag = flagged if rule == "R-7" else flagged_should
            return dict(flag, comments=flag["comments"] + [note(author, body, "2026-12-06T12:00:00Z")])
        comment = note("rev", "call it result", "2026-12-06T10:00:00Z")
        flag = note("bot", flowpolicy.flag_reply_text("R-7", "must", "Names describe the behavior."),
                    "2026-12-06T11:00:00Z")
        flagged = dict(id="t1", isResolved=False, comments=[comment, flag])
        flagged_should = dict(flagged, comments=[comment, dict(flag, body=flowpolicy.flag_reply_text(
            "R-8", "should", "Prefer short names."))])
        confirmed = answered("/flow confirm R-7")
        declined = answered("no, do not apply")
        must = dict(id="t1", kind="contradicts-standard", rule="R-7", level="must")
        should = dict(must, rule="R-8", level="should")
        justified = [dict(rule="R-8", justification="the generated client keeps its names")]
        plain = dict(id="t2", isResolved=False, comments=[note("rev", "add a test", "2026-12-06T10:00:00Z")])

        # An unconfirmed flag waits for the user, also when the host posted it from the user's own account.
        own = dict(flagged, comments=[comment, dict(flag, author="me")])
        for thread in (flagged, own):
            with self.subTest(thread=thread["comments"][-1]["author"]):
                with self.assertRaisesRegex(ValueError, "no unresolved feedback"):
                    self.feedback(thread, must, must_exceptions=["R-7"])
                with self.assertRaisesRegex(ValueError, "t1 names no pending comment"):
                    self.feedback(thread, must, threads=[thread, plain], must_exceptions=["R-7"],
                                  fix_request=[dict(id="t2", kind="change"), must])
        refused = (
            ("wait for the user", dict(flagged, comments=[comment]), must, {"must_exceptions": ["R-7"]}),
            ("unexpected field", dict(flagged, comments=[comment]), dict(must, confirmed=True), {}),
            ("wait for the user", answered("/flow confirm R-7", author="rev"), must, {"must_exceptions": ["R-7"]}),
            ("wait for the user", declined, must, {"must_exceptions": ["R-7"]}),
            ("carries a flag", declined, dict(id="t1", kind="change"), {}),
            ("t1 has no triage entry", confirmed, dict(must, id="other"), {"must_exceptions": ["R-7"]}),
            (r"names R-8 \(SHOULD\) but the user confirmed R-7 \(MUST\)", confirmed, should,
             {"deviations": justified}),
            ("needs a MUST exception", confirmed, must, {}),
            ("needs a MUST exception", confirmed, must, {"must_exceptions": ["R-77"]}),
            ("needs a justified deviation", answered("/flow confirm R-8", rule="R-8"), should,
             {"deviations": [dict(rule="R-88", justification="x")]}),
            ("unknown value", confirmed, dict(must, kind="ignore"), {}),
            ("invalid type", confirmed, "t1", {}),
            ("invalid type", confirmed, must, {"must_exceptions": "R-7"}),
            ("justification: invalid format", confirmed, must,
             {"must_exceptions": ["R-7"], "deviations": [dict(rule="R-7", justification=" ")]}),
        )
        for text, thread, item, changes in refused:
            with self.subTest(text=text, item=item), self.assertRaisesRegex(ValueError, text):
                self.feedback(thread, item, **changes)
        state, _ = self.feedback(declined, dict(id="t1", kind="reply-only"))
        self.assertNotIn("contradicted_rules", state)

        state, _ = self.feedback(confirmed, must, must_exceptions=["R-7"])
        self.assertEqual(state["contradicted_rules"], {"must": ["R-7"]})
        gate = engine.advance(finish(state, "implement-slice"), ORCH)
        self.assertEqual((gate["workflow"], gate["contradicted_rules"]), ("review-delta", {"must": ["R-7"]}))
        gate["reports"] = {"review-fix": report(REV, ["delta-review", "open-finding-dispositions"])}
        delta = lambda gate_context: engine.submit(gate, "delta-gate", ORCH, report(REV, ["gate-result"]),
                                                   trusted_evidence={"gate-result": True}, gate_context=gate_context)
        with self.assertRaisesRegex(ValueError, "without a MUST exception: R-7"):
            delta(context())
        excepted = context()
        excepted["evidence"]["must_exceptions"] = ["R-7"]
        with self.assertRaisesRegex(ValueError, "lacks authenticated human approval: R-7"):
            delta(excepted)

        # A CI round after the delivery gate keeps the rules, and its delta gate checks them again.
        delivered = dict(state, workflow="delivery", composition={"name": "pr-feedback", "index": 2},
                         reports={"check-evidence": report(REV, ["final-gate"])})
        ci = engine.next_fix_round(delivered, "ci", ORCH, NEW)
        self.assertEqual((ci["workflow"], ci["composition"]["detour"], ci["contradicted_rules"]),
                         ("review-delta", "ci", {"must": ["R-7"]}))
        ci["reports"] = {"review-fix": report(NEW, ["delta-review", "open-finding-dispositions"])}
        corrected = context(head=NEW)
        corrected["evidence"]["revision"] = NEW
        with self.assertRaisesRegex(ValueError, "without a MUST exception: R-7"):
            engine.submit(ci, "delta-gate", ORCH, report(NEW, ["gate-result"]),
                          trusted_evidence={"gate-result": True}, gate_context=corrected)

        state, _ = self.feedback(answered("/flow confirm R-8", rule="R-8"), should, deviations=justified)
        self.assertEqual(state["contradicted_rules"], {"should": ["R-8"]})
        final = dict(state, workflow="delivery", composition={"name": "pr-feedback", "index": 2}, reports={})
        submit = lambda **policy: engine.submit(final, "check-evidence", ORCH, report(REV, ["final-gate"]),
                                                trusted_evidence={"final-gate": True}, gate_context=context(**policy))
        message = "fix(core): apply the review comments\n\nDeviations: R-8 accepted by the user in the thread"
        description = chr(10).join(flowpolicy.SECTIONS[:4] + ("- R-8: the generated client keeps its names",)
                                   + flowpolicy.SECTIONS[4:])
        with self.assertRaisesRegex(ValueError, "without a recorded deviation: R-8"):
            submit(description=description)
        with self.assertRaisesRegex(ValueError, "without a recorded deviation: R-8"):
            submit(commit_message=message.replace("R-8", "R-88"), deviations=["R-88"], description=description)
        with self.assertRaisesRegex(ValueError, "must be a list of strings"):
            submit(commit_message=message, deviations="R-88", description=description)
        with self.assertRaisesRegex(ValueError, "does not justify the SHOULD deviation from R-8"):
            submit(commit_message=message, deviations=["R-8"])
        self.assertEqual(submit(commit_message=message, deviations=["R-8"], description=description)
                         ["reports"]["check-evidence"]["status"], "done")

        state, _ = self.feedback(plain, dict(id="t2", kind="change"))
        self.assertNotIn("contradicted_rules", state)


class RunRulesTest(unittest.TestCase):
    def test_every_call_names_a_model_tier_and_only_the_user_changes_it(self):
        self.assertEqual(engine.model_for("planner"), "strongest")
        self.assertEqual(engine.model_for("spike"), "strongest")
        for call in ("register-builder", "architect", "analyst", "review-subagent", "session"):
            self.assertEqual(engine.model_for(call), "efficient")
        self.assertEqual(engine.model_for("spike", requested="efficient"), "efficient")
        with self.assertRaises(ValueError):
            engine.model_for("unknown-call")
        with self.assertRaises(ValueError):
            engine.model_for("spike", requested="free")

    def test_readiness_is_skipped_only_for_small_or_already_planned_epics(self):
        self.assertFalse(flowpolicy.readiness_needed(3, plan_covers_pending=False))
        self.assertTrue(flowpolicy.readiness_needed(4, plan_covers_pending=False))
        self.assertFalse(flowpolicy.readiness_needed(9, plan_covers_pending=True))

    def test_an_agent_continues_only_while_its_context_is_small(self):
        self.assertEqual(flowpolicy.agent_action(40, "review-fix", send_available=True), "continue")
        for calls, reason, send in ((41, "review-fix", True), (None, "polish", True), (10, "ci", True),
                                    (10, "pr-comments", True), (10, "answers", False)):
            self.assertEqual(flowpolicy.agent_action(calls, reason, send_available=send), "fresh")

    def test_the_gate_snapshot_gives_the_delta_and_late_findings_are_outside_it(self):
        first = flowpolicy.snapshot({"a.py": b"1", "b.py": b"2"})
        second = flowpolicy.snapshot({"a.py": b"1", "b.py": b"3", "c.py": b"4"})
        self.assertEqual(flowpolicy.snapshot_delta(first, second),
                         {"added": ["c.py"], "removed": [], "changed": ["b.py"]})
        self.assertEqual(flowpolicy.snapshot_delta(first, first), {"added": [], "removed": [], "changed": []})

    def test_one_epic_commit_by_the_orchestrator_then_fix_commits(self):
        good = [dict(kind="epic", epic="e1", by="orchestrator"),
                dict(kind="fix", epic="e1", by="orchestrator", reason="review"),
                dict(kind="fix", epic="e1", by="orchestrator", reason="ci"),
                dict(kind="epic", epic="e2", by="orchestrator")]
        self.assertEqual(flowpolicy.run_commit_errors(good), [])
        for bad, text in (([good[0], good[0]], "already has"),
                          ([dict(good[0], by="spike")], "only the orchestrator"),
                          ([good[1]], "follows its epic"),
                          ([good[0], dict(good[1], reason="style")], "review or ci")):
            self.assertIn(text, " ".join(flowpolicy.run_commit_errors(bad)))

    def test_ci_is_watched_after_every_push_unless_there_is_no_ci(self):
        self.assertEqual(flowpolicy.ci_commands("none", BRANCH, REV), [])
        self.assertEqual(flowpolicy.ci_commands("pull-request", BRANCH, REV, pull_request=7),
                         [["gh", "pr", "checks", "7", "--watch"]])
        self.assertEqual(flowpolicy.ci_commands("push", BRANCH, REV)[0][:3], ["gh", "run", "list"])
        self.assertEqual(flowpolicy.ci_commands("push", BRANCH, REV, run_id=5), [["gh", "run", "watch", "5", "--exit-status"]])
        self.assertEqual(flowpolicy.git_errors(flowpolicy.ci_commands("push", BRANCH, REV)[0], default_branch="main"), [])

    def test_only_the_user_marks_business_approval(self):
        before = "# Epic\nStatus: draft\n"
        after = before + "Business approved: yes\n"
        self.assertTrue(flowpolicy.business_approval_errors(before, after, actor="developer"))
        self.assertEqual(flowpolicy.business_approval_errors(before, after, actor="user"), [])
        self.assertEqual(flowpolicy.business_approval_errors(after, after, actor="developer"), [])

    def test_independent_reviewers_get_no_view_of_each_other(self):
        state = engine.workflow_state("run-1", BRANCH, REV, "review-full")
        requests = {r["id"]: r for r in engine.get_requests(state, {}, {})}
        self.assertEqual(set(requests), {"assess-security", "assess-change"})
        self.assertTrue(all(r["prior"] == {} for r in requests.values()))
        state = engine.submit(state, "assess-security", "security", report(REV, ["security-findings"]),
                              trusted_evidence={"security-findings": True})
        peer = {r["id"]: r for r in engine.get_requests(state, {}, {})}["assess-change"]
        self.assertEqual(peer["prior"], {})


if __name__ == "__main__":
    unittest.main()
