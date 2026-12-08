from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import flowpolicy as fp


class GitPolicyTest(unittest.TestCase):
    def test_hook_bypass_force_push_merge_and_deletes_are_refused(self):
        refused = (["git", "commit", "--no-verify", "-m", "x"], ["git", "commit", "-nm", "x"],
                   ["git", "push", "--force"], ["git", "push", "-f", "origin", "work"],
                   ["git", "push", "--force-with-lease"], ["git", "push", "origin", "+work"],
                   ["git", "push", "origin", ":work"], ["git", "push", "--delete", "origin", "work"],
                   ["git", "push", "origin", "main"], ["git", "push", "origin", "HEAD:main"],
                   ["git", "merge", "work"], ["git", "branch", "-D", "work"], ["git", "reset", "--hard"],
                   ["gh", "pr", "merge", "1"], ["gh", "pr", "close", "1"], ["gh", "pr", "ready", "1"],
                   ["gh", "repo", "delete", "x"],
                   ["gh", "api", "graphql", "-f", "query=mutation{resolveReviewThread(input:{})}"],
                   ["/usr/bin/git", "push", "--force"], ["git.exe", "push", "-f"])
        for argv in refused:
            with self.subTest(argv=argv):
                self.assertTrue(fp.git_errors(argv, default_branch="main"), argv)

    def test_ordinary_commands_pass(self):
        for argv in (["git", "status", "--porcelain"], ["git", "add", "-A"], ["git", "commit", "-F", "m.txt"],
                     ["git", "push", "-u", "origin", "flow/2026-12-05"], ["git", "push"],
                     ["gh", "pr", "create", "--draft"], ["gh", "run", "watch", "1", "--exit-status"],
                     ["gh", "pr", "comment", "1", "--body-file", "x"]):
            with self.subTest(argv=argv):
                self.assertEqual(fp.git_errors(argv), [])
        self.assertTrue(fp.git_errors([]))


class CommitTest(unittest.TestCase):
    def test_subject_shape_and_imperative_heuristic(self):
        for ok in ("feat(v2): add launcher", "fix: stop a stale lock", "docs(readme)!: replace the guide"):
            self.assertEqual(fp.commit_errors(ok + "\n"), [], ok)
        for bad in ("Add launcher", "feat: Added launcher", "feat: adds launcher", "feat: adding it",
                    "wip(v2): add x", "feat(v2): add launcher.", "feat(v2): " + "x" * 80):
            with self.subTest(bad=bad):
                self.assertTrue(fp.commit_errors(bad))

    def test_body_must_carry_decisions_and_deviations(self):
        body = "feat(v2): add gate\n\nDecisions: DA-004 (settled)\nDeviations: REV-01 - fixture\n"
        self.assertEqual(fp.commit_errors(body, decisions=["DA-004"], deviations=["REV-01"]), [])
        self.assertEqual(len(fp.commit_errors("feat: add gate\n\nnothing", decisions=["DA-004"],
                                              deviations=["REV-01"])), 4)
        self.assertTrue(fp.commit_errors("feat: add gate\nno blank line"))


class RunFactsTest(unittest.TestCase):
    def test_branch_and_tree(self):
        self.assertEqual(fp.run_branch("2026-12-05", "main"), "flow/2026-12-05")
        for bad in ("2026-12-5", "x/../y", ""):
            with self.assertRaises(ValueError):
                fp.run_branch(bad, "main")
        self.assertTrue(fp.tree_errors(" M a.py\n"))
        self.assertEqual(fp.tree_errors(" M a.py\n", resumable=True), [])
        self.assertEqual(fp.tree_errors(""), [])

    def test_session_budgets(self):
        self.assertEqual([fp.session_action(n) for n in (0, 15, 16, 30)],
                         ["continue", "continue", "stop-at-boundary", "stop-at-boundary"])
        self.assertEqual(fp.session_action(12, mediation=True), "stop-at-boundary")
        self.assertEqual(fp.session_action(11, mediation=True), "continue")


class CiModeTest(unittest.TestCase):
    def mode(self, text, branch="flow/2026-12-05"):
        return fp.ci_mode([text], branch, "main")

    def test_push_filter_and_pull_request_forms(self):
        self.assertEqual(self.mode("on: push\n")["mode"], "push")
        self.assertEqual(self.mode("on: [push, pull_request]\n")["mode"], "push")
        self.assertEqual(self.mode("on:\n  push:\n    branches: [main]\n  pull_request:\n    branches: [main]\n")["mode"],
                         "pull-request")
        self.assertEqual(self.mode("on:\n  push:\n    branches:\n      - 'flow/**'\n")["mode"], "push")
        self.assertEqual(self.mode("on:\n  push:\n    branches-ignore: ['flow/**']\n")["mode"], "none")
        self.assertEqual(self.mode("on:\n  pull_request:\n    branches: [develop]\n")["mode"], "none")
        self.assertEqual(self.mode("name: x\njobs: {}\n")["mode"], "none")
        self.assertEqual(fp.ci_mode([], "flow/2026-12-05", "main")["mode"], "none")

    def test_path_filters_can_leave_a_commit_without_a_run(self):
        result = self.mode("on:\n  push:\n    paths: ['src/**']\n")
        self.assertEqual(result, {"mode": "push", "may_have_no_run": True})

    def test_this_repository_workflow_is_pull_request_and_branch_push(self):
        text = (ROOT / ".github/workflows/v2-validation.yml").read_text(encoding="utf-8")
        self.assertEqual(fp.ci_mode([text], "feature/v2-architecture", "master")["mode"], "push")
        self.assertEqual(fp.ci_mode([text], "flow/2026-12-05", "master")["mode"], "pull-request")


class CiDecisionTest(unittest.TestCase):
    def test_missing_run_is_reported_and_never_treated_as_success(self):
        self.assertEqual(fp.ci_decision(None, reruns_used=0)["action"], "report")

    def test_infrastructure_failure_is_rerun_once_then_counts(self):
        run = {"conclusion": "failure", "failure_summary": "The runner lost network connection"}
        self.assertEqual(fp.ci_decision(run, reruns_used=0)["action"], "rerun-failed")
        self.assertEqual(fp.ci_decision(run, reruns_used=1)["action"], "fix-round")
        self.assertEqual(fp.ci_decision({"conclusion": "cancelled"}, reruns_used=0)["action"], "rerun-failed")

    def test_code_failure_goes_to_a_fix_round_and_success_continues(self):
        failed = {"conclusion": "failure", "failure_summary": "AssertionError in test_x"}
        self.assertEqual(fp.ci_decision(failed, reruns_used=0)["action"], "fix-round")
        self.assertEqual(fp.ci_decision({"conclusion": "success"}, reruns_used=0)["action"], "continue")


if __name__ == "__main__":
    unittest.main()


def epic(slug, state="in-progress", depends_on=(), pending=1):
    return {"slug": slug, "title": slug.title(), "path": f"docs/epics/{state}/{slug}.md", "state": state,
            "depends_on": list(depends_on), "pending": pending}


class EpicOrderTest(unittest.TestCase):
    def test_scope_is_all_or_named_and_an_unknown_name_stops(self):
        epics = [epic("a"), epic("b", "backlog"), epic("c", "done")]
        self.assertEqual([e["slug"] for e in fp.select_epics(epics)], ["a", "b"])
        self.assertEqual([e["slug"] for e in fp.select_epics(epics, ["B"])], ["b"])
        self.assertEqual([e["slug"] for e in fp.select_epics(epics, ["a", "docs/epics/backlog/b.md"])], ["a", "b"])
        for name in ("zzz", "c"):
            with self.assertRaisesRegex(ValueError, "no epic matches"):
                fp.select_epics(epics, [name])

    def test_dependencies_order_each_folder_and_in_progress_goes_first(self):
        epics = [epic("late", depends_on=["early"]), epic("early"), epic("back", "backlog")]
        ordered, skipped, nothing = fp.order_epics(epics, epics)
        self.assertEqual([e["slug"] for e in ordered], ["early", "late", "back"])
        self.assertEqual((skipped, nothing), ([], []))

    def test_external_unmet_dependency_is_skipped_with_a_reason_and_propagates(self):
        everything = [epic("a", depends_on=["x"]), epic("b", depends_on=["a"]), epic("c"),
                      epic("x", "backlog"), epic("y", "done"), epic("d", depends_on=["y"])]
        scope = [e for e in everything if e["slug"] in {"a", "b", "c", "d"}]
        ordered, skipped, _ = fp.order_epics(scope, everything)
        self.assertEqual([e["slug"] for e in ordered], ["c", "d"])
        self.assertEqual({s["slug"] for s in skipped}, {"a", "b"})
        self.assertIn("depends on x", skipped[0]["reason"])

    def test_cycle_stops_and_an_epic_with_nothing_pending_gets_no_work(self):
        cycle = [epic("a", depends_on=["b"]), epic("b", depends_on=["a"])]
        with self.assertRaisesRegex(ValueError, "cycle"):
            fp.order_epics(cycle, cycle)
        quiet = [epic("a", pending=0), epic("b")]
        ordered, _, nothing = fp.order_epics(quiet, quiet)
        self.assertEqual(([e["slug"] for e in ordered], nothing), (["b"], ["a"]))


def note(author, body, at, url="u"):
    return {"author": author, "body": body, "createdAt": at, "url": url}


class FeedbackTest(unittest.TestCase):
    def test_resolved_and_answered_threads_are_skipped(self):
        threads = [
            {"id": "1", "isResolved": True, "comments": [note("u", "x", "2026-01-01")]},
            {"id": "2", "isResolved": False, "comments": [note("u", "fix", "2026-01-01"),
                                                           note("bot", "Addressed\n" + fp.MARKER, "2026-01-02")]},
            {"id": "3", "isResolved": False, "comments": [note("u", "fix", "2026-01-01"),
                                                           note("bot", "Addressed\n" + fp.MARKER, "2026-01-02"),
                                                           note("u", "still wrong", "2026-01-03")]},
            {"id": "4", "isResolved": False, "comments": [note("u", "new", "2026-01-04")]}]
        result = fp.pending_feedback(threads, [], [], user="u")
        self.assertEqual([t["id"] for t in result["threads"]], ["3", "4"])

    def test_review_bodies_and_comments_are_read_only_after_the_last_marked_reply(self):
        reviews = [note("u", "old review", "2026-01-01"), note("u", "new review", "2026-01-05")]
        comments = [note("u", "old", "2026-01-01"), note("bot", "done " + fp.MARKER, "2026-01-02"),
                    note("u", "new", "2026-01-06")]
        result = fp.pending_feedback([], reviews, comments, user="u")
        self.assertEqual([c["body"] for c in result["reviews"]], ["new review"])
        self.assertEqual([c["body"] for c in result["comments"]], ["new"])
        self.assertEqual(fp.pending_feedback([], reviews, [], user="u")["reviews"], reviews)

    def test_reply_names_a_commit_and_never_resolves(self):
        self.assertEqual(fp.reply_text("abc1234", "renamed the field"),
                         "Addressed in abc1234: renamed the field\n" + fp.MARKER)
        for sha, text in (("zzz", "x"), ("abc1234", ""), ("abc1234", "two\nlines")):
            with self.assertRaises(ValueError):
                fp.reply_text(sha, text)

    def test_a_flagged_comment_quotes_the_rule_and_waits_for_the_user(self):
        flag = fp.flag_reply_text("R-7", "must", "Names describe the real behavior.")
        self.assertTrue(flag.startswith('R-7 (MUST): "Names describe the real behavior."\n'))
        self.assertIn("/flow confirm R-7", flag)
        for rule_id, level, rule in (("R-7", "may", "x"), ("", "must", "x"), ("R 7", "must", "x"),
                                     ("R-7", "should", "two\nlines")):
            with self.subTest(rule_id=rule_id, level=level), self.assertRaises(ValueError):
                fp.flag_reply_text(rule_id, level, rule)
        asked = {"id": "9", "isResolved": False, "comments": [note("u", "rename it to result", "2026-01-01T10:00:00Z"),
                                                              note("bot", flag, "2026-01-02T10:00:00Z")]}
        self.assertEqual(fp.pending_feedback([asked], [], [], user="u")["threads"], [])
        # The host may post the flag from the user's own account: the thread still waits, unconfirmed.
        own = dict(asked, comments=[asked["comments"][0], note("u", flag, "2026-01-02T10:00:00Z")])
        self.assertEqual(fp.pending_feedback([own], [], [], user="u")["threads"], [])
        self.assertEqual(fp.flag_state(own, user="u"), {"rule": "R-7", "level": "must", "confirmed": False,
                                                         "conflict": False})
        self.assertIsNone(fp.flag_state(dict(asked, comments=asked["comments"][:1]), user="u"))

        def answered(body, author="u", at="2026-01-03T10:00:00Z", thread=asked):
            return dict(thread, comments=thread["comments"] + [note(author, body, at)])
        for thread in (answered("yes, apply it"), answered("no, do not apply /flow confirm R-7"),
                       answered("/flow confirm R-8"), answered("/flow confirm R-7", author="someone"),
                       answered("/flow confirm R-7", at="2026-01-01T09:00:00Z"),
                       answered("/flow confirm R-7", at="2026-01-03T10:00:00"),
                       answered("/flow confirm R-7", at="tomorrow"),
                       answered("/flow confirm R-7\n" + fp.MARKER)):
            with self.subTest(thread=thread["comments"][-1]):
                self.assertFalse(fp.flag_state(thread, user="u")["confirmed"])
        confirmed = answered("/flow confirm R-7\nThe team renamed it on purpose.")
        self.assertEqual(fp.flag_state(confirmed, user="u"), {"rule": "R-7", "level": "must", "confirmed": True,
                                                               "conflict": False})
        self.assertEqual(fp.pending_feedback([confirmed], [], [], user="u")["threads"], [confirmed])
        # The same flag posted again needs a confirmation below it.
        again = answered(flag, author="bot", at="2026-01-04T10:00:00Z", thread=confirmed)
        self.assertEqual(fp.flag_state(again, user="u"), {"rule": "R-7", "level": "must", "confirmed": False,
                                                           "conflict": False})
        # Anybody can post a flag: flags that disagree on the rule or the level are never confirmed.
        conflict = {"rule": None, "level": None, "confirmed": False, "conflict": True}
        for other in (fp.flag_reply_text("R-7", "should", "Names describe the real behavior."),
                      fp.flag_reply_text("R-9", "must", "Short names."), "see above\n" + fp.FLAG_MARKER):
            with self.subTest(other=other):
                downgraded = answered("/flow confirm R-7", at="2026-01-05T10:00:00Z",
                                      thread=answered(other, author="someone", at="2026-01-04T10:00:00Z"))
                self.assertEqual(fp.flag_state(downgraded, user="u"), conflict)
        # A quoted flag is not a flag.
        quoted = answered("/flow confirm R-7\n> " + fp.FLAG_MARKER, at="2026-01-04T10:00:00Z", thread=confirmed)
        self.assertEqual(fp.flag_state(quoted, user="u")["confirmed"], True)
        self.assertEqual(fp.pending_feedback([quoted], [], [], user="u")["threads"], [quoted])

    def test_a_comment_round_triages_every_pending_comment_and_applies_flags_only_as_confirmed(self):
        flag = fp.flag_reply_text("R-7", "must", "Names describe the real behavior.")
        flagged = {"id": "9", "isResolved": False, "comments": [note("u", "rename it", "2026-01-01T10:00:00Z"),
                                                                note("bot", flag, "2026-01-02T10:00:00Z"),
                                                                note("u", "/flow confirm R-7", "2026-01-03T10:00:00Z")]}
        downgrade = fp.flag_reply_text("R-7", "should", "Names describe the real behavior.")
        downgraded = dict(flagged, comments=flagged["comments"][:2] + [
            note("someone", downgrade, "2026-01-02T11:00:00Z"), note("u", "/flow confirm R-7", "2026-01-03T10:00:00Z")])
        declined = dict(flagged, comments=flagged["comments"][:2] + [note("u", "no, do not apply",
                                                                          "2026-01-03T10:00:00Z")])
        plain = {"id": "8", "isResolved": False, "comments": [note("u", "add a test", "2026-01-01T10:00:00Z")]}
        review = note("u", "please also update the docs", "2026-01-05T10:00:00Z", url="r1")
        must = dict(id="9", kind="contradicts-standard", rule="R-7", level="must")
        change = dict(id="8", kind="change")

        def errors(threads, items, reviews=(), exceptions=(), deviations=()):
            waiting = fp.pending_feedback(threads, list(reviews), [], user="u")
            triage = dict(fix_request=items, must_exceptions=list(exceptions), deviations=list(deviations))
            return fp.comment_round_errors(triage, waiting, user="u")
        self.assertEqual(errors([plain, flagged], [change, must, dict(id="r1", kind="reply-only")], [review],
                                ["R-7"]), [])
        cases = (
            ("8 has no triage entry", [plain, flagged], [must], ["R-7"], ()),
            ("r1 has no triage entry", [plain], [change], (), (), [review]),
            ("more than one triage entry", [plain], [change, dict(change, kind="reply-only")], (), ()),
            ("7 names no pending comment", [plain], [change, dict(id="7", kind="change")], (), ()),
            ("only a contradicts-standard item names a rule", [plain], [dict(change, rule="R-7")], (), ()),
            ("carries a flag", [flagged], [dict(id="9", kind="change")], ["R-7"], ()),
            ("flag it in the thread", [declined], [must], ["R-7"], ()),
            ("names no rule ID and level", [flagged], [dict(id="9", kind="contradicts-standard")], ["R-7"], ()),
            (r"names R-7 \(SHOULD\) but the user confirmed R-7 \(MUST\)", [flagged], [dict(must, level="should")],
             (), [dict(rule="R-7", justification="the team agreed")]),
            ("needs a MUST exception", [flagged], [must], ["R-77"], ()),
            ("flags in its thread disagree", [downgraded], [dict(must, level="should")], (),
             [dict(rule="R-7", justification="the team agreed")]),
            ("flags in its thread disagree", [downgraded], [must], ["R-7"], ()),
            ("not in a review thread", [plain], [change, dict(must, id="r1")], ["R-7"], (), [review]),
        )
        for text, threads, items, exceptions, deviations, *reviews in cases:
            with self.subTest(text=text):
                found = errors(threads, items, *(reviews or [()]), exceptions, deviations)
                self.assertTrue(any(re.search(text, e) for e in found), found)
        self.assertEqual(errors([declined], [dict(id="9", kind="reply-only")]), [])
        self.assertEqual(errors([fp.pending_feedback([flagged], [], [], user="u")["threads"][0]], [must],
                                exceptions=["R-7"]), [])

    def test_a_should_deviation_is_justified_in_the_pull_request_description(self):
        text = chr(10).join(fp.SECTIONS[:4] + ("- R-7: the generated client keeps its names",) + fp.SECTIONS[4:])
        self.assertEqual(fp.deviation_justification_errors(text, ["R-7"]), [])
        for broken in (text.replace("- R-7: the", "- R-77: the"),
                       text.replace(": the generated client keeps its names", ":"),
                       chr(10).join(fp.SECTIONS[:5] + ("- R-7: in the wrong section",) + fp.SECTIONS[5:]), None,
                       # Only a whole heading line that a reader sees opens the section.
                       text.replace(fp.SECTIONS[3], "Not a heading: " + fp.SECTIONS[3]),
                       text.replace(fp.SECTIONS[3], fp.SECTIONS[3] + " (none)"),
                       "<!--\n" + fp.SECTIONS[3] + "\n- R-7: hidden\n-->\n" + text.replace("- R-7: the", "- R-77: the"),
                       text.replace("- R-7: the generated client keeps its names",
                                    "<!-- - R-7: the generated client keeps its names -->"),
                       text.replace("- R-7: the generated client keeps its names",
                                    "```\n- R-7: the generated client keeps its names\n```")):
            with self.subTest(description=broken):
                self.assertRegex(fp.deviation_justification_errors(broken, ["R-7"])[0], "justify .* R-7")


class ServiceFreshnessTest(unittest.TestCase):
    REV = "a" * 40

    def service(self, **changes):
        value = dict(name="backend", started_revision=self.REV, started_at="2026-01-02T10:00:00Z",
                     last_change_at="2026-01-02T09:00:00Z")
        return {**value, **changes}

    def test_a_service_started_before_the_revision_or_the_last_change_is_stale(self):
        self.assertEqual(fp.stale_service_errors([], revision=self.REV), [])
        self.assertEqual(fp.stale_service_errors([self.service()], revision=self.REV), [])
        # 10:30+01:00 is 09:30Z: after the change at 09:00Z, although the text sorts before it.
        self.assertEqual(fp.stale_service_errors([self.service(started_at="2026-01-02T10:30:00+01:00")],
                                                 revision=self.REV), [])
        cases = ((dict(started_revision="b" * 40), "run revision"),
                 (dict(last_change_at="2026-01-02T11:00:00Z"), "last source change"),
                 (dict(last_change_at="2026-01-02T10:00:00Z"), "last source change"),
                 (dict(started_at="2026-01-02T09:30:00+01:00", last_change_at="2026-01-02T09:00:00Z"),
                  "last source change"),
                 (dict(started_at=""), "no valid start time"),
                 (dict(last_change_at=None), "no valid start time"),
                 (dict(started_at="2026-01-02T10:00:00"), "no valid start time"),
                 (dict(last_change_at="yesterday"), "no valid start time"))
        for changes, text in cases:
            with self.subTest(changes=changes):
                errors = fp.stale_service_errors([self.service(), self.service(name="web", **changes)],
                                                 revision=self.REV)
                self.assertEqual(len(errors), 1)
                self.assertRegex(errors[0], "^web .*" + text + ".*restart it before testing$")


class PullRequestTest(unittest.TestCase):
    def test_one_pull_request_and_draft_until_complete(self):
        branch = "flow/2026-12-05"
        self.assertEqual(fp.pull_request_errors([], branch, complete=False), [])
        draft = {"head": branch, "draft": True}
        self.assertEqual(fp.pull_request_errors([draft, {"head": "other", "draft": False}], branch, complete=False), [])
        self.assertTrue(fp.pull_request_errors([draft, draft], branch, complete=True))
        self.assertTrue(fp.pull_request_errors([{"head": branch, "draft": False}], branch, complete=False))
        self.assertEqual(fp.pull_request_errors([{"head": branch, "draft": False}], branch, complete=True), [])

    def test_description_has_every_section_in_order(self):
        text = "\n\n".join(fp.SECTIONS)
        self.assertEqual(fp.description_errors(text), [])
        self.assertEqual(len(fp.description_errors("## Summary")), 5)
        self.assertEqual(fp.description_errors("\n".join(reversed(fp.SECTIONS))), ["sections are out of order"])
        self.assertEqual(fp.description_errors("  " + text.replace("## CI", "## CI  ")), [])
        # A section is a whole heading line that a reader sees.
        for hidden in ("<!-- ## CI -->", "<!--\n## CI\n-->", "```\n## CI\n```", "~~~~\n## CI\n~~~~",
                       "See ## CI", "## CI results", "<!-- unclosed\n## CI"):
            with self.subTest(hidden=hidden):
                self.assertEqual(fp.description_errors(text.replace("## CI", hidden)), ["missing section: ## CI"])


class OutputLimitTest(unittest.TestCase):
    def test_long_output_goes_to_a_file_and_the_session_reads_a_tail(self):
        short = fp.tail_for_context("a\nb", "log.txt")
        self.assertEqual((short["save_to"], short["omitted"]), (None, 0))
        text = "\n".join(str(n) for n in range(250))
        long = fp.tail_for_context(text, "log.txt")
        self.assertEqual((long["save_to"], long["omitted"], len(long["show"].split("\n"))), ("log.txt", 150, 100))
        self.assertEqual(long["full"], text)
