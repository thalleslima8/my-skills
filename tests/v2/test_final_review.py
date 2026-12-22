"""Review of the final candidate of a full specification (spec 004; AC-001 to AC-003)."""
from pathlib import Path
import json
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "scripts"))
import review
import test_delivery as delivery
import test_native_workflow as native

SPEC = "specs/001-greeting/spec.md"
FULL = "```json\n" + json.dumps({"spec_review": {"mode": "full"}}) + "\n```"


def requirement(number, level="MUST", text="greeting function shall return hi."):
    return f"- REQ-{number:03d} [{level}]: The {text}"


def criterion(number, refs, text="Given a caller\nWhen it greets\nThen it gets hi", level="MUST"):
    return f"### AC-{number:03d} [{level}] ({refs})\n\n{text}\n"


def full_spec(*, context="Greeting.", requirements=None, acceptance=None, scope="One function.",
              rules="None.", status="Draft", question="None."):
    requirements = requirements or [requirement(1), requirement(2, text="greeting function shall not crash."),
                                    requirement(3, text="greeting function shall be fast."),
                                    requirement(4, "SHOULD", "greeting function shall be short.")]
    acceptance = acceptance or [criterion(1, "REQ-001"), criterion(2, "REQ-002"), criterion(3, "REQ-003"),
                                criterion(4, "REQ-004", level="SHOULD")]
    return f"""# Greeting

Spec: 001-greeting
Kind: full
Status: {status}

## Context

{context}

## Objectives

Greet the caller.

## Scope

{scope}

## Scope paths

- src/greet.py

## Requirements

{chr(10).join(requirements)}

## Business rules

{rules}

## Acceptance

{chr(10).join(acceptance)}

## Dependencies

None.

## Constraints

None.

## Open questions

- {question}

## Approval

Not approved.
"""


def report(extra=FULL):
    return native.assessment() + "\n\n" + extra


class ShapeTest(unittest.TestCase):
    """The delta rule is computed by the engine from two texts (REQ-002)."""

    def closure(self, base, target, origin=None):
        return review.closure(review.shape(base), review.shape(origin or base), review.shape(target))

    def test_a_change_of_one_requirement_names_the_closure(self):
        target = full_spec(requirements=[requirement(1, text="greeting function shall return hello."),
                                         requirement(2, text="greeting function shall not crash."),
                                         requirement(3, text="greeting function shall be fast."),
                                         requirement(4, "SHOULD", "greeting function shall be short.")])
        self.assertEqual(self.closure(full_spec(), target),
                         ["AC-001", "REQ-001", "REQ-002", "REQ-003", "REQ-004"])

    def test_a_changed_criterion_names_the_requirement_it_names(self):
        target = full_spec(acceptance=[criterion(1, "REQ-001", "Given a caller\nWhen it greets\nThen it gets hello"),
                                       criterion(2, "REQ-002"), criterion(3, "REQ-003"),
                                       criterion(4, "REQ-004", level="SHOULD")])
        self.assertEqual(self.closure(full_spec(), target), ["AC-001", "REQ-001"])

    def test_every_part_outside_the_identifiers_requires_a_full_review(self):
        for name, target in {"context": full_spec(context="Other."), "scope": full_spec(scope="Two."),
                             "rules": full_spec(rules="A rule.")}.items():
            with self.subTest(name=name), self.assertRaises(review.Gap):
                self.closure(full_spec(), target)

    def test_an_added_or_removed_identifier_requires_a_full_review(self):
        longer = full_spec(requirements=[requirement(n) for n in (1, 2, 3, 4, 5)],
                           acceptance=[criterion(n, f"REQ-{n:03d}") for n in (1, 2, 3, 4, 5)])
        with self.assertRaises(review.Gap):
            self.closure(full_spec(), longer)
        with self.assertRaises(review.Gap):
            self.closure(longer, full_spec())

    def test_a_weakened_or_removed_must_requires_a_full_review(self):
        weak = full_spec(requirements=[requirement(1, "SHOULD"), requirement(2, text="greeting function shall not crash."),
                                       requirement(3, text="greeting function shall be fast."),
                                       requirement(4, "SHOULD", "greeting function shall be short.")],
                         acceptance=[criterion(1, "REQ-001", level="SHOULD"), criterion(2, "REQ-002"),
                                     criterion(3, "REQ-003"), criterion(4, "REQ-004", level="SHOULD")])
        with self.assertRaisesRegex(review.Gap, "weakened"):
            self.closure(full_spec(), weak)

    def test_more_than_half_of_the_identifiers_requires_a_full_review(self):
        many = full_spec(requirements=[requirement(n, text="greeting function shall return " + str(n) + ".")
                                       for n in (1, 2, 3)] + [requirement(4, "SHOULD", "greeting function shall be other.")],
                         acceptance=[criterion(1, "REQ-001", "Given a\nWhen b\nThen c"), criterion(2, "REQ-002"),
                                     criterion(3, "REQ-003"), criterion(4, "REQ-004", level="SHOULD")])
        with self.assertRaisesRegex(review.Gap, "half"):
            self.closure(full_spec(), many)

    def test_equal_content_and_a_status_line_change_are_not_a_delta(self):
        with self.assertRaises(review.Gap):
            self.closure(full_spec(), full_spec(status="Refining"))

    def test_a_chain_is_measured_against_the_last_full_review(self):
        one = full_spec(requirements=[requirement(1, text="greeting function shall return a."),
                                      requirement(2, text="greeting function shall not crash."),
                                      requirement(3, text="greeting function shall be fast."),
                                      requirement(4, "SHOULD", "greeting function shall be short.")])
        two = full_spec(requirements=[requirement(1, text="greeting function shall return a."),
                                      requirement(2, text="greeting function shall return b."),
                                      requirement(3, text="greeting function shall be fast."),
                                      requirement(4, "SHOULD", "greeting function shall be short.")])
        three = full_spec(requirements=[requirement(n, text="greeting function shall return " + str(n) + ".")
                                        for n in (1, 2, 3)] + [requirement(4, "SHOULD", "greeting function shall be other.")],
                          acceptance=[criterion(1, "REQ-001", "Given a\nWhen b\nThen c"), criterion(2, "REQ-002"),
                                      criterion(3, "REQ-003"), criterion(4, "REQ-004", level="SHOULD")])
        self.closure(full_spec(), one)
        self.closure(one, two, origin=full_spec())  # two of eight identifiers changed since the origin... and no more
        with self.assertRaisesRegex(review.Gap, "half"):
            self.closure(two, three, origin=full_spec())


class RollbackTest(unittest.TestCase):
    def test_a_release_without_the_phase_fails_closed_on_a_run_in_it(self):
        import workflow
        state = {"entry": "spec", "phase": "spec-review"}
        before = workflow.definitions
        entries = json.loads(json.dumps(before()))
        entries["spec"]["phases"] = [p for p in entries["spec"]["phases"] if p["id"] != "spec-review"]
        workflow.definitions = lambda: entries  # what 2.0.1 reads
        try:
            with self.assertRaisesRegex(workflow.Refused, "unknown phase"):
                workflow.phase_of(state)
        finally:
            workflow.definitions = before


class Flow(delivery.DeliveryCase):
    """A full specification through the assessment, the mediation and the draft to the review phase."""

    def start(self):
        self.typed("v2-spec", "Greet the caller")

    def at_review(self, **spec):
        self.start()
        self.ok("spec", "new", "greeting", "--full", "--root", str(self.root))
        self.write(SPEC, full_spec(**spec))
        self.stop("analyst")
        self.stop("architect")
        self.flow("next")
        self.write("specs/001-greeting/mediation.json", json.dumps({
            "version": 1, "reports": self.flow("status")["assessments"],
            "questions": [{"id": "Q1", "result": "consensus", "decision": "Keep one greeting."}]}))
        self.flow("compare", "specs/001-greeting/mediation.json")
        self.flow("next")
        self.assertEqual(self.flow("next")["phase"], "spec-review")

    def reviewed(self, message=None, roles=("analyst", "architect")):
        for role in roles:
            self.stop(role, message or report())

    def edit(self, old, new):
        path = self.root / SPEC
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")

    def approve(self):
        return self.typed("v2-approve", "001-greeting " + self.digest())

    def ledger(self):
        files = sorted((self.env.home / "approvals").glob("*.reviews.json")) if hasattr(self.env, "home") else []
        return json.loads(files[0].read_text()) if files else []

    def approved(self):
        return self.status_line() == "Approved"


class GateTest(Flow):
    def test_a_full_specification_is_not_approved_without_a_review_of_both_roles(self):
        self.at_review()
        self.assertIn("analyst has no review", self.needs())
        self.assertIn("analyst has no review", self.flow_refused("next"))
        self.assertEqual(self.approve()["decision"], "block")
        self.assertFalse(self.approved())
        self.reviewed(roles=("analyst",))
        self.assertIn("architect has no review", self.flow_refused("next"))
        self.assertEqual(self.approve()["decision"], "block")

    def test_both_reviews_of_the_digest_allow_the_phase_and_the_typed_approval(self):
        self.at_review()
        self.reviewed()
        self.assertEqual(self.flow("next")["phase"], "approval")
        self.assertIn("/v2-approve 001-greeting", self.needs())
        self.approve()
        self.assertTrue(self.approved())
        self.assertEqual(self.flow("next")["status"], "completed")

    def test_a_change_after_the_review_needs_a_new_review_and_a_status_change_does_not(self):
        self.at_review()
        self.reviewed()
        self.edit("Status: Refining", "Status: Draft")
        self.assertEqual(self.flow("next")["phase"], "approval")
        self.edit("Greet the caller.", "Greet the caller politely.")
        self.assertEqual(self.approve()["decision"], "block")
        self.assertIn("has no review", self.needs())
        self.assertFalse(self.approved())
        self.reviewed()
        self.approve()
        self.assertTrue(self.approved())

    def test_a_whitespace_change_inside_a_line_invalidates_the_review(self):
        self.at_review()
        self.reviewed()
        self.edit("Greet the caller.", "Greet  the caller.")
        self.assertEqual(self.approve()["decision"], "block")
        self.assertFalse(self.approved())

    def test_a_reduced_specification_needs_no_review(self):
        self.typed("v2-spec", "Greet the caller")
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write(SPEC, native.reduced_spec("001-greeting"))
        self.stop("analyst")
        self.stop("architect")
        self.flow("next")
        self.write("specs/001-greeting/mediation.json", json.dumps({
            "version": 1, "reports": self.flow("status")["assessments"],
            "questions": [{"id": "Q1", "result": "consensus", "decision": "Keep one greeting."}]}))
        self.flow("compare", "specs/001-greeting/mediation.json")
        self.flow("next")
        self.assertEqual(self.flow("next")["phase"], "spec-review")
        self.assertEqual(self.flow("next")["phase"], "approval")
        self.approve()
        self.assertTrue(self.approved())

    def test_the_two_records_are_distinct_agents_of_one_run_and_one_brief(self):
        self.at_review()
        self.reviewed()
        records = review_records(self)
        self.assertEqual({r["role"] for r in records}, {"analyst", "architect"})
        self.assertEqual(len({r["agent_id"] for r in records}), 2)
        self.assertEqual(len({(r["run"], r["brief"], r["policy"]) for r in records}), 1)
        self.assertEqual(self.state()["comparison"]["brief"], records[0]["brief"])
        self.assertTrue(all(review.valid(r) for r in records))
        self.assertNotIn("report", json.dumps(records))

    def test_a_record_that_was_changed_outside_the_engine_is_not_evidence(self):
        self.at_review()
        self.reviewed()
        path = ledger_path(self)
        rows = json.loads(path.read_text())
        rows[0]["digest"] = "0" * 64
        path.write_text(json.dumps(rows))
        self.assertIn("has no review", self.needs() + self.flow_refused("next"))


class DeltaTest(Flow):
    def second_digest(self):
        return self.digest()

    def test_a_delta_review_after_a_full_review_is_recorded_and_covers_the_closure(self):
        self.at_review()
        self.reviewed()
        first = self.digest()
        self.edit("The greeting function shall return hi.", "The greeting function shall return hello.")
        ids = ["AC-001", "REQ-001", "REQ-002", "REQ-003", "REQ-004"]
        delta = "```json\n" + json.dumps({"spec_review": {"mode": "delta", "base": first, "covered": ids}}) + "\n```"
        self.reviewed(report(delta))
        kinds = {(r["role"], r["kind"]) for r in review_records(self) if r["digest"].startswith(self.digest())}
        self.assertEqual(kinds, {("analyst", "delta"), ("architect", "delta")})
        self.assertEqual(self.flow("next")["phase"], "approval")

    def test_a_delta_review_is_refused_when_the_closure_is_not_cited_or_the_base_is_unknown(self):
        self.at_review()
        self.reviewed()
        first = self.digest()
        self.edit("The greeting function shall return hi.", "The greeting function shall return hello.")
        cases = {"short": {"mode": "delta", "base": first, "covered": ["REQ-001"]},
                 "unknown base": {"mode": "delta", "base": "0" * 64, "covered": ["REQ-001"]},
                 "bad mode": {"mode": "partial"}}
        for name, body in cases.items():
            with self.subTest(name=name):
                ids = self.launch("analyst", turn=name)
                self.stopped(ids, report("```json\n" + json.dumps({"spec_review": body}) + "\n```"))
                self.result(ids)
                self.assertEqual([r for r in review_records(self) if r["digest"].startswith(self.digest())], [])
                self.assertIn("rejected", [row["event"] for row in self.state()["history"]])

    def test_a_delta_review_is_refused_after_a_change_outside_the_identifiers(self):
        self.at_review()
        self.reviewed()
        first = self.digest()
        self.edit("One function.", "Two functions.")
        body = {"mode": "delta", "base": first, "covered": ["REQ-001", "REQ-002", "REQ-003", "REQ-004", "AC-001",
                                                           "AC-002", "AC-003", "AC-004"]}
        self.stop("analyst", report("```json\n" + json.dumps({"spec_review": body}) + "\n```"))
        self.assertEqual([r for r in review_records(self) if r["digest"].startswith(self.digest())], [])
        self.assertIn("full review", json.dumps(self.state()["tickets"][-1]["reason"]))


class BriefTest(Flow):
    def test_the_brief_is_fixed_at_the_first_launch_and_a_changed_policy_rejects_a_report(self):
        self.at_review()
        basis = {k: self.state()["comparison"][k] for k in ("brief", "policy")}
        self.reviewed(roles=("analyst",))
        state = self.state()
        ticket = self.launch("architect")
        state = self.state()
        self.assertEqual(state["tickets"][-1]["inputs"]["brief"], basis["brief"])
        self.assertEqual(state["tickets"][-1]["inputs"]["policy"], basis["policy"])

    def test_a_report_with_another_brief_is_rejected_and_names_the_digest(self):
        self.at_review()
        ids = self.launch("analyst", turn="other")
        state = self.state()
        state["tickets"][-1]["inputs"]["brief"] = "f" * 64
        (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
        self.typed("v2-resume", "reconcile")
        ids2 = dict(ids)
        self.stopped(ids2, report())
        self.result(ids2)
        self.assertEqual(review_records(self), [])


class OwnerTest(Flow):
    """Evidence belongs to the digest and the run, not to the owner session (spec 002 and spec 004)."""

    def attested(self, session, name, args=""):
        return self.hook("command", session_id=session, command_name=name, command_args=args,
                         hook_event_name="UserPromptExpansion", expansion_type="slash_command")

    def start(self):
        self.attested("s1", "v2-spec", "Greet the caller")

    def test_a_review_report_of_the_previous_owner_is_not_recorded_after_a_takeover(self):
        self.at_review()
        ids = self.launch("analyst", turn="owner")
        self.attested("s2", "v2-resume")
        self.stopped(ids, report())
        self.result(ids)
        self.assertEqual(review_records(self), [])

    def test_a_review_recorded_before_a_takeover_still_counts_for_the_digest(self):
        self.at_review()
        self.reviewed()
        self.attested("s2", "v2-resume")
        self.assertEqual(len(review_records(self)), 2)
        self.assertEqual(review.coverage(review_records(self), "001-greeting", review_records(self)[0]["digest"]), [])


class PathTest(Flow):
    def test_the_initial_request_basis_and_a_direct_call_do_not_replace_the_review(self):
        import workflow
        self.at_review()
        for basis in ("command", "initial-request"):
            with self.subTest(basis=basis), self.assertRaisesRegex(workflow.Refused, "was not reviewed"):
                workflow.approve_spec(self.root, "001-greeting", self.digest(), session_id="x", basis=basis)
        self.assertFalse(self.approved())

    def test_a_typed_approval_with_no_run_needs_the_review_too(self):
        self.at_review()
        self.typed("v2-stop", "pause")
        self.assertEqual(self.approve()["decision"], "block")
        self.assertFalse(self.approved())

    def test_the_status_names_the_missing_review(self):
        self.at_review()
        self.assertIn("analyst has no review", " ".join(self.flow("status")["review"]))
        self.reviewed()
        self.assertEqual(self.flow("status")["review"], "both roles reviewed the current digest")


class LegacyTest(Flow):
    def test_an_approved_full_specification_keeps_its_approval_and_is_not_marked_reviewed(self):
        self.at_review()
        self.reviewed()
        self.approve()
        self.assertTrue(self.approved())
        path = ledger_path(self)
        path.unlink()
        self.assertTrue(self.approved())
        self.assertIn("has no review", " ".join(self.flow("status")["review"]))
        self.assertTrue(any(a["spec_id"] == "001-greeting" for a in json.loads(self.approvals_text())))

    def approvals_text(self):
        files = [f for f in (self.env.base / "home" / "approvals").glob("*.json") if "reviews" not in f.name]
        return files[0].read_text() if files else "[]"


def ledger_path(case):
    import workflow
    return workflow._review_path(case.root)


def review_records(case):
    path = ledger_path(case)
    return json.loads(path.read_text()) if path.is_file() else []


if __name__ == "__main__":
    unittest.main()
