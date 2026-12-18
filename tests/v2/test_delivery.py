"""Delivery of role reports (F-04; REQ-005, REQ-008): authorization and confirmation."""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_native_workflow as native


class DeliveryCase(native.Project):
    def spec_run(self):
        self.typed("v2-spec", "Greet the caller")
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))

    def review_run(self):
        self.write("src/greet.py", "def hello():\n    return 'hi'\n")
        self.commit("feat: greet")
        self.typed("v2-review", "main")

    def needs(self):
        return " | ".join(self.flow("status")["needs"])

    def accepted(self):
        return sorted(t["role"] for t in self.state().get("tickets", []) if t["status"] == "accepted")


class AuthorizationTest(DeliveryCase):
    def test_only_the_launched_role_hands_back(self):
        self.spec_run()
        ids = self.launch("analyst")
        self.assertIsNone(self.hand_back(ids, "report"))
        stranger = {**ids, "agent": "agent-unknown"}
        self.assertIn("did not", self.hand_back(stranger, "x").replace("not a role that this run launched", "did not"))
        self.assertIn("does not match", self.hand_back({**ids, "role": "v2-architect"}, "x"))
        # The orchestrator has no agent type: deny by default stays.
        self.assertIn("deny by default", self.tool("SubagentHandback", message="x"))
        self.assertIn("deny by default", self.tool("SendMessage", role="v2-analyst", to="a", message="x"))

    def test_other_phase_and_superseded_launch_are_refused(self):
        self.spec_run()
        first = self.launch("analyst", background=True, turn="p1")
        self.launch("analyst", background=True, turn="p2")
        self.assertIn("supersedes", self.hand_back(first, "late"))
        self.flow("block", "stop here")
        state = self.state()
        state["phase"] = "draft"
        (self.root / ".ai-dev-state/session.json").write_text(json.dumps(state), encoding="utf-8")
        ids = dict(first, agent=self.state()["tickets"][-1]["agent"])
        self.assertIn("assess phase", self.hand_back(ids, "x"))

    def test_no_run_means_no_restriction(self):
        self.assertIsNone(self.launch("analyst") and None)
        self.assertIsNone(self.tool("Agent", subagent_type="general-purpose", prompt="x", run_in_background=True))
        self.assertIsNone(self.tool("SubagentHandback", role="general-purpose", message="x"))
        self.assertFalse((self.root / ".ai-dev-state/session.json").exists())


class ConfirmationTest(DeliveryCase):
    def test_successful_handback_alone_releases_nothing(self):
        self.review_run()
        ids = self.launch("reviewer", background=True)
        self.hand_back(ids, native.review())
        self.assertNotIn("review", self.state())
        self.assertIn("not confirmed", self.needs())
        self.assertIn("v2-reviewer", self.flow_refused("next"))

    def test_transcript_record_confirms_a_background_report(self):
        self.review_run()
        ids = self.launch("reviewer", background=True)
        self.hand_back(ids, native.review())
        self.delivered(ids)
        self.assertEqual(self.flow("next")["status"], "completed")

    def test_foreground_result_confirms(self):
        self.review_run()
        ids = self.launch("reviewer")
        self.hand_back(ids, native.review())
        self.assertNotIn("review", self.state())  # provisional
        self.result(ids, handback="send", handbackReport={"text": "x", "toolUseId": "toolu_hb_" + ids["agent"]})
        self.assertEqual(self.accepted(), ["reviewer"])

    def test_warned_withheld_mismatched_and_imitated_confirmations_do_not_count(self):
        self.review_run()
        for case in ("flagged", "note", "other-call", "typed", "sidechain", "withheld"):
            with self.subTest(case=case):
                ids = self.launch("reviewer", background=case != "withheld", turn=case)
                self.hand_back(ids, native.review())
                if case == "flagged":
                    self.delivered(ids, flagged=True)
                elif case == "note":
                    self.delivered(ids, handbackNote="SECURITY WARNING")
                elif case == "other-call":
                    self.delivered(ids, call="toolu_other")
                elif case == "typed":
                    text = json.dumps({"kind": "peer", "handback": True, "senderTaskId": ids["agent"],
                                       "handbackToolUseId": "toolu_hb_" + ids["agent"]})
                    with self.transcript.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps({"type": "user", "message": {"content": text}}) + "\n")
                elif case == "sidechain":
                    origin = {"kind": "peer", "handback": True, "senderTaskId": ids["agent"],
                              "handbackToolUseId": "toolu_hb_" + ids["agent"]}
                    with self.transcript.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps({"type": "user", "isSidechain": True, "origin": origin}) + "\n")
                else:
                    self.result(ids, handback="withheld")
                self.flow("status")
                self.assertNotIn("review", self.state())

    def test_stop_text_in_auto_mode_is_never_a_report(self):
        self.review_run()
        ids = self.launch("reviewer", background=True)
        self.stopped(ids, native.review(), mode="auto")  # text before the harness asks for the handback
        self.assertNotIn("review", self.state())
        self.hand_back(ids, native.review())
        self.stopped(ids, None, mode="auto")
        self.delivered(ids)
        self.flow("status")
        self.assertIn("review", self.state())

    def test_unknown_mode_fails_closed(self):
        self.review_run()
        ids = self.launch("reviewer", background=True)
        self.stopped(ids, native.review(), mode="somethingNew")
        self.assertNotIn("review", self.state())

    def test_attempt_without_success_does_not_count(self):
        self.review_run()
        ids = self.launch("reviewer", background=True)
        self.hand_back(ids, native.review(), success=False)
        self.delivered(ids)
        self.stopped(ids, "refused", mode="auto")
        self.flow("status")
        self.assertNotIn("review", self.state())

    def test_parallel_roles_and_wrong_order_binding(self):
        self.spec_run()
        analyst = self.launch("analyst", background=True)
        architect = self.launch("architect", background=True)
        self.assertIsNotNone(analyst and architect)
        for ids, text in ((architect, native.assessment("architect view")), (analyst, native.assessment("analyst view"))):
            self.assertIsNone(self.hand_back(ids, text))
            self.delivered(ids)
        self.flow("status")
        self.assertEqual(self.accepted(), ["analyst", "architect"])

    def test_launch_result_corrects_a_binding_made_by_order(self):
        self.review_run()
        first = {"role": "v2-reviewer", "call": "toolu_a", "agent": "agent-b"}
        second = {"role": "v2-reviewer", "call": "toolu_b", "agent": "agent-a"}
        for call in ("toolu_a", "toolu_b"):
            self.assertIsNone(self.hook("pre-tool", tool_name="Agent", tool_use_id=call, prompt_id="p1",
                                        permission_mode="default",
                                        tool_input={"subagent_type": "v2-reviewer", "prompt": "review"}))
        for agent in ("agent-a", "agent-b"):  # SubagentStart arrives in the other order
            self.hook("subagent-start", agent_type="v2-reviewer", agent_id=agent, prompt_id="p1")
        self.result(first, status="async_launched")
        self.result(second, status="async_launched")
        rows = {t["call"]: (t["agent"], t["launched"]) for t in self.state()["tickets"]}
        self.assertEqual(rows, {"toolu_a": ("agent-b", True), "toolu_b": ("agent-a", True)})


if __name__ == "__main__":
    unittest.main()
