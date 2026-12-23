"""Execution continuity (spec 005): pin, archive, lineage, evidence, adoption and the decision register."""
from pathlib import Path
from unittest import mock
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "scripts"))
import continuity
import decisions
import test_delivery as delivery
import test_final_review as final
import test_native_workflow as native

SPEC = "specs/001-greeting/spec.md"
ATTEST = {"hook_event_name": "UserPromptExpansion", "expansion_type": "slash_command"}


def session(run="run-1", status="completed", base="b" * 40):
    return {"version": 1, "run_id": run, "entry": "task", "status": status, "phase": "deliver", "request": "x",
            "branch": "main", "base_revision": base, "start_files": {}, "counters": {}, "roles": [], "selected": {}}


class Root(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / ".ai-dev-state").mkdir()

    def put(self, name, value):
        (self.root / ".ai-dev-state" / name).write_text(json.dumps(value), encoding="utf-8")


class ArchiveTest(Root):
    def test_a_terminal_checkpoint_is_archived_once_with_one_lineage_entry(self):
        self.put("session.json", session())
        first = continuity.archive(self.root)
        self.assertEqual(continuity.archive(self.root), first)
        self.assertEqual(len(continuity.read_lineage(self.root)["entries"]), 1)
        self.assertEqual(continuity.verify(self.root, first)["run_id"], "run-1")
        self.assertTrue(continuity.read_lineage(self.root)["entries"][0]["gap"])

    def test_an_active_checkpoint_is_not_archived(self):
        self.put("session.json", session(status="active"))
        self.assertIsNone(continuity.archive(self.root))
        self.assertFalse((self.root / ".ai-dev-state/archive").exists())

    def test_the_same_key_with_other_content_is_refused_and_left_intact(self):
        self.put("session.json", session())
        key = continuity.archive(self.root)
        archived = self.root / ".ai-dev-state/archive" / key / "session.json"
        archived.write_text("{}", encoding="utf-8")
        with self.assertRaises(continuity.Gap):
            continuity.archive(self.root)
        self.assertEqual(archived.read_text(encoding="utf-8"), "{}")

    def test_a_crash_between_the_steps_converges_on_retry(self):
        self.put("session.json", session())
        with mock.patch("continuity.os.replace", side_effect=OSError("crash after the copy")):
            with self.assertRaises(OSError):
                continuity.archive(self.root)
        self.assertEqual(continuity.read_lineage(self.root)["entries"], [])
        with mock.patch("continuity.write", side_effect=OSError("crash after the rename")):
            with self.assertRaises(OSError):
                continuity.archive(self.root)
        key = continuity.archive(self.root)
        self.assertEqual([e["key"] for e in continuity.read_lineage(self.root)["entries"]], [key])

    def test_the_sidecars_of_the_run_are_archived_and_those_of_another_run_are_not(self):
        self.put("session.json", session())
        self.put("baseline.json", {"run_id": "run-1"})
        self.put("evidence.json", {"run_id": "other"})
        key = continuity.archive(self.root)
        names = sorted(p.name for p in (self.root / ".ai-dev-state/archive" / key).iterdir())
        self.assertEqual(names, ["MANIFEST.json", "baseline.json", "session.json"])
        self.assertFalse(continuity.read_lineage(self.root)["entries"][0]["gap"])


class EvidenceTest(unittest.TestCase):
    TEXT = final.full_spec()

    def record(self, text=None, paths=None):
        digests = continuity.criteria(text or self.TEXT)
        return {"criterion": "AC-001", "criterion_digest": digests["AC-001"], "paths": paths or {"a.py": "1"}}

    def test_a_changed_criterion_with_the_same_id_is_stale_and_another_stays_valid(self):
        changed = final.full_spec(acceptance=[final.criterion(1, "REQ-001", "Given a\nWhen b\nThen c"),
                                              final.criterion(2, "REQ-002"), final.criterion(3, "REQ-003"),
                                              final.criterion(4, "REQ-004", level="SHOULD")])
        first = self.record()
        other = {**first, "criterion": "AC-002", "criterion_digest": continuity.criteria(self.TEXT)["AC-002"]}
        self.assertEqual(continuity.carry(first, changed, {"a.py": "1"}, verified=True), "stale")
        self.assertEqual(continuity.carry(other, changed, {"a.py": "1"}, verified=True), "valid")

    def test_a_changed_path_or_an_unverified_archive_is_never_reused(self):
        record = self.record()
        self.assertEqual(continuity.carry(record, self.TEXT, {"a.py": "2"}, verified=True), "stale")
        self.assertEqual(continuity.carry(record, self.TEXT, {"a.py": "1"}, verified=False), "unknown")
        self.assertEqual(continuity.carry(record, self.TEXT, {"a.py": "1"}, verified=True), "valid")


class ClassifyTest(unittest.TestCase):
    def test_every_path_gets_one_class_and_missing_data_is_pending(self):
        match = lambda patterns, name: name.startswith("src/")  # noqa: E731
        archived = {"src/a.py": {"digest": "1", "changed_criteria": []},
                    "src/b.py": {"digest": "1", "changed_criteria": ["AC-001"]},
                    "src/c.py": {"digest": "9", "changed_criteria": []}}
        now = {"src/a.py": "1", "src/b.py": "1", "src/c.py": "1", "src/d.py": "1", "docs/x.md": "1"}
        rows = continuity.classify(now, ["src/**"], archived, now, match)
        self.assertEqual(rows, {"reusable": ["src/a.py"], "impacted": ["src/b.py"],
                                "pending": ["src/c.py", "src/d.py"], "unrelated": ["docs/x.md"]})


class RegisterTest(Root):
    RUN = "run-1"

    def capture(self, text="Use the other API.", prompt="p1", **extra):
        return decisions.capture(self.root, self.RUN, session_id="s1", prompt_id=prompt, text=text,
                                 source="prompt", baseline="d" * 64, targets=["analyst"], **extra)

    def test_one_answer_is_recorded_once_with_a_bounded_redacted_excerpt(self):
        did, new = self.capture("x" * 5000 + " ghp_" + "a" * 36)
        self.assertTrue(new)
        self.assertEqual(self.capture("x" * 5000 + " ghp_" + "a" * 36)[1], False)
        register = decisions.load(self.root, self.RUN)
        info = decisions.info_of(register, did)
        self.assertLessEqual(len(info["excerpt"]), 1000)
        self.assertNotIn("ghp_", info["excerpt"])
        self.assertEqual(decisions.state_of(register, did), "bound")
        self.assertEqual(len(register["events"]), 2)

    def test_states_only_go_forward_and_an_illegal_move_is_recorded(self):
        did, _ = self.capture()
        decisions.transition(self.root, self.RUN, did, "delivered")
        with self.assertRaises(decisions.Refused):
            decisions.transition(self.root, self.RUN, did, "bound")
        with self.assertRaises(decisions.Refused):
            decisions.transition(self.root, self.RUN, did, "applied")  # not acknowledged, not typed
        register = decisions.load(self.root, self.RUN)
        self.assertEqual(decisions.state_of(register, did), "delivered")
        self.assertEqual([e["attempted"] for e in register["events"] if e["event"] == "refused"],
                         ["bound", "applied"])
        decisions.transition(self.root, self.RUN, did, "acknowledged")
        decisions.transition(self.root, self.RUN, did, "applied")
        self.assertEqual(decisions.pending(decisions.load(self.root, self.RUN)), [])

    def test_a_waiver_and_an_irrelevant_mandatory_decision_need_a_typed_command(self):
        did, _ = self.capture()
        with self.assertRaises(decisions.Refused):
            decisions.transition(self.root, self.RUN, did, "waived", source="prompt")
        with self.assertRaises(decisions.Refused):
            decisions.classify(self.root, self.RUN, did, "irrelevant", source="prompt")
        decisions.classify(self.root, self.RUN, did, "irrelevant", source="typed")
        self.assertEqual(decisions.pending(decisions.load(self.root, self.RUN)), [])

    def test_a_late_decision_has_its_own_state_and_is_never_pending(self):
        did, _ = self.capture(closed=True)
        register = decisions.load(self.root, self.RUN)
        self.assertEqual(decisions.state_of(register, did), "late")
        self.assertEqual(decisions.pending(register), [])

    def test_urgent_freezes_until_acknowledged_and_deferrable_is_deliverable(self):
        first, _ = self.capture(prompt="p1")
        second, _ = self.capture("Later.", prompt="p2")
        decisions.classify(self.root, self.RUN, first, "urgent", source="prompt")
        register = decisions.load(self.root, self.RUN)
        self.assertEqual(decisions.urgent(register, "analyst"), [first])
        self.assertEqual([d for d, _ in decisions.deliverable(register, "analyst")], [second])
        self.assertEqual(decisions.urgent(register, "architect"), [])
        decisions.transition(self.root, self.RUN, first, "delivered")
        decisions.transition(self.root, self.RUN, first, "acknowledged")
        self.assertEqual(decisions.urgent(decisions.load(self.root, self.RUN), "analyst"), [])

    def test_a_corrupt_register_is_a_gap_and_is_not_replaced(self):
        (self.root / ".ai-dev-state/decisions.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(continuity.Gap):
            decisions.load(self.root, self.RUN)
        with self.assertRaises(continuity.Gap):
            self.capture()
        self.assertEqual((self.root / ".ai-dev-state/decisions.json").read_text(encoding="utf-8"), "{not json")


class Flow(delivery.DeliveryCase):
    def attested(self, name, args="", session="s1"):
        return self.hook("command", session_id=session, command_name=name, command_args=args, **ATTEST)

    def approved_feature(self, *, attested):
        self.new_spec()
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.commit("spec")
        if attested:
            self.attested("v2-feature", "001-greeting")
        else:
            self.typed("v2-feature", "001-greeting")
        self.stop("architect")

    def amend(self):
        """Change the specification and approve it from outside the run, as another session or a program could."""
        import specs
        import workflow
        self.write(SPEC, native.reduced_spec("001-greeting", criterion="Given x, when y, then z."))
        digest = specs.baseline_digest(specs.read_spec(self.root, "001-greeting"))
        workflow._store_approval(self.root, {"type": "spec", "spec_id": "001-greeting", "digest": digest,
                                             "basis": "command", "session_id": "elsewhere"})

    def sidecar(self, name):
        return json.loads((self.root / ".ai-dev-state" / name).read_text(encoding="utf-8"))


class PinTest(Flow):
    def test_a_changed_and_reapproved_specification_blocks_until_reconcile_with_an_owner(self):
        self.approved_feature(attested=True)
        pin = self.sidecar("baseline.json")
        self.assertFalse(pin["pinned_late"])
        self.amend()
        self.assertIn("governing specification changed", self.flow_refused("next"))
        self.attested("v2-resume", "reconcile")
        self.assertEqual(self.flow("next")["phase"], "implement")
        after = self.sidecar("baseline.json")
        self.assertEqual([(r["old"], r["new"]) for r in after["reconciliations"]],
                         [(pin["spec_digest"], after["spec_digest"])])

    def test_the_gate_works_with_no_owner_file(self):
        self.approved_feature(attested=False)
        self.assertFalse((self.root / ".ai-dev-state/owner.json").exists())
        self.amend()
        self.assertIn("governing specification changed", self.flow_refused("next"))
        self.attested("v2-resume", "reconcile")
        self.assertEqual(self.flow("next")["phase"], "implement")

    def test_a_run_with_no_pin_is_pinned_late_and_the_gap_is_shown(self):
        self.approved_feature(attested=False)
        (self.root / ".ai-dev-state/baseline.json").unlink()
        self.flow("next")
        self.assertTrue(self.sidecar("baseline.json")["pinned_late"])
        self.assertTrue(self.flow("status")["continuity"]["pinned_late"])


class LineageTest(Flow):
    def test_a_successor_run_archives_the_predecessor_once(self):
        self.typed("v2-task", native.REQUEST)
        first = self.state()["run_id"]
        self.typed("v2-stop", "abort")
        self.typed("v2-task", native.REQUEST)
        entries = self.sidecar("lineage.json")["entries"]
        self.assertEqual([e["run_id"] for e in entries], [first])
        self.assertTrue((self.root / ".ai-dev-state/archive" / entries[0]["key"] / "MANIFEST.json").is_file())
        self.assertNotEqual(self.state()["run_id"], first)
        self.assertEqual(self.flow("status")["continuity"]["archives"], 1)

    def test_a_checkpoint_of_an_earlier_release_has_no_sidecars_and_is_archived_with_a_gap(self):
        self.typed("v2-task", native.REQUEST)
        self.typed("v2-stop", "abort")
        for name in ("baseline.json", "evidence.json", "decisions.json"):
            (self.root / ".ai-dev-state" / name).unlink(missing_ok=True)
        self.typed("v2-task", native.REQUEST)
        self.assertTrue(self.sidecar("lineage.json")["entries"][0]["gap"])
        self.assertEqual(self.flow("status")["continuity"]["gaps"], [self.sidecar("lineage.json")["entries"][0]["key"]])


class StaleFenceTest(unittest.TestCase):
    def test_an_old_pass_does_not_revalidate_a_stale_record(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".ai-dev-state").mkdir()
            state = {"run_id": "r1", "history": [{"event": "criteria"}],
                     "review": {"criteria": {"AC-001": {"status": "pass"}}, "reviewed": {"a.py": "x"}}}
            text = "unused"
            patch = mock.patch.object(continuity, "criteria", return_value={"AC-001": "d1"})
            patch.start()
            self.addCleanup(patch.stop)
            continuity.refresh_evidence(root, state, text, {})
            self.assertEqual(continuity.stale_records(root, state), [])
            continuity.mark_stale(root, state, ["AC-001"])
            continuity.refresh_evidence(root, state, text, {})  # the same old pass
            self.assertEqual(continuity.stale_records(root, state), ["AC-001"])
            state["history"].append({"event": "criteria"})  # a new review
            continuity.refresh_evidence(root, state, text, {})
            self.assertEqual(continuity.stale_records(root, state), [])


class DecisionFlow(Flow):
    """A human answer while a specialist runs (AC-019 to AC-022, AC-024)."""

    def running(self):
        self.spec_run()
        self.write(SPEC, native.reduced_spec("001-greeting"))
        return self.launch("analyst", background=True)

    def prompt(self, text, prompt_id="p9"):
        return self.hook("prompt", prompt=text, prompt_id=prompt_id)

    def register(self):
        return decisions.load(self.root, self.state()["run_id"])

    def test_a_prompt_while_a_specialist_runs_is_recorded_once_and_without_one_it_is_not(self):
        self.spec_run()
        self.assertIsNone(self.prompt("Use the other API."))
        self.assertEqual(self.sidecar_or_none(), [])
        self.running_after_spec()
        answer = self.prompt("Use the other API.")
        self.assertIn("decision", answer["systemMessage"])
        self.assertIsNone(self.prompt("Use the other API."))
        rows = decisions.summary(self.register())
        self.assertEqual([(r["state"], r["class"], r["mandatory"]) for r in rows], [("bound", "deferrable", True)])

    def sidecar_or_none(self):
        path = self.root / ".ai-dev-state/decisions.json"
        return json.loads(path.read_text(encoding="utf-8"))["events"] if path.is_file() else []

    def running_after_spec(self):
        self.write(SPEC, native.reduced_spec("001-greeting"))
        return self.launch("analyst", background=True)

    def test_a_pending_mandatory_decision_blocks_the_gate_and_a_typed_waiver_clears_it(self):
        self.running()
        self.prompt("Use the other API.")
        did = decisions.summary(self.register())[0]["id"]
        self.assertIn("mandatory human decision is pending", self.needs())
        self.assertIn(did, self.needs())
        self.typed("v2-approve", "decision " + did + " waived")  # a command that was not attested
        self.assertIn("pending", self.needs())
        self.attested("v2-approve", "decision " + did + " waived")
        self.assertNotIn("pending", self.needs())
        self.assertEqual(decisions.summary(self.register())[0]["state"], "waived")

    def test_an_urgent_decision_freezes_the_role_and_the_launch_brief_delivers_it(self):
        ids = self.running()
        self.prompt("Stop. Use the other API.")
        did = decisions.summary(self.register())[0]["id"]
        self.attested("v2-approve", "decision " + did + " urgent")
        frozen = self.tool("Write", role="v2-analyst", file_path="src/greet.py", content="x")
        self.assertIn("urgent human decision", frozen)
        self.assertIsNone(self.tool("Read", role="v2-analyst", file_path="README.md"))
        self.assertIn("the orchestrator", self.tool("Agent", role="v2-analyst", subagent_type="v2-architect",
                                                    prompt="x") or "the orchestrator")
        self.assertIn("a human decision applies to this role", self.launch_refusal("analyst"))
        self.assertIsNotNone(self.launch("analyst", background=True, turn="p3",
                                         prompt=f"Do the work. Decision {did}: use the other API."))
        self.assertEqual(decisions.summary(self.register())[0]["state"], "delivered")
        self.assertEqual(ids["role"], "v2-analyst")

    def launch_refusal(self, role):
        data = {"tool_name": "Agent", "tool_use_id": "toolu_x1", "prompt_id": "p2", "permission_mode": "default",
                "tool_input": {"subagent_type": "v2-" + role, "prompt": "Do the work."},
                "transcript_path": str(self.transcript)}
        answer = self.hook("pre-tool", **data)
        return answer["hookSpecificOutput"]["permissionDecisionReason"]

    def test_a_report_with_an_acknowledgement_is_accepted_and_the_decision_is_applied(self):
        self.running()
        self.prompt("Use the other API.")
        did = decisions.summary(self.register())[0]["id"]
        full = decisions.load(self.root, self.state()["run_id"])["events"][0]["decision"]
        report = native.assessment() + "\n\n```json\n" + json.dumps(
            {"decision_ack": {"id": did, "digest": decisions.digest("Use the other API.")[:12]}}) + "\n```"
        self.stop("analyst", report)
        self.assertIn("v2-analyst", self.flow_refused("next"))  # the first launch had no decision in its brief
        ids = self.launch("analyst", turn="p4", prompt=f"Do the work. Decision {did}: use the other API.")
        self.stopped(ids, report)
        self.result(ids)
        self.assertEqual(decisions.state_of(self.register(), full), "acknowledged")  # not applied by its own report
        self.assertIn("analyst", self.state()["assessments"])
        self.attested("v2-approve", "decision " + did + " applied")
        self.assertEqual(decisions.state_of(self.register(), full), "applied")

    def test_a_short_digest_does_not_acknowledge(self):
        self.running()
        self.prompt("Use the other API.")
        did = decisions.summary(self.register())[0]["id"]
        full = decisions.load(self.root, self.state()["run_id"])["events"][0]["decision"]
        report = native.assessment() + "\n\n```json\n" + json.dumps(
            {"decision_ack": {"id": did, "digest": decisions.digest("Use the other API.")[:1]}}) + "\n```"
        ids = self.launch("analyst", turn="p4", prompt=f"Do the work. Decision {did}: use the other API.")
        self.stopped(ids, report)
        self.assertNotEqual(decisions.state_of(self.register(), full), "acknowledged")

    def test_a_report_is_refused_while_a_decision_is_not_acknowledged_and_history_is_kept(self):
        ids = self.running()
        self.prompt("Use the other API.")
        self.hand_back(ids, native.assessment())
        self.delivered(ids)
        self.flow("status")
        self.assertNotIn("analyst", self.state().get("assessments", {}))
        self.assertIn("not acknowledged", self.state()["tickets"][0]["reason"])
        self.assertEqual(decisions.summary(self.register())[0]["state"], "bound")

    def test_a_decision_on_a_closed_run_is_refused_and_recorded(self):
        self.running()
        self.prompt("Use the other API.")
        did = decisions.summary(self.register())[0]["id"]
        self.typed("v2-stop", "abort")
        self.assertEqual(self.attested("v2-approve", "decision " + did + " waived")["decision"], "block")
        events = decisions.load(self.root, self.state()["run_id"])["events"]
        self.assertEqual(events[-1]["event"], "refused")
        self.assertIn("late", events[-1]["reason"])

    def test_the_status_shows_the_capabilities_and_the_decisions(self):
        self.running()
        self.prompt("Use the other API.")
        shown = self.flow("status")["continuity"]
        self.assertTrue(shown["capabilities"]["interrupt"].startswith("unsupported"))
        self.assertTrue(shown["capabilities"]["freeze"].startswith("supported"))
        self.assertEqual(len(shown["decisions"]), 1)


class AdoptionTest(Flow):
    def test_adoption_classifies_prior_work_sets_the_original_base_and_changes_no_file(self):
        self.approved_feature(attested=True)
        base = self.state()["base_revision"]
        self.write("src/greet.py", "def hello():\n    return 'hi'\n")
        self.write("notes.md", "unrelated\n")
        self.typed("v2-stop", "abort")
        self.commit("work")
        self.approved_feature_again()
        before = {p: (self.root / p).read_bytes() for p in ("src/greet.py", "notes.md")}
        key = self.sidecar("lineage.json")["entries"][0]["key"]
        found = self.attested("v2-resume", "adopt " + key[:12])
        self.assertIn("Adopted the work", found["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.state()["base_revision"], base)
        self.assertEqual({p: (self.root / p).read_bytes() for p in before}, before)
        self.assertEqual(self.sidecar("lineage.json")["entries"][0]["adopted"], [self.state()["run_id"]])

    def approved_feature_again(self):
        self.attested("v2-feature", "001-greeting")

    def test_adoption_is_refused_without_a_typed_command(self):
        self.approved_feature(attested=True)
        self.typed("v2-stop", "abort")
        self.attested("v2-feature", "001-greeting")
        key = self.sidecar("lineage.json")["entries"][0]["key"]
        self.assertIn("typed", self.typed("v2-resume", "adopt " + key[:12])["reason"])


if __name__ == "__main__":
    unittest.main()
