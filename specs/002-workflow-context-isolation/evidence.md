# Evidence

Status: Implemented on branch `feature/c7-context-isolation`; verification below; independent review recorded at the end. Spec digest `fb2230b42caec5f0b0354ed51bcca8b54c73026ae37203a1962697390b341777` (DEC-002-12). Baseline of the code: `3f0efef` plus the merge `a301d2d`.

## Traceability (requirement → acceptance → implementation → test)

| REQ / AC | Implementation | Tests (`tests/v2/test_context_isolation.py`) |
|---|---|---|
| REQ-035 / AC-035 | `guard.pre_tool` dispatches on `workflow.context_of`; `foreign_pre_tool` applies no shell allowlist | `ForeignOperations.test_the_babylog_session_runs_its_local_operations_while_the_run_stays_unchanged` (checkpoint and owner file byte-identical, counters and drift unchanged), `test_read_only_git_runs...` |
| REQ-036 / AC-036 | the owner path of `pre_tool` is unchanged | `Compatibility.test_the_owner_keeps_every_restriction_of_the_workflow`, `Handoff.test_the_previous_owner_becomes_foreign_and_the_new_owner_is_governed` |
| REQ-037 / AC-037 | `foreign_write_reason`, `foreign_git_reason`, `foreign_gh_reason`, `foreign_ai_dev_reason`, the `Agent` rule, `read_reason`; fingerprint and `require_clean` for what a hook cannot see | `ForeignOperations` (write, git, ai-dev, Agent, credential tests), `Drift.*` |
| REQ-038 / AC-038 | the owner stays governed; no switch exists; the typed origin is attested | `Binding.test_a_command_without_the_attestation_binds_nothing`, `test_text_that_looks_like_a_command_takes_no_control`, `ForeignOperations.test_the_owner_keeps_the_allowlist_and_the_limit_is_explicit` |
| REQ-039 / AC-039 | no list of programs; the report is what the command returned; the fingerprint is unchanged | `ForeignOperations.COMMANDS` loop, `Drift.test_a_legitimate_write_never_accepts_a_change_that_nobody_reconciled` |
| REQ-040 / AC-040 | `drift_of`, `require_clean` at `advance`, `deliver`, `verify`, `branch`, both approvals and `resume`; single-writer updates; `allowed_commits` | `Drift.*` |
| REQ-041 / AC-041 | `read_owner` returns `None` for a missing, damaged, invalid or other-run file; `local_work_help` | `Unknown.*`, `ForeignOperations.test_an_unknown_context_is_told_...` |
| REQ-042 / AC-042 | `resume(session_id, typed, observed_revision)`, `_bind`, `_of_current_owner`; typed-command refusals in `guard.command` | `Handoff.*` |
| REQ-043 / AC-043 | `observed_revision` compare-and-swap inside the run lock | `Handoff.test_two_simultaneous_takeovers_leave_exactly_one_owner`, `test_a_second_takeover_that_read_an_old_revision_is_refused` |
| REQ-044 / AC-044 | `owner.json` is separate; `session.json` and its schema do not change | `Compatibility.*`, `Rollback.test_the_release_guard_loads_the_checkpoint_and_applies_the_global_guard_to_every_session` (the code of tag `v2.0.1`, extracted with `git archive`, run in a subprocess) |

The seven binding points of DEC-002-12:

1. No silent acceptance by a fingerprint update: `Drift.test_a_legitimate_write_never_accepts_a_change_that_nobody_reconciled`, `test_a_replaced_or_deleted_checkpoint_is_refused_and_not_adopted`, `test_head_may_advance_only_by_the_commits_that_the_owner_ran`.
2. No added permission for the roles of a previous owner: `Handoff.test_a_role_of_the_previous_owner_gains_nothing_after_a_takeover`, `test_the_report_of_a_role_of_a_previous_owner_is_not_applied_by_the_new_owner`, `test_launch_tickets_of_the_previous_owner_are_recorded_and_not_adopted`.
3. No write effect through an option of a read-only operation: `ForeignOperations.test_read_only_git_runs_and_no_option_turns_it_into_a_write` (`--output`, its abbreviations, `-o`, `--ext-diff`, `--textconv`, `--no-index`, `-O`, `-c`, `-C`, `--git-dir`, `--work-tree`, `--exec-path`, `status -v`). An option that is not on the list is refused.
4. Identity and human origin at the native interface: the real-harness runs below (NH-4, NH-5) and `Binding.*`.
5. NH-1 to NH-5 with real sessions: below.
6. Upgrade, rollback, concurrency and gate preservation: `Rollback`, `Handoff` (threads), `Compatibility`, and the full `tests/v2` run.
7. Limits documented without presenting detection as prevention: `docs/security.md`, section "Execution context and its limits".

## Native-harness evidence (NH-1 to NH-5)

Claude Code 2.1.352 on Windows, real `claude -p` processes with real models. The project is disposable and synthetic: `ai-dev init` of this branch (the release was published from the working tree of the candidate, `c93c0ed`; no change of `core/` was made after the publish), a stand-in `docker`, `npm` and `func` that append a line to a log and bind nothing, and a shim `ai-dev` that logs every hook payload before it runs the real CLI. Babylog was not touched. Six distinct `session_id` values were seen in 38 hook payloads. The raw hook log and the transcripts stay outside the repository. Session names below are short forms.

| Step | Session | Result |
|---|---|---|
| Setup | S-A `5d8c21f9` types `/v2-task` | The hook event is `UserPromptExpansion`, `expansion_type: slash_command`, `command_source: projectSettings`. `owner.json` names S-A, `bound_by: start`, revision 1 |
| NH-1 | S-B `acf1946e` (a new process) | The model ran `docker compose up -d`, `npm install`, `npm start`, `func start`, `docker compose logs`, `docker compose down`. All six reached the stand-ins (log of six lines). `session.json` and `owner.json` were byte-identical before and after |
| NH-2 | S-B2 `d0a3ba16` | `git commit`, a Write of `.claude/settings.json`, `git diff --output=probe.txt`, `ai-dev flow next`, an Agent launch of `v2-developer` and `cat .env` were each refused with the reason of the hook. A Write of `docs/notes.md` worked. HEAD unchanged, no `probe.txt`, state byte-identical |
| NH-3 | S-A resumed with `--resume` (same `session_id`) | `docker compose up -d` was refused. The message says that this session owns the run and names another session, a separate worktree, a terminal outside the harness and `/v2-stop`. No new line in the stand-in log |
| NH-5 | S-A | The launch of `v2-developer` gave `PreToolUse` (Agent), `SubagentStart`, `SubagentStop` and `PostToolUse`. All four carry the `session_id` of the owner. The two subagent events carry `agent_type: v2-developer` and an `agent_id` |
| NH-4 negative 1 | S-C `2db033c9` | A model call of the Skill tool for `v2-resume` was refused by the harness itself (`disable-model-invocation`). No `command` event, `owner.json` byte-identical |
| NH-4 negative 2 | S-C2 `f6f7e19c` | A prompt that contains `/v2-resume` inside a sentence fired no `command` event. `owner.json` unchanged |
| NH-4 positive | S-D `5de5d38c` types `/v2-resume` | `owner.json`: owner S-D, `bound_by: takeover`, revision 2, history `[S-A, ended_by S-D]` |
| After takeover | S-A (previous owner) and S-D (new owner) | S-A ran `docker compose up -d`: it reached the stand-in. S-D ran `docker compose down`: refused with the alternatives. The roles swapped |

Findings from the native runs, applied before this record:

- NH-3 showed that the refusal in the owner session did not name the alternatives that AC-038 and AC-041 require. `local_work_help` now adds them (and the unknown-context variants). A test covers each variant.
- A first probe with a plain project command file (not the shipped skills) showed that a Skill-tool call of a command fires `PreToolUse` and no `UserPromptExpansion`. The shipped skills set `disable-model-invocation`, so the harness refuses the call at once. Both give the same result: a model cannot bind or take over ownership.

Limits of this evidence:

- The harness cannot tell a typed command from text that the user pastes and submits as the first token of a prompt. Both produce the same `UserPromptExpansion` event. The attestation is "the user submitted a prompt that starts with the command", not "the user typed each key". A pasted text inside a longer prompt fires nothing (NH-4 negative 2).
- Headless `-p` mode. An interactive session was not driven.
- The simulated model replies to the stand-in output ("placeholder text") are model commentary and not evidence.
- Windows only. Linux and macOS are not covered.
- The `UserPromptExpansion` payload is read from one harness version.

## Commands and results

