"""C7 (specification 002): the execution context of a tool event decides how the workflow guard applies.

Native-contract evidence: hook events and the `ai-dev flow` CLI with scripted role results, in a disposable
project. No model runs here. The behavior of real sessions is recorded separately (NH-1 to NH-5 in evidence.md).
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_native_workflow import REQUEST, Project

A, B, C = "session-a", "session-b", "session-c"
CORE_SCRIPTS = str(Path(__file__).resolve().parents[2] / "core" / "scripts")


def workflow():
    if CORE_SCRIPTS not in sys.path:
        sys.path.insert(0, CORE_SCRIPTS)
    import workflow as module
    return module


class Isolation(Project):
    def setUp(self):
        super().setUp()
        self.owner_file = self.root / ".ai-dev-state/owner.json"

    # helpers -------------------------------------------------------------
    def typed_by(self, session, command, args="", attested=True):
        extra = {"hook_event_name": "UserPromptExpansion", "expansion_type": "slash_command"} if attested else {}
        return self.hook("command", session_id=session, command_name=command, command_args=args, **extra)

    def start_run(self, session=A):
        answer = self.typed_by(session, "v2-task", REQUEST)
        self.assertIn("started", answer["hookSpecificOutput"]["additionalContext"])

    def owner(self):
        return json.loads(self.owner_file.read_text(encoding="utf-8"))

    def as_session(self, session, name, role=None, mode="default", **tool_input):
        data = {"tool_name": name, "tool_input": tool_input, "permission_mode": mode}
        data["session_id"] = session
        if role:
            data["agent_type"] = role
        answer = self.hook("pre-tool", **data)
        return None if answer is None else answer["hookSpecificOutput"]["permissionDecisionReason"]

    def bash(self, session, command, **extra):
        return self.as_session(session, "Bash", command=command, **extra)

    def refused_command(self, session, command, args=""):
        answer = self.typed_by(session, command, args)
        self.assertEqual(answer.get("decision"), "block", answer)
        return answer["reason"]

    def drift(self):
        return self.flow("status").get("drift")

    def files(self):
        return {name: (self.root / name).read_bytes() for name in (".ai-dev-state/session.json",
                                                                   ".ai-dev-state/owner.json")}


class Binding(Isolation):
    def test_start_binds_the_owner_when_the_harness_attests_a_typed_command(self):
        self.start_run()
        value = self.owner()
        self.assertEqual((value["owner"]["session_id"], value["owner"]["bound_by"], value["revision"]),
                         (A, "start", 1))
        self.assertEqual(value["run_id"], self.state()["run_id"])
        self.assertEqual(self.flow("status")["owner"]["revision"], 1)

    def test_a_command_without_the_attestation_binds_nothing(self):
        for extra in ({}, {"hook_event_name": "UserPromptExpansion"},
                      {"hook_event_name": "UserPromptExpansion", "expansion_type": "prompt"},
                      {"hook_event_name": "UserPromptSubmit", "expansion_type": "slash_command"}):
            with self.subTest(extra=extra):
                shutil.rmtree(self.root / ".ai-dev-state", ignore_errors=True)
                self.hook("command", session_id=A, command_name="v2-task", command_args=REQUEST, **extra)
                self.assertFalse(self.owner_file.exists())

    def test_text_that_looks_like_a_command_takes_no_control(self):
        self.start_run()
        for extra in ({}, {"expansion_type": "prompt", "hook_event_name": "UserPromptExpansion"}):
            self.hook("command", session_id=B, command_name="v2-resume", command_args="", **extra)
            self.assertEqual(self.owner()["owner"]["session_id"], A)
        self.assertEqual(self.owner()["revision"], 1)

    def test_the_session_comes_from_the_harness_event_only(self):
        self.start_run()
        # A model statement or a field of the tool input never names the owner.
        self.assertIsNone(self.bash(B, "docker compose up -d", session_id="session-a"))
        self.assertIn("only ai-dev, git and gh", self.bash(A, "docker compose up -d"))


class ForeignOperations(Isolation):
    COMMANDS = ["docker compose up -d", "docker compose logs -f", "docker compose down", "npm install", "npm start",
                "npm run build", "func start --port 7071", "func start && echo done", "node server.js",
                "docker compose --env-file .env up -d", "cp .env.example .env"]

    def test_the_babylog_session_runs_its_local_operations_while_the_run_stays_unchanged(self):
        self.start_run()
        before = self.files()
        for command in self.COMMANDS:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(B, command))
        self.assertIsNone(self.as_session(B, "Read", file_path=str(self.root / "README.md")))
        self.assertIsNone(self.as_session(B, "Write", file_path=str(self.root / "docs/notes.md")))
        self.assertEqual(self.files(), before)
        self.assertEqual(self.state()["counters"]["mediation"], 0)
        self.assertEqual(self.flow("status")["drift"], [])

    def test_the_owner_keeps_the_allowlist_and_the_limit_is_explicit(self):
        self.start_run()
        for command in self.COMMANDS[:6]:
            reason = self.bash(A, command)
            self.assertIn("only ai-dev, git and gh", reason)
            for alternative in ("another session of this project", "separate worktree", "terminal outside the harness",
                                "/v2-stop"):
                self.assertIn(alternative, reason)

    def test_an_unknown_context_is_told_how_to_bind_the_owner_or_that_the_harness_lacks_identity(self):
        self.hook("command", session_id=A, command_name="v2-task", command_args=REQUEST)  # no owner file
        self.assertIn("no recorded owner", self.bash(B, "npm start"))
        self.assertIn("/v2-resume", self.bash(B, "npm start"))
        self.assertIn("terminal outside the harness", self.bash(B, "npm start"))
        shutil.rmtree(self.root / ".ai-dev-state")
        self.start_run()
        reason = self.bash(None, "npm start")
        self.assertIn("did not give a session identifier", reason)
        self.assertIn("terminal outside the harness", reason)

    def test_the_run_denials_apply_to_a_foreign_session(self):
        self.start_run()
        for command in ["git commit -m x", "git push", "git checkout -b x", "git switch main", "git reset --hard",
                        "git stash", "git rebase main", "git merge x", "git tag v1", "git worktree add ../x",
                        "git config user.name x", "git branch -D x", "git update-ref -d HEAD", "git clean -fd",
                        "git cherry-pick HEAD", "git revert HEAD", "git add -A", "git fetch",
                        "ai-dev flow next", "ai-dev flow verify", "ai-dev flow deliver", "ai-dev flow branch",
                        "ai-dev upgrade", "gh pr merge 1", "gh pr create --draft", "gh pr checkout 1",
                        "gh pr comment 1 --body x", "gh api repos/o/r/pulls/1/comments -f body=x",
                        "gh api repos/o/r/pulls -X POST", "gh repo clone o/r", "gh workflow run x"]:
            with self.subTest(command=command):
                self.assertIn("this session does not own the active run", self.bash(B, command) or "")

    def test_wrappers_shells_and_chains_do_not_hide_a_denied_command(self):
        self.start_run()
        for command in ["docker compose up && git reset --hard", "npm test; git push", "echo x | git commit -m x",
                        "env -i git checkout x", "sudo -u root git push", "bash -c 'git reset --hard'",
                        'sh -c "npm start && git push"', "eval git switch main", "(git stash)",
                        "echo $(git reset --hard)", "xargs git rm",
                        '"C:\\Program Files\\Git\\bin\\git.exe" commit -m x', "GIT_DIR=x git push",
                        "pwsh -Command 'git reset --hard'", "cmd /c git push"]:
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(B, command))

    def test_nested_shells_and_wrapper_programs_do_not_hide_a_denied_command(self):
        self.start_run()
        for command in ['bash -lc "git push"', 'sh -ec "git push"', 'env sh -c "git push"', "timeout 5 git push",
                        'docker exec c sh -c "git reset --hard"', "setsid git push", "stdbuf -o0 git commit -m x",
                        "wsl git push", "npx git push", "watch git reset", 'time sh -xc "git stash"',
                        'pwsh -c "git push"', 'cmd /c "git push"', "nohup git checkout x &"]:
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(B, command))
        for command in ["npm install -g gh", "docker run --rm alpine/git status", "timeout 5 npm test",
                        "GIT_TERMINAL_PROMPT=0 npm install", "docker compose up -d && npm start"]:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(B, command))

    def test_gh_api_runs_only_a_read_request_in_every_spelling(self):
        self.start_run()
        for command in ["gh api -XPOST repos/a/b/issues", "gh api -X POST repos/a/b/issues", "gh api -XDELETE repos/a/b",
                        "gh api --method=POST repos/a/b", "gh api --method POST repos/a/b",
                        "gh api -fa=b repos/a/b/issues", "gh api -f a=b repos/a/b/issues", "gh api -Fa=b repos/a/b",
                        "gh api --field a=b repos/a/b", "gh api --raw-field=a=b repos/a/b",
                        "gh api --input body.json repos/a/b", "gh api graphql -f query='mutation { x }'",
                        "gh auth status -t", "gh auth status --show-token"]:
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(B, command))
        for command in ["gh api repos/a/b/pulls", "gh api -XGET repos/a/b", "gh api --method GET repos/a/b",
                        "gh auth status", "gh pr view 1", "gh pr diff 1 --name-only"]:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(B, command))

    def test_a_git_or_gh_variable_in_front_of_a_read_command_is_refused(self):
        self.start_run()
        for command in ["GIT_EXTERNAL_DIFF=x git diff", "GIT_PAGER=x git log", "env GIT_PAGER=x git log",
                        "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor git status", "GH_TOKEN=x gh pr view 1",
                        "env -i GIT_DIR=x git status"]:
            with self.subTest(command=command):
                self.assertIn("variable", self.bash(B, command) or "")

    def test_read_only_git_runs_and_no_option_turns_it_into_a_write(self):
        self.start_run()
        for command in ["git status", "git status --porcelain -b", "git log --oneline -5", "git log -n 3 --stat",
                        "git diff", "git diff --stat HEAD~1", "git diff --name-only", "git show HEAD --name-only",
                        "git rev-parse --show-toplevel", "git branch --show-current", "git --no-pager log -3",
                        "git log --format=%H --author=x --since 2.days"]:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(B, command))
        for command in ["git diff --output=out.txt", "git diff --output out.txt", "git log --out=x",
                        "git diff --outp=x", "git show --output=x HEAD", "git diff -o x", "git diff --ext-diff",
                        "git show --textconv HEAD:a", "git diff --no-index a b", "git log --open-files-in-pager",
                        "git diff -O x", "git -c core.pager=sh log", "git -C .. status", "git --git-dir=x status",
                        "git --work-tree=x status", "git --exec-path=x status", "git status -v",
                        "git branch --show-current x", "git log --exec=x", "git diff --no-pager"]:
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(B, command), command)

    def test_status_is_the_only_flow_command_and_ai_dev_check_runs(self):
        self.start_run()
        for command in ["ai-dev flow status", "ai-dev flow status --root .", "ai-dev check", "ai-dev --version"]:
            self.assertIsNone(self.bash(B, command))

    def test_credentials_stay_out_of_the_model_reads_of_a_foreign_session(self):
        self.start_run()
        (self.root / ".env").write_text("TOKEN=x\n")
        self.assertIsNotNone(self.as_session(B, "Read", file_path=str(self.root / ".env")))
        for command in ["cat .env", "type .env", "head -n 1 .env", "grep TOKEN .env", "git show HEAD:.env",
                        "echo ok && cat ./config/.env.local", "base64 .env"]:
            with self.subTest(command=command):
                self.assertIn("credential", self.bash(B, command) or "")

    def test_a_foreign_session_does_not_write_the_control_set_or_the_approved_scope(self):
        self.typed_by(A, "v2-task", REQUEST)
        self.new_spec()
        self.flow("next")
        self.assertEqual(self.state()["phase"], "implement")
        for name in [".ai-dev-state/session.json", ".ai-dev-state/owner.json", ".claude/settings.json",
                     ".ai-dev/config.json", ".mcp.json", "specs/001-greeting/spec.md", "specs/other/spec.md",
                     "src/greet.py", ".env", "keys/server.pem", ".git/hooks/pre-commit"]:
            with self.subTest(name=name):
                self.assertIsNotNone(self.as_session(B, "Write", file_path=str(self.root / name)))
        store = self.env.home / "approvals" / "x.json"
        self.assertIsNotNone(self.as_session(B, "Edit", file_path=str(store)))
        self.assertIsNotNone(self.as_session(B, "NotebookEdit", notebook_path=str(self.root / "src/greet.py")))
        self.assertIsNone(self.as_session(B, "Write", file_path=str(self.root / "docs/notes.md")))
        self.assertIsNone(self.as_session(B, "Write", file_path=str(self.root.parent / "elsewhere.txt")))

    def test_the_denials_hold_in_every_permission_mode_and_the_mode_is_not_refused(self):
        self.start_run()
        for mode in ("default", "acceptEdits", "auto", "bypassPermissions", "plan"):
            with self.subTest(mode=mode):
                self.assertIsNone(self.bash(B, "npm start", mode=mode))
                self.assertIsNotNone(self.bash(B, "git push", mode=mode))
                self.assertIsNotNone(self.as_session(B, "Write", file_path=str(self.root / ".claude/settings.json"),
                                                     mode=mode))

    def test_a_foreign_session_cannot_launch_a_role_and_keeps_other_subagents(self):
        self.start_run()
        self.assertIn("runs only for the owner", self.as_session(B, "Agent", subagent_type="v2-developer",
                                                                 prompt="work"))
        self.assertIsNone(self.as_session(B, "Agent", subagent_type="general-purpose", prompt="look"))
        self.assertIsNone(self.as_session(B, "SubagentHandback", message="report"))


class Unknown(Isolation):
    def assertTodaysGuard(self, session):
        self.assertIn("only ai-dev, git and gh", self.bash(session, "npm start"))

    def test_no_owner_file_keeps_the_global_guard_for_every_session(self):
        self.hook("command", session_id=A, command_name="v2-task", command_args=REQUEST)  # not attested
        self.assertFalse(self.owner_file.exists())
        for session in (A, B, None):
            self.assertTodaysGuard(session)

    def test_a_missing_session_id_is_unknown_and_keeps_the_guard(self):
        self.start_run()
        self.assertTodaysGuard(None)
        self.assertTodaysGuard("")

    def test_a_deleted_corrupt_or_other_run_owner_file_means_unknown(self):
        self.start_run()
        good = self.owner_file.read_bytes()
        for label, content in (("deleted", None), ("corrupt", b"{not json"), ("empty", b""),
                               ("schema", json.dumps({"version": 1}).encode()),
                               ("other run", json.dumps({**json.loads(good), "run_id": "task-other"}).encode()),
                               ("extra field", json.dumps({**json.loads(good), "x": 1}).encode())):
            with self.subTest(label=label):
                if content is None:
                    self.owner_file.unlink()
                else:
                    self.owner_file.write_bytes(content)
                self.assertTodaysGuard(B)
                self.assertTodaysGuard(A)
                self.owner_file.write_bytes(good)

    def test_a_legacy_run_keeps_typed_approve_and_stop_for_any_session(self):
        self.typed("v2-task", REQUEST)  # as 2.0.1: no attestation, no owner
        self.assertFalse(self.owner_file.exists())
        answer = self.typed_by(B, "v2-stop", attested=False)
        self.assertIn("stopped", answer["hookSpecificOutput"]["additionalContext"])

    def test_a_typed_resume_binds_the_owner_of_a_legacy_run(self):
        self.typed("v2-task", REQUEST)
        self.typed_by(A, "v2-stop")
        answer = self.typed_by(B, "v2-resume")
        self.assertIn("resumed", answer["hookSpecificOutput"]["additionalContext"])
        self.assertEqual((self.owner()["owner"]["session_id"], self.owner()["owner"]["bound_by"]), (B, "resume"))
        self.assertIsNone(self.bash(A, "npm start"))
        self.assertTodaysGuard(B)


class Handoff(Isolation):
    def test_a_typed_resume_in_another_session_takes_the_run_over(self):
        self.start_run()
        answer = self.typed_by(B, "v2-resume")
        self.assertIn("now owns the run", answer["hookSpecificOutput"]["additionalContext"])
        value = self.owner()
        self.assertEqual((value["owner"]["session_id"], value["owner"]["bound_by"], value["revision"]),
                         (B, "takeover", 2))
        self.assertEqual([row["session_id"] for row in value["owners"]], [A])
        self.assertEqual(value["owners"][0]["ended_by"], B)

    def test_the_previous_owner_becomes_foreign_and_the_new_owner_is_governed(self):
        self.start_run()
        self.typed_by(B, "v2-resume")
        self.assertIsNone(self.bash(A, "npm start"))
        self.assertIn("this session does not own", self.bash(A, "git push"))
        self.assertIn("only ai-dev, git and gh", self.bash(B, "npm start"))
        self.assertIn("is not allowed here", self.bash(B, "git push") or "")

    def test_a_role_of_the_previous_owner_gains_nothing_after_a_takeover(self):
        self.start_run()
        self.typed_by(B, "v2-resume")
        for tool, data in (("Bash", {"command": "npm start"}), ("Bash", {"command": "git status"}),
                           ("Read", {"file_path": str(self.root / "README.md")}),
                           ("Write", {"file_path": str(self.root / "docs/x.md")}),
                           ("Agent", {"subagent_type": "general-purpose", "prompt": "x"}),
                           ("SubagentHandback", {"message": "done"})):
            with self.subTest(tool=tool, data=data):
                self.assertIn("previous owner", self.as_session(A, tool, role="v2-developer", **data))

    def test_launch_tickets_of_the_previous_owner_are_recorded_and_not_adopted(self):
        self.start_run("s1")  # the session that the launch helper uses
        self.new_spec()
        self.flow("next")
        ids = self.launch("developer")
        self.assertIsNotNone(ids)
        self.typed_by(B, "v2-resume")
        self.assertEqual(self.owner()["owners"][0]["open_tickets"], [ids["call"]])
        self.assertEqual({t["session"] for t in self.state()["tickets"]}, {"s1"})

    def developer_report(self):
        self.start_run("s1")
        self.new_spec()
        self.flow("next")
        ids = self.launch("developer")
        self.assertIsNotNone(ids)
        return ids

    def test_the_report_of_a_role_of_the_current_owner_is_applied(self):
        ids = self.developer_report()
        self.stopped(ids, "done")
        self.result(ids)
        self.assertIn("developer", self.flow("status")["roles_run"])

    def test_the_report_of_a_role_of_a_previous_owner_is_not_applied_by_the_new_owner(self):
        ids = self.developer_report()
        self.typed_by(B, "v2-resume")
        self.stopped(ids, "done")
        self.result(ids)
        self.assertNotIn("developer", self.flow("status")["roles_run"])

    def test_a_second_takeover_that_read_an_old_revision_is_refused(self):
        self.start_run()
        module = workflow()
        module.resume(self.root, session_id=B, typed=True, observed_revision=1)
        with self.assertRaises(module.Refused) as caught:
            module.resume(self.root, session_id=C, typed=True, observed_revision=1)
        self.assertIn("ownership changed", str(caught.exception))
        self.assertEqual(self.owner()["owner"]["session_id"], B)

    def test_two_simultaneous_takeovers_leave_exactly_one_owner(self):
        self.start_run()
        module = workflow()
        results = {}

        def take(session):
            try:
                module.resume(self.root, session_id=session, typed=True, observed_revision=1)
                results[session] = "ok"
            except module.Refused as error:
                results[session] = str(error)

        threads = [threading.Thread(target=take, args=(s,)) for s in (B, C)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(60)
            self.assertFalse(thread.is_alive())
        self.assertEqual(sorted(v == "ok" for v in results.values()), [False, True])
        winner = next(s for s, v in results.items() if v == "ok")
        value = self.owner()
        self.assertEqual((value["owner"]["session_id"], value["revision"], len(value["owners"])), (winner, 2, 1))
        self.assertEqual(self.state()["status"], "active")
        self.assertEqual(self.flow("status")["drift"], [])

    def test_resume_by_the_owner_changes_nothing(self):
        self.start_run()
        self.typed_by(A, "v2-resume")
        self.assertEqual((self.owner()["revision"], self.owner()["owners"]), (1, []))

    def test_approve_stop_and_a_start_are_refused_in_a_session_that_does_not_own_the_run(self):
        self.start_run()
        for command, args in (("v2-approve", "001-greeting abcdef123456"), ("v2-approve", "exception R-1 why"),
                              ("v2-stop", ""), ("v2-stop", "abort"), ("v2-task", REQUEST)):
            with self.subTest(command=command, args=args):
                self.assertIn("another session owns run", self.refused_command(B, command, args))
        self.assertEqual(self.state()["status"], "active")
        self.assertIn("another session owns", self.refused_command(None, "v2-stop"))
        self.typed_by(A, "v2-stop")
        self.assertEqual(self.state()["status"], "suspended")
        self.assertIn("another session owns", self.refused_command(B, "v2-approve", "exception R-1 why"))

    def test_the_run_state_and_gates_are_those_of_the_owner_after_a_foreign_attempt(self):
        self.start_run()
        before = self.files()
        self.refused_command(B, "v2-stop")
        self.bash(B, "ai-dev flow next")
        self.assertEqual(self.files(), before)


class Drift(Isolation):
    def tamper(self, name=".claude/settings.json", text="{}\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_a_program_that_changes_a_hook_file_blocks_the_next_gate_and_names_it(self):
        self.start_run()
        self.tamper()
        self.assertEqual(self.drift(), [".claude/settings.json"])
        self.assertIn(".claude/settings.json", self.flow_refused("next"))
        self.assertIn(".claude/settings.json", self.flow_refused("verify"))
        self.assertIn("/v2-resume reconcile", self.flow_refused("branch"))
        self.assertEqual(self.state()["phase"], "specify")

    def test_approvals_and_resume_also_refuse_while_the_set_differs(self):
        self.start_run()
        self.tamper(".ai-dev/extra.json")
        self.assertIn(".ai-dev/extra.json", self.refused_command(A, "v2-approve", "exception R-1 why"))
        self.assertIn(".ai-dev/extra.json", self.refused_command(A, "v2-resume"))

    def test_a_legitimate_write_never_accepts_a_change_that_nobody_reconciled(self):
        self.start_run()
        self.tamper()
        self.flow("block", "waiting for a decision")  # a framework writer saves the checkpoint
        self.assertEqual(self.drift(), [".claude/settings.json"])
        self.flow("status")
        self.assertEqual(self.drift(), [".claude/settings.json"])
        self.assertIn("settings.json", self.flow_refused("next"))

    def test_only_the_typed_reconcile_of_the_owner_accepts_the_change_and_it_is_recorded(self):
        self.start_run()
        self.tamper()
        answer = self.typed_by(A, "v2-resume", "reconcile")
        self.assertIn("resumed", answer["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.drift(), [])
        row = self.owner()["reconciled"][0]
        self.assertEqual((row["by"], row["paths"]), (A, [".claude/settings.json"]))
        self.assertNotIn("control set", self.flow_refused("next"))  # the gate now asks for the specification

    def test_reconcile_without_the_attestation_or_by_another_session_does_not_accept(self):
        self.start_run()
        self.tamper()
        self.hook("command", session_id=A, command_name="v2-resume", command_args="reconcile")
        self.assertEqual(self.drift(), [".claude/settings.json"])
        self.assertIn("another session owns", self.refused_command(B, "v2-approve", "x"))
        # A takeover by another session needs the same reconciliation.
        self.assertIn("settings.json", self.refused_command(B, "v2-resume"))
        self.assertEqual(self.owner()["owner"]["session_id"], A)
        self.typed_by(B, "v2-resume", "reconcile")
        self.assertEqual((self.owner()["owner"]["session_id"], self.drift()), (B, []))

    def test_a_replaced_or_deleted_checkpoint_is_refused_and_not_adopted(self):
        self.start_run()
        path = self.root / ".ai-dev-state/session.json"
        original = path.read_text(encoding="utf-8")
        value = json.loads(original)
        value["counters"]["mediation"] = 1
        path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        self.assertIn("session.json", self.drift()[0])
        self.assertIn("checkpoint changed outside the framework", self.flow_refused("block", "x"))
        self.typed_by(A, "v2-resume", "reconcile")
        self.assertEqual(self.drift(), [])

    def test_the_approvals_store_is_part_of_the_fingerprint(self):
        self.start_run()
        folder = self.env.home / "approvals"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "forged.json").write_text("[]")
        stored = sorted(folder.glob("*.json"))
        self.assertEqual(self.drift(), [])  # a file of another key is not this project's store
        self.assertIsNotNone(stored)
        workflow_module = workflow()
        store = workflow_module._approval_path(self.root)
        store.write_text("[]", encoding="utf-8")
        self.assertEqual(self.drift(), ["the approvals store"])

    def test_a_git_hook_written_by_a_program_is_drift(self):
        self.start_run()
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.assertEqual(self.drift(), [".git/hooks/pre-commit"])
        self.assertIn(".git/hooks/pre-commit", self.flow_refused("next"))

    def test_an_allowance_for_a_commit_that_never_happened_does_not_survive_a_gate(self):
        self.start_run()
        workflow().expect_commit(self.root)  # the owner ran `git commit`, which then failed: HEAD did not move
        self.assertEqual(self.owner()["fingerprint"]["allowed_commits"], 1)
        self.new_spec()
        self.flow("next")  # a gate with no HEAD change closes the allowance
        self.assertEqual(self.owner()["fingerprint"]["allowed_commits"], 0)
        self.git("commit", "-q", "--allow-empty", "-m", "outside")
        self.assertEqual(self.drift(), ["HEAD"])

    def test_the_owner_cannot_stop_a_run_whose_checkpoint_changed_until_it_reconciles(self):
        self.start_run()
        path = self.root / ".ai-dev-state/session.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["counters"]["mediation"] = 1
        path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        self.assertIn("checkpoint changed outside the framework", self.refused_command(A, "v2-stop"))
        self.typed_by(A, "v2-resume", "reconcile")
        self.typed_by(A, "v2-stop")
        self.assertEqual(self.state()["status"], "suspended")

    def test_a_branch_or_head_move_outside_the_owner_is_drift(self):
        self.start_run()
        self.git("commit", "-q", "--allow-empty", "-m", "outside")
        self.assertEqual(self.drift(), ["HEAD"])
        self.assertIn("HEAD", self.flow_refused("next"))
        self.typed_by(A, "v2-resume", "reconcile")
        self.git("switch", "-q", "-c", "other")
        self.assertIn("the current branch", self.drift())

    def test_head_may_advance_only_by_the_commits_that_the_owner_ran(self):
        self.start_run()
        module = workflow()
        module.expect_commit(self.root)
        self.git("commit", "-q", "--allow-empty", "-m", "owner commit")
        self.assertEqual(self.drift(), [])  # reported without a re-baseline
        self.flow("block", "x")
        self.assertEqual(self.owner()["fingerprint"]["allowed_commits"], 1)
        module.expect_commit(self.root)
        self.git("commit", "-q", "--allow-empty", "-m", "second")
        self.git("commit", "-q", "--allow-empty", "-m", "third")
        self.assertEqual(self.drift(), ["HEAD"])

    def test_a_guard_allowed_commit_is_counted_for_the_owner_only(self):
        self.start_run()
        self.assertEqual(self.owner()["fingerprint"]["allowed_commits"], 0)
        self.assertIsNotNone(self.bash(A, "git commit -m x"))  # refused outside delivery: not counted
        self.assertIsNotNone(self.bash(B, "git commit -m x"))
        self.assertEqual(self.owner()["fingerprint"]["allowed_commits"], 0)

    def test_status_reports_drift_and_the_owner_without_the_session_id(self):
        self.start_run()
        status = self.flow("status")
        self.assertEqual(status["drift"], [])
        self.assertNotIn(A, json.dumps(status))

    def test_a_foreign_program_cannot_hide_a_change_by_resaving_the_owner_file(self):
        self.start_run()
        self.tamper()
        self.assertEqual(self.drift(), [".claude/settings.json"])
        # The owner file is itself in the protected set of the write tool.
        self.assertIsNotNone(self.as_session(B, "Write", file_path=str(self.owner_file)))


class Compatibility(Isolation):
    def test_session_json_keeps_its_schema_and_holds_no_owner_field(self):
        self.start_run()
        module = workflow()
        state = self.state()
        module.schema_check("session", state)
        self.assertFalse({"owner", "owners", "fingerprint"} & state.keys())
        schema = json.loads((Path(CORE_SCRIPTS).parent / "schemas/session.json").read_text())
        self.assertIs(schema["additionalProperties"], False)
        self.assertNotIn("owner", schema["properties"])

    def test_a_checkpoint_without_the_owner_file_loads_and_runs_as_before(self):
        self.typed("v2-task", REQUEST)
        self.assertFalse(self.owner_file.exists())
        self.assertEqual(self.flow("status")["phase"], "specify")
        self.assertNotIn("owner", self.flow("status"))
        self.assertIn("only ai-dev, git and gh", self.tool("Bash", command="npm start"))
        self.assertTrue(self.tool("Write", file_path="src/greet.py"))

    def test_removing_the_owner_file_is_a_rollback_to_the_global_guard(self):
        self.start_run()
        self.owner_file.unlink()
        self.assertIn("only ai-dev, git and gh", self.bash(B, "npm start"))
        self.assertEqual(self.flow("status")["run"], self.state()["run_id"])

    def test_the_owner_of_a_new_run_replaces_the_file_of_a_finished_one(self):
        self.start_run()
        first = self.owner()["run_id"]
        self.typed_by(A, "v2-stop", "abort")
        self.start_run(B)
        value = self.owner()
        self.assertNotEqual(value["run_id"], first)
        self.assertEqual((value["owner"]["session_id"], value["revision"]), (B, 1))

    def test_the_owner_keeps_every_restriction_of_the_workflow(self):
        self.start_run()
        for command in ("npm start", "docker ps", "python -m pytest", "git push", "git commit -m x",
                        "ai-dev flow status && ls"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(A, command))
        self.assertIn("G1", self.as_session(A, "Write", file_path=str(self.root / "src/greet.py")))
        self.assertIn("not available", self.as_session(A, "Mystery", x="y"))
        self.assertIn("permission bypass", self.as_session(A, "Bash", mode="bypassPermissions", command="git status"))


class Rollback(Isolation):
    """The tag v2.0.1 holds the guard and the state code of the release. It must ignore the owner file."""

    def old_scripts(self):
        repo = Path(CORE_SCRIPTS).parents[1]
        if subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", "v2.0.1^{commit}"],
                          capture_output=True).returncode:
            self.skipTest("no v2.0.1 tag in this clone")
        folder = self.env.base / "v201"
        if folder.exists():
            return folder / "core/scripts"
        folder.mkdir()
        archive = subprocess.run(["git", "-C", str(repo), "archive", "v2.0.1", "core"], capture_output=True,
                                 check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(folder)], input=archive, check=True)
        return folder / "core/scripts"

    def run_old(self, code):
        script = ("import sys, json\nsys.path.insert(0, %r)\nimport guard, workflow\nroot = %r\n"
                  % (str(self.old_scripts()), str(self.root))) + code
        done = subprocess.run([sys.executable, "-B", "-c", script], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_the_release_guard_loads_the_checkpoint_and_applies_the_global_guard_to_every_session(self):
        self.start_run()
        self.assertTrue(self.owner_file.exists())
        script = "\n".join([
            "out = []",
            "for session in (%r, %r):" % (A, B),
            "    event = {'session_id': session, 'tool_name': 'Bash', 'tool_input': {'command': 'npm start'},",
            "             'permission_mode': 'default'}",
            "    out.append(guard.pre_tool(root, event)['hookSpecificOutput']['permissionDecision'])",
            "out.append(workflow.status(root)['run'])",
            "print(json.dumps(out))"])
        decisions = self.run_old(script)
        self.assertEqual(decisions[:2], ["deny", "deny"])
        self.assertEqual(decisions[2], self.state()["run_id"])
        before = self.owner_file.read_bytes()
        self.run_old("workflow.block(root, 'rollback check')\nprint('[]')")
        self.assertEqual(self.owner_file.read_bytes(), before)  # the release ignores the file and keeps it


if __name__ == "__main__":
    unittest.main()
