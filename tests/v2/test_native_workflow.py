"""The workflow entry path as the harness drives it: hook events, then `ai-dev flow`.

Deterministic evidence only. No model runs here; role results are scripted hook events.
"""
from pathlib import Path
from unittest import mock
import io
import json
import os
import shlex
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import ROOT, Cli, ai_dev

VERSION = "2.0.0-dev"
REQUEST = ("Add a greeting in src/greet.py. Requirements: When hello is called, the greet module shall return hi. "
           "Acceptance: Given the greet module, when hello is called, then it returns hi.")
CRITERION = "Given the greet module, when hello is called, then it returns hi."


def reduced_spec(spec_id, *, criterion=CRITERION, scope="src/greet.py", question="none"):
    return f"""# Greeting

Spec: {spec_id}
Kind: reduced
Status: Draft

## Objectives

Greet the caller.

## Scope

One function.

## Scope paths

- {scope}

## Requirements

- REQ-001 [MUST]: When hello is called, the greet module shall return hi.

## Acceptance

- AC-001 [MUST] (REQ-001): {criterion}

## Plan

One slice.

## Checklist

## Open questions

- {question}

## Evidence
"""


def review(findings=(), status="pass"):
    value = {"review": {"findings": list(findings),
                        "criteria": [{"id": "AC-001", "status": status, "reference": "src/greet.py:1"}]}}
    return "Reviewed.\n\n```json\n" + json.dumps(value) + "\n```"


def finding(name="F-1", level="must", severity="high", status="open", location="src/greet.py:1"):
    return {"id": name, "severity": severity, "level": level, "rule": "REQ-001", "location": location,
            "evidence": "observed", "correction": "fix it", "status": status}


def assessment(text="The greeting returns hi."):
    """A report that meets the assessment contract. `text` is kept for the independence check."""
    value = {"assessment": {"outcome": "findings", "items": [text]}}
    return text + "\n\n```json\n" + json.dumps(value) + "\n```"


class Project(unittest.TestCase):
    CHECK = "import sys; sys.path.insert(0, 'src'); import greet; assert greet.hello() == 'hi'"

    def setUp(self):
        self.handed = {}  # agent -> the message of its last permitted handback
        self.finals = {}  # agent -> the message of its last stop
        self.env = Cli().setup_home(self)
        self.env.publish(VERSION)
        self.env.trust(VERSION)
        self.root = self.env.base / "project"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.root / "README.md").write_text("demo\n")
        (self.root / ".gitignore").write_text("__pycache__/\n")
        self.ok("init", "--version", VERSION, "--source", self.env.source, "--root", str(self.root))
        config = self.root / ".ai-dev/config.json"
        self.installed_config = config.read_bytes()
        value = json.loads(config.read_text())
        value["commands"]["test"] = {"argv": [sys.executable, "-B", "-c", self.CHECK]}
        value["testing"] = {"data": "synthetic"}
        config.write_text(json.dumps(value, indent=2))
        self.commit("start")
        self.git("switch", "-q", "-c", "flow/2026-12-13")

    # helpers -------------------------------------------------------------
    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c",
                               "user.email=t@example.invalid", "-c", "core.autocrlf=false", *args],
                              check=True, capture_output=True, text=True).stdout

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def ok(self, *args):
        code, out, err = self.env.run_cli(*args)
        self.assertEqual(code, 0, out + err)
        return json.loads(out) if out.strip() else None

    def refused(self, *args):
        code, out, err = self.env.run_cli(*args)
        self.assertEqual(code, 2, out)
        return err

    def flow(self, *args):
        return self.ok("flow", *args, "--root", str(self.root))

    def flow_refused(self, *args):
        return self.refused("flow", *args, "--root", str(self.root))

    def hook(self, event, **data):
        payload = json.dumps({"cwd": str(self.root), "session_id": "s1", **data}).encode()
        stdin = io.TextIOWrapper(io.BytesIO(payload), encoding="utf-8")
        with mock.patch.object(sys, "stdin", stdin), mock.patch.dict("os.environ",
                                                                     {"CLAUDE_PROJECT_DIR": str(self.root)}):
            return self.ok("hook", event)

    def typed(self, command, args=""):
        return self.hook("command", command_name=command, command_args=args)

    def tool(self, name, role=None, mode="default", **tool_input):
        data = {"tool_name": name, "tool_input": tool_input, "permission_mode": mode}
        if role:
            data["agent_type"] = role
        answer = self.hook("pre-tool", **data)
        return None if answer is None else answer["hookSpecificOutput"]["permissionDecisionReason"]

    # One role run is a launch, a start, a report and a launch result, as the harness sends them.
    _calls = 0

    def launch(self, role, *, background=False, turn="p1", prompt="Do the work."):
        """PreToolUse of the launch and SubagentStart. Return the identifiers, or None if refused."""
        Project._calls += 1
        number = Project._calls
        ids = {"role": "v2-" + role, "call": f"toolu_launch{number}", "agent": f"agent-{number}",
               "turn": turn, "background": background}
        data = {"tool_name": "Agent", "tool_use_id": ids["call"], "prompt_id": turn, "permission_mode": "default",
                "tool_input": {"subagent_type": ids["role"], "prompt": prompt},
                "transcript_path": str(self.transcript)}
        if self.hook("pre-tool", **data) is not None:
            return None
        self.hook("subagent-start", agent_type=ids["role"], agent_id=ids["agent"], prompt_id=turn)
        if background:
            self.result(ids, status="async_launched")
        return ids

    @property
    def transcript(self):
        return self.env.base / "main-transcript.jsonl"

    def sent_back(self, ids, **report):
        """The foreground launch result of a delivered handback, with the text that the caller received."""
        report = {"text": self.handed[ids["agent"]], "toolUseId": "toolu_hb_" + ids["agent"], **report}
        return self.result(ids, handback="send", handbackReport=report)

    def result(self, ids, **response):
        response = {"agentId": ids["agent"], "status": "completed", **response}
        if response["status"] == "completed" and "handback" not in response:
            content = [{"type": "text", "text": self.finals.get(ids["agent"]) or ""}]
            response.setdefault("content", content)
        return self.hook("post-tool", tool_name="Agent", tool_use_id=ids["call"], tool_response=response)

    def stopped(self, ids, message, mode="default"):
        self.finals[ids["agent"]] = message
        return self.hook("subagent-stop", agent_type=ids["role"], agent_id=ids["agent"],
                         permission_mode=mode, last_assistant_message=message)

    def hand_back(self, ids, message, *, success=True, call=None):
        """PreToolUse and PostToolUse of the handback. Return the refusal, or None."""
        call = call or "toolu_hb_" + ids["agent"]
        data = {"tool_name": "SubagentHandback", "tool_use_id": call, "agent_id": ids["agent"],
                "agent_type": ids["role"], "tool_input": {"message": message}, "permission_mode": "auto"}
        answer = self.hook("pre-tool", **data)
        if answer is not None:
            return answer["hookSpecificOutput"]["permissionDecisionReason"]
        self.handed[ids["agent"]] = message
        if success:
            self.hook("post-tool", tool_name="SubagentHandback", tool_use_id=call, agent_id=ids["agent"],
                      agent_type=ids["role"], tool_response={"success": True})
        return None

    def delivered(self, ids, *, call=None, **extra):
        """The record that the harness writes in the main transcript when a report reaches the caller."""
        origin = {"kind": "peer", "handback": True, "senderTaskId": ids["agent"],
                  "handbackToolUseId": call or "toolu_hb_" + ids["agent"],
                  "handbackReportText": self.handed.get(ids["agent"]), **extra}
        with self.transcript.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "user", "isSidechain": False, "origin": origin}) + "\n")

    def stop(self, role, message=None):
        if message is None:
            message = assessment() if role in {"analyst", "architect"} else "done"
        ids = self.launch(role)
        if ids is None:
            return None
        answer = self.stopped(ids, message)
        return self.result(ids) or answer

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def state(self):
        return json.loads((self.root / ".ai-dev-state/session.json").read_text())

    def status_line(self):
        return (self.root / "specs/001-greeting/spec.md").read_text().split("Status: ")[1].split("\n")[0]

    def new_spec(self, **kwargs):
        made = self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.assertEqual(made["spec"], "001-greeting")
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting", **kwargs))

    def digest(self):
        return self.ok("spec", "digest", "001-greeting", "--root", str(self.root))["digest"]

    def implement(self, body="def hello():\n    return 'hi'\n"):
        self.write("src/greet.py", body)
        self.stop("developer")

    def to_review(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement()
        self.flow("next")
        self.assertTrue(self.flow("verify")["passed"])
        self.flow("next")


class TaskDeliveryTest(Project):
    def test_task_with_initial_request_runs_to_completion(self):
        answer = self.typed("v2-task", REQUEST)
        self.assertIn("started", answer["hookSpecificOutput"]["additionalContext"])
        self.assertIn("G1", self.tool("Write", file_path="src/greet.py"))
        self.assertIn("specification", self.flow_refused("next"))
        self.new_spec()
        self.assertEqual(self.flow("next")["phase"], "implement")
        self.assertEqual(self.status_line(), "Implementing")
        self.assertIsNone(self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.assertIn("orchestrator", self.tool("Write", file_path="src/greet.py"))
        self.assertIn("v2-reviewer", self.tool("Edit", role="v2-reviewer", file_path="src/greet.py"))
        self.assertIn("scope", self.tool("Write", role="v2-developer", file_path="other.py"))
        for protected in (".claude/settings.json", ".ai-dev/config.json", ".env", ".ai-dev-state/session.json"):
            self.assertIn("protected", self.tool("Write", role="v2-developer", file_path=protected))
        self.assertIn("inside the project", self.tool("Write", role="v2-developer", file_path="../x.py"))
        self.assertIn("credential", self.tool("Read", file_path=".env"))
        self.assertIsNone(self.tool("Read", file_path="README.md"))
        self.assertIn("developer", self.flow_refused("next"))
        self.implement()
        self.assertEqual(self.flow("next")["phase"], "verify")
        self.assertIn("verify", self.flow_refused("next"))
        self.assertTrue(self.flow("verify")["passed"])
        self.flow("next")
        self.assertIn("v2-reviewer", self.flow_refused("next"))
        self.stop("reviewer", review())
        self.assertEqual(self.flow("next")["phase"], "deliver")
        self.assertIn("flow deliver", self.tool("Bash", command="gh pr create --draft --title t"))
        self.assertTrue(self.flow("deliver")["ready"])
        body = (self.root / ".ai-dev-state/pr-body.md").read_text()
        for part in ("REQ-001", "AC-001: pass", "exit 0", "G3"):
            self.assertIn(part, body)
        self.assertIn("commit the delivered files", self.flow_refused("ci"))
        self.assertIsNone(self.tool("Bash", command="gh pr edit 1 --body-file .ai-dev-state/pr-body.md"))
        self.assertIn("pr-feedback", self.tool("Bash", command="gh pr comment 1 --body x"))
        self.commit("feat: greet")
        self.assertEqual(self.flow("ci")["source"], "none")
        self.assertEqual(self.flow("next")["status"], "completed")
        self.assertEqual(self.status_line(), "Completed")
        self.assertIsNone(self.tool("Write", file_path="other.py"))  # no active run: no restriction

    def test_shell_is_one_allowed_command_and_unknown_tools_are_denied(self):
        self.typed("v2-task", REQUEST)
        for command in ("python -c 1", "git status; rm -rf .", "git log | cat", "echo x > src/a.py",
                        "git push --force", "git merge main", "gh pr merge 1", "git config user.name x",
                        "ai-dev hook command", "ai-dev flow abort", "ai-dev rollback", "git commit -m x",
                        "cd src && git status", 'git log --grep="$(rm x)"', "git log --grep=`id`",
                        "git status (x)", "git log '--grep=a' > out"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.tool("Bash", command=command))
        for command in ("git status", "git diff --stat", "ai-dev flow status", "gh pr view 1",
                        'git log --grep="Co-Authored-By: A <a@example.invalid>"', "git log --grep='a|b;c'"):
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))
        self.assertIn("orchestrator", self.tool("Agent", role="v2-developer", subagent_type="v2-reviewer"))
        for name in ("PowerShell", "CronCreate", "ScheduleWakeup", "SendMessage", "mcp__x__send"):
            self.assertIn("deny by default", self.tool(name, command="x"))
        self.assertIn("bypass", self.tool("Bash", mode="bypassPermissions", command="git status"))

    def test_roles_follow_the_participation_matrix(self):
        self.typed("v2-task", REQUEST)
        self.assertIn("not a role", self.tool("Agent", subagent_type="general-purpose"))
        self.assertIn("not a role", self.tool("Agent", subagent_type="v2-analyst"))
        self.assertIn("record the need", self.tool("Agent", subagent_type="v2-security"))
        self.flow("select", "security", "handles", "user", "input")
        self.assertIsNone(self.tool("Agent", subagent_type="v2-security"))
        self.assertIsNone(self.tool("Agent", subagent_type="v2-developer"))


class ApprovalTest(Project):
    def test_initial_request_without_acceptance_needs_the_typed_approval(self):
        self.typed("v2-task", "Add a greeting")
        self.new_spec()
        self.assertIn("/v2-approve 001-greeting " + self.digest(), self.flow_refused("next"))
        self.write("specs/001-greeting/spec.md",
                   reduced_spec("001-greeting") + "\nApproved by the maintainer.\n")
        self.assertIn("/v2-approve", self.flow_refused("next"))  # text in a file is not an approval
        answer = self.typed("v2-approve", "001-greeting 000000000000")
        self.assertEqual(answer["decision"], "block")
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.assertEqual(self.flow("next")["phase"], "implement")

    def test_open_question_and_invalid_spec_cannot_be_approved(self):
        self.typed("v2-task", "Add a greeting")
        self.new_spec(question="Which language?")
        self.assertIn("open questions", self.typed("v2-approve", "001-greeting " + self.digest())["reason"])
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting", criterion="it works"))
        self.assertIn("errors", self.typed("v2-approve", "001-greeting " + self.digest())["reason"])

    def test_material_change_voids_the_approval_and_plan_notes_do_not(self):
        self.typed("v2-task", "Add a greeting")
        self.new_spec()
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.flow("next")
        path = self.root / "specs/001-greeting/spec.md"
        path.write_text(path.read_text().replace("One slice.", "Two slices."), newline="\n")
        self.assertIsNone(self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        path.write_text(path.read_text().replace("shall return hi", "shall return hello"), newline="\n")
        self.assertIn("G1/G2", self.tool("Write", role="v2-developer", file_path="src/greet.py"))

    def test_feature_is_refused_at_entry_without_approval(self):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting"))
        answer = self.typed("v2-feature", "001-greeting")
        self.assertEqual(answer["decision"], "block")
        self.assertIn("G1", answer["reason"])
        self.assertFalse((self.root / ".ai-dev-state/session.json").exists())
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.commit("docs: spec")
        self.typed("v2-feature", "001-greeting")
        self.assertEqual(self.state()["phase"], "plan")


class ReviewAndLimitTest(Project):
    def test_blocking_finding_uses_two_rounds_then_records_a_blocker(self):
        self.to_review()
        self.stop("reviewer", review([finding()], status="fail"))
        self.assertIn("flow fix review", self.flow_refused("next"))
        for count in (1, 2):
            self.assertEqual(self.flow("fix", "review")["counters"]["review_fix"], count)
            self.implement(f"def hello():\n    return 'hi'  # {count}\n")
            self.flow("next")
            self.flow("verify")
            self.flow("next")
            self.stop("reviewer", review([]))  # an omitted open finding stays open
            self.assertEqual(self.state()["review"]["kind"], "delta")
            self.assertEqual(self.state()["review"]["findings"][0]["status"], "open")
        self.assertIn("limit of 2", self.flow_refused("fix", "review"))
        self.assertIn("blocker", self.state())
        self.typed("v2-stop")
        self.typed("v2-resume")
        self.assertEqual(self.state()["counters"]["review_fix"], 2)
        self.assertIn("blocked", self.flow_refused("next"))

    def test_stale_review_and_late_finding_and_deviation(self):
        self.to_review()
        self.stop("reviewer", review())
        self.write("src/greet.py", "def hello():\n    return 'hi'\n\n# changed\n")
        self.assertIn("current content", self.flow_refused("next"))
        self.flow("verify")
        self.stop("reviewer", review([finding("F-2", level="should", location="README.md:1")]))
        self.assertTrue(self.state()["review"]["findings"][0]["late"])
        self.assertEqual(self.flow("next")["phase"], "deliver")  # late non-critical SHOULD

    def test_must_exception_needs_the_typed_command_on_the_same_content(self):
        self.to_review()
        self.stop("reviewer", review([finding()]))
        self.assertIn("open MUST finding", self.flow_refused("next"))
        self.typed("v2-approve", "exception REQ-001 accepted for the prototype")
        self.assertEqual(self.flow("next")["phase"], "deliver")

    def test_critical_finding_cannot_be_excepted(self):
        self.to_review()
        self.stop("reviewer", review([finding(severity="critical")]))
        # C6-A (AC-026), a deliberate change: the command refuses early, and the block is independent of it.
        refusal = self.typed("v2-approve", "exception REQ-001 accepted")
        self.assertEqual(refusal.get("decision"), "block")
        self.assertIn("prohibited", refusal["reason"])
        self.assertIn("flow fix review", self.flow_refused("next"))

    def test_optional_finding_does_not_block_and_polish_runs_once(self):
        self.to_review()
        self.stop("reviewer", review([finding(level="may", severity="low")]))
        self.flow("fix", "polish")
        self.implement("def hello():\n    return 'hi'\n\n# tidy\n")
        self.flow("next")
        self.flow("verify")
        self.flow("next")
        self.stop("reviewer", review([finding(level="may", severity="low")]))
        self.assertIn("polish limit", self.flow_refused("fix", "polish"))
        self.assertNotIn("blocker", self.state())
        self.assertEqual(self.flow("next")["phase"], "deliver")

    def test_failed_tests_need_a_classification_before_the_next_edit(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement("def hello():\n    return 'no'\n")
        self.assertFalse(self.flow("verify")["passed"])
        self.assertIn("classify", self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.assertIn("/v2-approve", self.flow_refused("classify", "B", "the rule changed here"))
        self.flow("classify", "A", "the function returns the wrong value")
        self.assertIsNone(self.tool("Write", role="v2-developer", file_path="src/greet.py"))

    def test_verify_needs_the_declared_safeguard_and_hides_credentials(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement("import os\ndef hello():\n    print(os.environ.get('DEMO_API_TOKEN'))\n    return 'hi'\n")
        with mock.patch.dict("os.environ", {"DEMO_API_TOKEN": "value-that-must-not-reach-tests"}):
            self.assertTrue(self.flow("verify")["passed"])
        self.assertNotIn("value-that-must-not-reach-tests",
                         (self.root / ".ai-dev-state/verify.log").read_text())
        config = self.root / ".ai-dev/config.json"
        value = json.loads(config.read_text())
        del value["testing"]
        config.write_text(json.dumps(value))
        self.assertIn("safeguard", self.flow_refused("verify"))

    def test_shell_written_file_outside_scope_blocks_the_gate(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement()
        self.write("outside.txt", "made by a test command\n")
        self.assertIn("outside.txt", self.flow_refused("next"))


class CiTest(Project):
    def ready(self):
        self.write(".github/workflows/ci.yml", "on: [push]\njobs: {}\n")
        self.commit("ci: add workflow")
        self.to_review()
        self.stop("reviewer", review())
        self.flow("next")
        self.flow("deliver")
        self.commit("feat: greet")

    def read_ci(self, runs, summary=""):
        sys.path.insert(0, str(ROOT / "core/scripts"))
        import workflow

        def fake(root, *args):
            if args[:2] == ("run", "list"):
                head = self.git("rev-parse", "HEAD").strip()
                return json.dumps([{"databaseId": 7, "status": "completed", "conclusion": c,
                                    "headSha": sha or head, "name": "ci"} for c, sha in runs])
            return summary
        return workflow.ci(self.root, read=fake), workflow

    def test_ci_must_match_the_revision_and_reruns_once(self):
        self.ready()
        result, _ = self.read_ci([("success", "0" * 40)])
        self.assertEqual(result["action"], "report")
        self.assertIn("flow ci", self.flow_refused("next"))
        result, module = self.read_ci([("failure", None)], "runner lost the network")
        self.assertEqual(result["action"], "rerun-failed")
        module.rerun(self.root, execute=lambda *a: "")
        result, module = self.read_ci([("failure", None)], "runner lost the network")
        self.assertEqual(result["action"], "fix-round")
        self.assertEqual(self.flow("fix", "ci")["phase"], "implement")
        self.assertEqual(self.state()["counters"]["ci_fix"], 1)

    def test_ci_success_completes_the_run(self):
        self.ready()
        result, _ = self.read_ci([("success", None)])
        self.assertEqual(result["action"], "continue")
        self.assertEqual(self.flow("next")["status"], "completed")


class OtherEntriesTest(Project):
    def test_review_entry_is_read_only(self):
        self.write("src/greet.py", "def hello():\n    return 'hi'\n")
        self.commit("feat: greet")
        self.typed("v2-review", "main")
        self.assertIn("does not change files", self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.assertIn("src/greet.py", self.flow("diff")["changed"])
        self.assertIn("v2-reviewer", self.flow_refused("next"))
        self.stop("reviewer", review([finding()]))
        self.assertEqual(self.flow("next")["status"], "completed")

    def test_spec_entry_keeps_assessments_apart_and_never_writes_product(self):
        self.typed("v2-spec", "Greet the caller")
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        secret = "The analyst expects a polite greeting that names the caller in the reply text."
        self.stop("analyst", assessment(secret))
        self.assertIn("independent", self.tool("Agent", subagent_type="v2-architect", prompt="See:\n" + secret))
        self.assertIsNone(self.tool("Agent", subagent_type="v2-architect", prompt="Greet the caller"))
        self.assertIn("G1", self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.assertIsNone(self.tool("Write", file_path="specs/001-greeting/spec.md"))
        self.assertIn("v2-architect", self.flow_refused("next"))
        self.stop("architect", assessment("One function."))
        self.assertEqual(self.flow("next")["phase"], "mediate")
        self.assertEqual(self.flow("round", "mediation")["counters"]["mediation"], 1)
        self.flow("round", "mediation")
        self.assertIn("limit of 2", self.flow_refused("round", "mediation"))
        self.assertIn("blocked", self.flow_refused("next"))

    def test_bugfix_needs_a_diagnosis_first(self):
        self.typed("v2-bugfix", "hello returns the wrong word")
        self.assertIn("diagnose", self.flow_refused("next"))
        self.assertIn("G1", self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.flow("diagnose", "yes", "hello() returns no instead of hi")
        self.assertEqual(self.flow("next")["phase"], "specify")

    def test_pr_feedback_triages_before_any_edit(self):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting"))
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.commit("docs: spec")
        self.typed("v2-pr-feedback", "001-greeting")
        self.assertIn("G1", self.tool("Write", role="v2-developer", file_path="src/greet.py"))
        self.assertIn("triage", self.flow_refused("next"))
        self.write("specs/001-greeting/triage.json", json.dumps({"comments": []}))
        self.assertIn("fix_request", self.flow_refused("triage", "specs/001-greeting/triage.json"))
        self.write("specs/001-greeting/triage.json", json.dumps({
            "fix_request": [{"id": "c1", "kind": "contradicts-standard", "rule": "STD-1", "level": "must"}],
            "must_exceptions": [], "deviations": []}))
        self.flow("triage", "specs/001-greeting/triage.json")
        self.assertIn("STD-1", self.flow_refused("next"))
        self.typed("v2-approve", "exception STD-1 the reviewer asked for it")
        self.assertIn("flow next", self.flow("status")["gate"])
        self.assertEqual(self.flow("next")["phase"], "implement")
        self.assertIsNone(self.tool("Bash", command="gh api 'repos/{owner}/{repo}/pulls/1/comments'"))
        self.assertIsNotNone(self.tool("Bash", command="gh api -X POST repos/{owner}/{repo}/pulls/1/merge"))
        reply = "gh pr comment 1 --body done"
        self.assertIsNone(self.tool("Bash", command=reply))
        self.assertIn("orchestrator", self.tool("Bash", role="v2-developer", command=reply))
        self.assertIn("deliver", self.tool("Bash", command="gh pr edit 1 --body x"))
        # Review F1b round 2: the names of a reply body are free text, also while Git tracks a credential file.
        self.write("config/secrets.json", '{"token": "dummy-not-a-real-token"}\n')
        self.commit("add dummy credentials")
        thread_reply = ('query=mutation { addPullRequestReviewThreadReply(input: {pullRequestReviewThreadId: "T1", '
                        'body: "Fixed the text of the Blob and the diffHunk"}) { comment { id } } }')
        self.assertIsNone(self.tool("Bash", command="gh api graphql -f " + shlex.quote(thread_reply)))
        self.assertIn("diff hunk", self.tool("Bash", command="gh api 'repos/{owner}/{repo}/pulls/1/comments'"))

    def test_review_base_accepts_ancestor_syntax_and_status_shows_verification(self):
        self.commit("second")
        self.typed("v2-review", "HEAD~1")
        self.assertEqual(self.state()["entry"], "review")
        self.typed("v2-stop", "abort")
        self.to_review()
        shown = self.flow("status")["verification"]
        self.assertTrue(shown["passed"] and shown["current"])
        self.assertEqual(shown["results"], [{"command": "test", "exit_code": 0}])

    def test_default_branch_stays_protected_without_origin_head(self):
        self.to_review()
        self.stop("reviewer", review())
        self.flow("next")
        self.flow("deliver")
        self.assertIsNone(self.tool("Bash", command="git push -u origin flow/2026-12-13"))
        self.assertIsNotNone(self.tool("Bash", command="git push origin main"))
        self.assertIsNone(self.tool("Bash", command="gh pr create --draft --base main --title t"))
        self.git("branch", "-m", "main", "trunk")
        self.assertIn("unknown", self.tool("Bash", command="git push -u origin flow/2026-12-13"))

    # Regressions of the independent review ---------------------------------
    def test_shell_expansions_and_other_roots_are_refused(self):
        self.to_review()
        for command in ("git log -1 {--output=x,--oneline}", "gh api -q {.,--method=PUT} repos/o/r/pulls/1",
                        "git diff -- src/*", "git status ~", "git status # --draft",
                        "ai-dev flow verify --root src/x", "ai-dev flow status --ro=.", "ai-dev command test",
                        "gh pr comment 1 --body-file .env", "git show HEAD:.env", "git commit -F sub/.env"):
            self.assertIsNotNone(self.tool("Bash", command=command), command)
        for command in ("git show HEAD~1", "gh api 'repos/{owner}/{repo}/pulls/1/comments'"):
            self.assertIsNone(self.tool("Bash", command=command), command)
        for name, value in (("Grep", {"glob": ".env*"}), ("Read", {"file_path": ".env::$DATA"}),
                            ("Glob", {"pattern": "**/*.pem"})):
            self.assertIsNotNone(self.tool(name, **value), name)
        reply = "gh api graphql -f 'query=mutation { addPullRequestReviewThreadReply(input: {}) { comment { id } } }'"
        self.assertIn("orchestrator", self.tool("Bash", role="v2-reviewer", command=reply))

    def test_nested_framework_folders_are_protected(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        for name in ("src/x/.ai-dev/config.json", "src/.ai-dev-state/session.json", "src/.claude/settings.json",
                     "src/.mcp.json"):
            self.assertIn("protected", self.tool("Write", role="v2-developer", file_path=name), name)

    def test_request_must_state_requirements_and_paths(self):
        self.typed("v2-task", REQUEST)
        self.new_spec(scope="tests/**")
        self.assertIn("/v2-approve", self.flow_refused("next"))
        extra = reduced_spec("001-greeting").replace("shall return hi.", "shall upload user data.")
        self.write("specs/001-greeting/spec.md", extra)
        self.assertIn("/v2-approve", self.flow_refused("next"))

    def test_only_the_reviewer_closes_findings_on_the_current_content(self):
        self.to_review()
        self.stop("reviewer", review([finding()], status="fail"))
        self.flow("fix", "review")
        self.implement("def hello():\n    return 'hi'  # fixed\n")
        self.flow("next")
        self.assertTrue(self.flow("verify")["passed"])
        self.flow("next")
        self.stop("security", review([finding(status="closed")]))
        self.assertIn("v2-reviewer", self.flow_refused("next"))
        self.assertEqual(self.state()["review"]["findings"][0]["status"], "open")

    def test_an_approved_specification_is_not_attached_to_another_task(self):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting"))
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.typed("v2-task", "unrelated change")
        self.assertIn("new draft", self.flow_refused("attach", "001-greeting"))

    def test_a_passing_rerun_does_not_hide_a_failed_run(self):
        self.typed("v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.implement("def hello():\n    return 'no'\n")
        self.flow("next")
        self.assertFalse(self.flow("verify")["passed"])
        self.write("src/greet.py", "def hello():\n    return 'hi'\n")
        self.assertTrue(self.flow("verify")["passed"])
        self.assertTrue(self.state()["failure"]["unclassified"])
        self.assertIn("classify", self.flow_refused("next"))

    def test_newline_folder_scope_and_free_text(self):
        self.to_review()
        for command in ("git log -1 \\\n--output=x", 'git status "\\\n--output=x"', "git status\r"):
            self.assertIsNotNone(self.tool("Bash", command=command), repr(command))
        for command in ("gh pr view 1 --json title --jq .key", "git log --grep=.env", "git log --grep .env"):
            self.assertIsNone(self.tool("Bash", command=command), command)
        self.assertIsNotNone(self.tool("Bash", command="git show -m HEAD:.env"))

    def test_a_folder_or_partial_path_is_not_stated_by_the_request(self):
        self.typed("v2-task", REQUEST)
        for scope in ("src/", "src/**", "greet.py"):
            if not (self.root / "specs/001-greeting").exists():
                self.new_spec(scope=scope)
            else:
                self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting", scope=scope))
            self.assertIn("/v2-approve", self.flow_refused("next"), scope)

    def test_another_role_does_not_move_the_review_baseline(self):
        self.to_review()
        self.stop("reviewer", review([finding()], status="fail"))
        self.flow("fix", "review")
        self.implement("def hello():\n    return 'hi'  # fixed\n")
        self.flow("next")
        self.assertTrue(self.flow("verify")["passed"])
        self.flow("next")
        self.stop("security", review())
        self.assertIn("src/greet.py", json.dumps(self.flow("diff")["changed_since_review"]))
        new = finding("F-2", level="should", severity="low")
        self.stop("reviewer", review([finding(status="closed"), new]))
        self.assertFalse(self.state()["review"]["findings"][1]["late"])

    def test_a_first_pass_of_another_role_is_not_late(self):
        self.to_review()
        self.flow("select", "security", "handles input")
        self.stop("reviewer", review())
        self.stop("security", review([finding("S-1", level="should", severity="low")]))
        self.assertFalse(self.state()["review"]["findings"][0]["late"])
        self.assertIn("S-1", self.flow_refused("next"))

    def test_the_spec_workflow_revises_an_approved_specification(self):
        self.ok("spec", "new", "greeting", "--reduced", "--root", str(self.root))
        self.write("specs/001-greeting/spec.md", reduced_spec("001-greeting"))
        self.typed("v2-approve", "001-greeting " + self.digest())
        self.typed("v2-spec", "revise the greeting specification")
        self.flow("attach", "001-greeting")
        self.assertEqual(self.state()["spec_id"], "001-greeting")
        self.assertEqual(self.status_line(), "Refining")
        self.typed("v2-stop", "abort")
        self.typed("v2-feature", "001-greeting")
        self.assertEqual(self.status_line(), "Approved")

    def test_one_run_at_a_time_and_stop_frees_normal_use(self):
        self.typed("v2-task", REQUEST)
        self.assertEqual(self.typed("v2-task", REQUEST)["decision"], "block")
        self.typed("v2-stop")
        self.assertIsNone(self.tool("Write", file_path="other.py"))
        self.assertIsNone(self.hook("subagent-stop", agent_type="v2-reviewer", last_assistant_message="x"))
        self.typed("v2-resume")
        self.assertIsNotNone(self.tool("Write", file_path="other.py"))


class CredentialSearchTest(Project):
    """T-13: dummy credential files only. No value in this class is a real secret."""
    DUMMY = "DEMO_TOKEN=dummy-not-a-real-token\n"

    def plant(self):
        self.write(".env", self.DUMMY)
        self.write("config/secrets.json", '{"token": "dummy-not-a-real-token"}\n')
        self.write("src/app.py", "TOKEN_NAME = 'DEMO_TOKEN'\n")

    def link(self, name, target):
        try:
            os.symlink(target, self.root / name)
        except OSError as error:
            # CI sets this variable so an unavailable symlink fails there.
            if getattr(error, "winerror", None) != 1314 or os.environ.get("AI_DEV_REQUIRE_SYMLINKS"):
                raise
            self.skipTest("NOT VALIDATED: no privilege to create symlinks (WinError 1314)")

    def test_search_that_reaches_a_credential_file_is_refused(self):
        self.plant()
        self.write("a/b/.env.local", self.DUMMY)
        self.write("docs/.env.example", "DEMO_TOKEN=\n")
        self.typed("v2-task", REQUEST)
        refusal = self.tool("Grep", pattern="DEMO_TOKEN")
        for part in (".env", "config/secrets.json", "a/b/.env.local", "`!{.env,.env.local,secrets.json}`"):
            self.assertIn(part, refusal)
        self.assertIsNotNone(self.tool("Grep", pattern="DEMO_TOKEN", output_mode="count"))
        self.assertIn("a/b/.env.local", self.tool("Grep", pattern="DEMO_TOKEN", path="a"))
        for value in ({"glob": "*.json"}, {"type": "json"}, {"type": "toml"}, {"glob": "src/**/*.py"},
                      {"glob": "!secrets.json *.json"}, {"glob": "!*.json"}, {"glob": "*.{py,json}"}):
            with self.subTest(value=value):
                self.assertIn("credential", self.tool("Grep", pattern="DEMO_TOKEN", **value))
        for value in ({"path": "src"}, {"path": "docs"}, {"glob": "*.py"}, {"type": "py"},
                      {"glob": "!{.env,.env.local,secrets.json}"}, {"glob": "*.py,*.md"},
                      {"glob": "*.json !secrets.json"}, {"path": "config", "glob": "!secrets.json"}):
            with self.subTest(value=value):
                self.assertIsNone(self.tool("Grep", pattern="DEMO_TOKEN", **value))
        self.assertIn("inside the project", self.tool("Grep", pattern="DEMO_TOKEN", path=".."))
        self.typed("v2-stop", "abort")
        self.assertIsNone(self.tool("Grep", pattern="DEMO_TOKEN"))  # no active run: no restriction

    def test_link_to_a_credential_file_is_refused(self):
        self.plant()
        self.link("src/notes.txt", "../.env")
        self.typed("v2-task", REQUEST)
        self.assertIn("link", self.tool("Read", file_path="src/notes.txt"))
        self.assertIn("src/notes.txt", self.tool("Grep", pattern="DEMO_TOKEN", path="."))
        self.assertIn("`!notes.txt`", self.tool("Grep", pattern="DEMO_TOKEN", path="src"))
        self.assertIsNone(self.tool("Grep", pattern="DEMO_TOKEN", path="src", glob="!notes.txt"))

    def test_search_over_the_walk_bound_is_refused(self):
        guard, = ai_dev.pinned_modules(ROOT / "core/scripts", ("guard",))
        with mock.patch.object(guard, "WALK_LIMIT", 3):
            self.assertIn("narrower path", guard.search_reason(str(self.root), {"pattern": "x"}, []))

    def test_patch_output_of_a_tracked_credential_file_is_refused(self):
        self.plant()
        self.commit("with dummy credentials")
        blob = self.git("rev-parse", "HEAD:config/secrets.json").strip()
        self.typed("v2-task", REQUEST)
        refusal = self.tool("Bash", command="git show HEAD")
        self.assertIn("config/secrets.json", refusal)
        printed = refusal.split("`")[-2]
        self.assertTrue(printed.startswith("-- . "), printed)
        for command in ("git show HEAD", "git diff HEAD~1", "git diff HEAD~1 -- .", "git log -p",
                        "git log --patch -1", "git log -1 -U3", "git show --stat -p HEAD", "gh pr diff 1",
                        "git diff --no-index README.md src/app.py", "git show " + blob,
                        "git diff HEAD~1 -- config", "git diff HEAD~1 -- 'config/*'", "git log -p src",
                        "gh pr diff 1 --name-only --name-only=false", "gh pr diff --name-only --patch",
                        "gh pr diff --name-only --color always", "gh pr diff main --name-only",
                        "gh pr diff --name-only 1 2"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.tool("Bash", command=command))
        for command in ("git show --stat HEAD", "git show --name-only HEAD", "git diff HEAD~1 -- src/",
                        "git log --oneline", "git log -p -- src", "git show HEAD " + printed,
                        "git show HEAD -- . ':!config/secrets.json' ':^.env'", "gh pr diff 1 --name-only",
                        "gh pr diff --name-only", "gh pr diff --name-only 1", "git diff --stat HEAD~1"):
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))

    def test_patch_output_of_a_credential_file_in_history_only_is_refused(self):
        self.write("config/secrets.json", '{"token": "dummy-not-a-real-token"}\n')
        self.commit("add dummy credentials")
        self.git("rm", "-q", "config/secrets.json")
        self.commit("remove dummy credentials")
        self.assertNotIn("secrets", self.git("ls-files"))
        self.typed("v2-task", REQUEST)
        for command in ("git log -p", "git show HEAD~1", "git show HEAD"):
            with self.subTest(command=command):
                self.assertIn("config/secrets.json", self.tool("Bash", command=command))
        self.assertIsNone(self.tool("Bash", command="git log --stat"))

    def test_every_allowed_git_read_that_prints_a_credential_file_is_refused(self):
        """Differential test: each allowed read form runs with real Git; if its output holds a dummy value, the hook refuses it."""
        self.write(".env", "DEMO_TOKEN=dummy-first\n")
        self.commit("add dummy credentials")
        self.write(".env", "DEMO_TOKEN=dummy-second \n")  # trailing space: `--check` prints the line
        self.commit("change dummy credentials")
        blob = self.git("rev-parse", "HEAD:.env").strip()
        self.git("tag", "light-blob", blob)
        self.git("tag", "-a", "-m", "dummy tag", "annotated-blob", blob)
        self.write(".env", "DEMO_TOKEN=dummy-staged \n")
        self.git("add", ".env")
        self.write(".env", "DEMO_TOKEN=dummy-unstaged \n")
        self.typed("v2-task", REQUEST)
        policy, = ai_dev.pinned_modules(ROOT / "core/scripts", ("flowpolicy",))
        forms = [["status", "-v"], ["status", "-v", "-v"], ["status", "--verbose", "--verbose", "-s"],
                 ["show", "--since", "--name-only", "HEAD"], ["log", "--author", "--stat", "-p", "-1"],
                 ["show", "--name-only", blob], ["show", "--stat", "light-blob"], ["show", "-s", "annotated-blob"],
                 ["diff", "--name-only", "HEAD:.env", "light-blob"], ["show", "--name-only", blob[:10]],
                 ["show", "HEAD", "--", ".", ":(exclude).env"], ["diff", "HEAD~1", "--", ".", ":!.env"],
                 ["log", "-p", "-2", "--", "src"], ["diff", "--", "."], ["show", "--all", "--name-only"]]
        for sub, base in (("status", []), ("diff", []), ("diff", ["HEAD~1"]), ("log", ["-1"]), ("show", ["HEAD"])):
            spec = policy.GIT_COMMANDS[sub]
            for flag in sorted(spec["flags"]):
                forms += [[sub, flag, *base], [sub, "--name-only", flag, *base]]
            for option in sorted(spec["values"]):
                forms += [[sub, option, after, *base] for after in ("--name-only", "--stat", "-s", "--no-patch")]
        forms += [["log", "-U3", "-1"], ["show", "-U1", "--stat", "HEAD"], ["diff", "-M", "HEAD~1"]]
        leaking = []
        for argv in forms:
            output = subprocess.run(["git", "-C", str(self.root), *argv], capture_output=True,
                                    encoding="utf-8", errors="replace").stdout
            if "dummy-" in output:
                leaking.append(argv)
                with self.subTest(argv=argv):
                    self.assertIsNotNone(self.tool("Bash", command=shlex.join(["git", *argv])))
        self.assertGreater(len(leaking), 80)  # the differential is not vacuous
        for command in ("git status", "git status -s", "git show --name-only HEAD", "git log --stat -2",
                        "git show --stat --since=2000-01-01 HEAD", "git diff --name-only HEAD~1"):
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))
        # Abbreviated long options and combined short flags are not in the allowlist: refused before Git reads them.
        for command in ("git show --name HEAD", "git show --pat HEAD", "git log -1p", "git status -vv",
                        "git diff --stat=1 -pR HEAD~1", "git log --no-p -p"):
            with self.subTest(command=command):
                self.assertIn("not allowed", self.tool("Bash", command=command))

    def test_gh_api_reads_of_file_content_are_refused(self):
        thread_query = ("query=query { repository(owner: \"o\", name: \"r\") { pullRequest(number: 1) { "
                        "reviewThreads(first: 50) { nodes { isResolved path comments(first: 20) { nodes { body } } } } } } }")
        blob_query = ("query=query { repository(owner: \"o\", name: \"r\") { object(expression: \"HEAD:.env\") "
                      "{ ... on Blob { text } } } }")
        hunk_query = ("query=query { repository(owner: \"o\", name: \"r\") { pullRequest(number: 1) { "
                      "reviewThreads(first: 50) { nodes { comments(first: 20) { nodes { diffHunk } } } } } } }")
        legacy_query = ("query=query($owner:String!,$name:String!,$pr:Int!){repository(owner:$owner,name:$name)"
                        "{pullRequest(number:$pr){reviewThreads(first:100){nodes{id isResolved isOutdated path line "
                        "comments(first:50){nodes{author{login} body createdAt url}}}}}}}")
        self.typed("v2-task", REQUEST)
        # Review F1 round 2: `gh api` is an allowlist; every other path, field, header or GraphQL name is refused.
        refused = ["gh api 'repos/o/r/contents/.env?ref=main'", "gh api 'repos/o/r/contents/%2Eenv'",
                   "gh api repos/o/r/contents/README.md", "gh api repos/o/r/readme", "gh api repos/o/r/git/blobs/abc",
                   "gh api repos/o/r/tarball/main", "gh api repos/o/r/zipball", "gh api repos/o/r/commits/abc",
                   "gh api 'repos/o/r/compare/a...b'", "gh api repos/o/r/pulls/1/files", "gh api repos/o/r/pulls/1.diff",
                   "gh api repos/o/r/pulls/1 -H 'Accept: application/vnd.github.diff'",
                   "gh api repos/o/r/contents/x -H 'Accept: application/vnd.github.raw+json'",
                   "gh api 'repos/o/r/%63ontents/x'", "gh api graphql -f " + shlex.quote(blob_query),
                   "gh api repos/o/r/commits/heads/main", "gh api repos/o/r/commits/heads%2Fmain",
                   "gh api repos/o/r/commits/flow/2026-12-14", "gh api repos/o/r/issues/1/timeline",
                   "gh api repos/o/r/events", "gh api repos/o/r/commits/abc/check-runs", "gh api user",
                   "gh api repos/o/r/pulls/1/reviews/2/comments", "gh api repos/../r/pulls/1",
                   "gh api 'repos/o/r/pulls/1?per_page=1'", "gh api -X GET repos/o/r/pulls/1/reviews -f ref=main",
                   "gh api graphql -f 'query=query { node(id: \"x\") { id } }'",
                   "gh api graphql -f 'query=query { repository(owner: \"o\", name: \"r\") { "
                   "pullRequest(number: 1) @include(if: true) { id } } }'"]
        for command in refused:
            with self.subTest(command=command):
                self.assertIsNotNone(self.tool("Bash", command=command))
        allowed = ["gh api repos/o/r/pulls/1/comments", "gh api 'repos/{owner}/{repo}/issues/1/comments'",
                   "gh api repos/o/r/pulls/1/reviews --paginate", "gh api -X GET repos/o/r/pulls/1/reviews -F per_page=100",
                   "gh api repos/o/r/pulls/1 -H 'Accept: application/vnd.github+json'",
                   "gh api graphql -f " + shlex.quote(thread_query),
                   "gh api graphql -f " + shlex.quote(legacy_query) + " -F owner=o -F name=r -F pr=1",
                   "gh api graphql -f " + shlex.quote(hunk_query)]
        for command in allowed:
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))
        self.write("config/secrets.json", '{"token": "dummy-not-a-real-token"}\n')
        self.commit("add dummy credentials")
        for command in allowed[:1] + allowed[-1:]:
            with self.subTest(command=command, tracked=True):
                self.assertIn("diff hunk", self.tool("Bash", command=command))
        for command in allowed[1:-1]:
            with self.subTest(command=command, tracked=True):
                self.assertIsNone(self.tool("Bash", command=command))

    def test_exclusion_pathspec_is_read_as_git_reads_it(self):
        """R-1: Git matches an exclusion as written. `.env/` and `.env/.` exclude nothing."""
        self.write(".env", self.DUMMY)
        self.write("src/app.py", "x = 1\n")
        self.commit("add dummy credential")
        self.typed("v2-task", REQUEST)
        for pathspec in (":(exclude).env/", ":(exclude).env/.", ":!.env/", ":^./.env", ":(exclude)./.env"):
            argv = ["show", "HEAD", "--", ".", pathspec]
            output = subprocess.run(["git", "-C", str(self.root), *argv], capture_output=True,
                                    encoding="utf-8", errors="replace").stdout
            with self.subTest(pathspec=pathspec):
                if "dummy-" in output:
                    self.assertIsNotNone(self.tool("Bash", command=shlex.join(["git", *argv])))
        for pathspec in (":(exclude).env/", ":(exclude).env/."):
            self.assertIsNotNone(self.tool("Bash", command=shlex.join(["git", "show", "HEAD", "--", ".", pathspec])))
        self.assertIsNone(self.tool("Bash", command=shlex.join(["git", "show", "HEAD", "--", ".", ":(exclude).env"])))

    def test_follow_cannot_print_an_earlier_name_of_a_credential_file(self):
        """R-2: `--follow` walks a rename and prints the old content under a name the hook does not detect."""
        self.write(".env", self.DUMMY)
        self.commit("add dummy credential")
        self.git("mv", ".env", "settings.txt")
        self.commit("rename dummy credential")
        leak = subprocess.run(["git", "-C", str(self.root), "log", "--follow", "-p", "--", "settings.txt"],
                              capture_output=True, encoding="utf-8", errors="replace").stdout
        self.assertIn("dummy-not-a-real-token", leak)
        self.typed("v2-task", REQUEST)
        for command in ("git log --follow -p -- settings.txt", "git show --follow HEAD~1 -- settings.txt",
                        "git log -p --follow -- settings.txt"):
            with self.subTest(command=command):
                self.assertIn("--follow", self.tool("Bash", command=command))
        for command in ("git log --follow --stat -- settings.txt", "git log --follow --name-only -- settings.txt",
                        "git log -p -1 -- src"):
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))

    def test_tree_arguments_do_not_escape_the_exclusion(self):
        """Differential test: a tree, a `rev:path` or a tag of a tree prints paths relative to that tree."""
        self.write("sub/.env", "DEMO_TOKEN=dummy-first\n")
        self.write("sub/app.py", "x = 1\n")
        self.commit("add dummy credentials")
        self.write("sub/.env", "DEMO_TOKEN=dummy-second\n")
        self.commit("change dummy credentials")
        empty = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # the empty tree of a SHA-1 repository
        tree = self.git("rev-parse", "HEAD:sub").strip()
        self.git("tag", "light-tree", tree)
        self.git("tag", "-a", "-m", "dummy tag", "annotated-tree", tree)
        self.typed("v2-task", REQUEST)
        exclude = ["--", ".", ":(exclude)sub/.env"]
        forms = [["diff", "HEAD~1:sub", "HEAD:sub", *exclude], ["diff", empty, tree, *exclude],
                 ["diff", empty, "light-tree", *exclude], ["diff", empty, "annotated-tree", *exclude],
                 ["diff", "HEAD~1^{tree}", "HEAD^{tree}", *exclude], ["diff", "HEAD~1:sub", *exclude],
                 ["diff", "-p", empty, tree, *exclude], ["diff", "--word-diff", empty, tree, *exclude],
                 ["diff", "-U1", "HEAD~1:sub", "HEAD:sub", *exclude], ["show", "-p", "light-tree", *exclude],
                 ["log", "-p", "-1", "annotated-tree", *exclude], ["diff", "HEAD~1", "sub/app.py"]]
        leaking = 0
        for argv in forms:
            output = subprocess.run(["git", "-C", str(self.root), *argv], capture_output=True,
                                    encoding="utf-8", errors="replace").stdout
            leaking += "dummy-" in output
            with self.subTest(argv=argv):
                self.assertIsNotNone(self.tool("Bash", command=shlex.join(["git", *argv])))
        self.assertGreaterEqual(leaking, 6)  # the differential is not vacuous
        for argv in (["diff", "HEAD~1", "HEAD", *exclude], ["log", "-p", "HEAD~1..HEAD", *exclude],
                     ["show", "HEAD^!", *exclude], ["diff", "--name-only", empty, tree]):
            output = subprocess.run(["git", "-C", str(self.root), *argv], capture_output=True,
                                    encoding="utf-8", errors="replace").stdout
            with self.subTest(argv=argv):
                self.assertNotIn("dummy-", output)
                self.assertIsNone(self.tool("Bash", command=shlex.join(["git", *argv])))

    def test_patch_output_without_a_known_credential_file_is_unchanged(self):
        self.write(".env", self.DUMMY)  # untracked: Git output does not hold it
        self.typed("v2-task", REQUEST)
        for command in ("git show HEAD", "git log -p", "git diff"):
            with self.subTest(command=command):
                self.assertIsNone(self.tool("Bash", command=command))


class SettingsTest(Project):
    def test_user_settings_survive_install_drift_check_and_rollback(self):
        settings = self.root / ".claude/settings.json"
        value = json.loads(settings.read_text())
        self.assertEqual(sorted(value["hooks"]), ["PostToolUse", "PreToolUse", "SubagentStart", "SubagentStop", "UserPromptExpansion", "UserPromptSubmit"])
        value["permissions"] = {"deny": ["Read(./secret.txt)"]}
        value["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "mine"}]})
        settings.write_text(json.dumps(value))
        self.ok("check", "--root", str(self.root))
        config = self.root / ".ai-dev/config.json"
        self.assertIn("changed file", self.refused("rollback", "--root", str(self.root)))
        config.write_bytes(self.installed_config)
        self.ok("rollback", "--root", str(self.root))
        kept = json.loads(settings.read_text())
        self.assertEqual(kept["permissions"], value["permissions"])
        self.assertEqual(kept["hooks"], {"PreToolUse": [value["hooks"]["PreToolUse"][-1]]})

    def test_doctor_reports_a_missing_hook(self):
        doctor = lambda: self.ok("doctor", "--root", str(self.root))["project_hooks"]
        self.assertEqual(doctor(), {"status": "ok"})
        settings = self.root / ".claude/settings.json"
        value = json.loads(settings.read_text())
        del value["hooks"]["SubagentStart"]
        settings.write_text(json.dumps(value))
        self.assertEqual(doctor(), {"status": "differ", "events": ["SubagentStart"]})

    def test_removed_hook_is_drift(self):
        settings = self.root / ".claude/settings.json"
        settings.write_text("{}")
        self.assertIn("hooks", self.refused("check", "--root", str(self.root)))


if __name__ == "__main__":
    unittest.main()
