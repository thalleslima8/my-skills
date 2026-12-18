# Evidence

Baseline [my-skills v2.0.0](https://github.com/thalleslima8/my-skills/tree/00c294086c5c4eb9d7b27e21fcc6e68bb0620930). This record separates operator observations, engine reproduction and native probes.

## Evidence classes

| Class | What ran | What it shows | What it does not show |
|---|---|---|---|
| Simulated hooks | Real engine and guard; hook events written by the probe | Engine and guard decisions for a given event | That the harness sends those events |
| Native probe | Real Claude Code; probe hooks only, framework not installed | Which events and fields the harness sends | The behaviour of the installed framework |
| Native with framework | Real Claude Code; candidate build installed in a disposable project | The behaviour of the installed framework | The extension interface; other platforms |

The T-03 and F-06 sections below use the same classes.

Only the section "Native validation with the framework installed" validates the installed framework. The other sections were recorded before the implementation.

## Operator report, anonymized

1. A full Draft passed spec check. The spec run entered assess without an attached folder.
2. Analyst and Architect each finished twice before attachment. Four times the caller saw “The subagent ended without delivering a report through SubagentHandback, so no report was delivered.”
3. The operator attached the existing folder. Status showed needs: [] in assess. Next advanced to mediate. That phase also showed needs: []. The operator stopped advancing. No approval or delivery was observed.
4. SendMessage was explicitly denied. No denial of SubagentHandback was observed. The permission mode, raw hook input and persisted assessment values are unknown.

## Engine reproduction (simulated hooks)

2026-12-17, Windows 11, Python 3.13, unchanged engine code, disposable Git projects, simulated hook events.

| Finding | Input | Result |
|---|---|---|
| F-01 P1 confirmed | analyst message null, architect message blank | Both counted. next moved to mediate. |
| F-02 P1 confirmed | mediate with no comparison | needs was empty. next moved to draft. |
| F-03 P1 confirmed | both roles stopped, then attach | Both counted. next moved to mediate. Status became Refining. |
| F-03 P1 confirmed | reviewed draft changed after the reports | next moved to mediate. |
| F-05 P2 confirmed | unattached run | needs named only spec new. attach was not mentioned. |
| Already correct | analyst stopped twice | architect stayed required (AC-002 is a regression guard). |
| F-04 guard | SubagentHandback from analyst, architect or orchestrator | Refused: deny by default. |

## Native probes (framework not installed)

2026-12-17, Claude Code 2.1.352, Windows 11, `claude -p`, disposable project, project hooks only, one general-purpose subagent with a synthetic marker. The probe hooks recorded event names, tool names and whether the marker was present. The framework was not installed; the refusal case imitates the guard decision.

| Mode | SubagentHandback hooks | SubagentStop last_assistant_message | Caller |
|---|---|---|---|
| default | not called | holds the report | received the report |
| auto | PreToolUse and PostToolUse; input key `message`; agent_id present; response success true | null | received the report |
| auto, PreToolUse refuses the tool | PreToolUse | holds unsent text | received the exact notice of operator report item 2 |

F-04 is confirmed as P1. The refusal by `guard.pre_tool` reproduces the reported notice. It is an inference that the operator used auto mode.

Consequences:

- Permitting the tool is not sufficient. In auto mode `record_role` receives null. Review, security and deviation blocks are then never recorded, so feature, task, bugfix, pr-feedback and review runs cannot pass review. This is from static reading of `record_role` and the probe; no full native run of those workflows was performed.
- The brief leak check uses lines of the recorded assessment. With a null message it cannot detect a leak.
- One subagent can produce more than one SubagentStop event.

## T-03 probes: metadata and delivery cases

2026-12-18, Claude Code 2.1.352, Windows 11, `claude -p`, disposable project, probe hooks only, synthetic v2-analyst and v2-architect agents, model Sonnet 5.5. Framework not installed.

| Event | Identifiers observed |
|---|---|
| PreToolUse of Agent | tool_use_id, session_id, prompt_id, tool_input.subagent_type, run_in_background |
| SubagentStart | agent_id, agent_type, session_id, prompt_id. No tool_use_id. No permission_mode. |
| PreToolUse and PostToolUse of SubagentHandback | agent_id, agent_type, session_id, tool_use_id of the handback call |
| SubagentStop | agent_id, agent_type, permission_mode |
| PostToolUse of Agent, foreground | tool_use_id of the launch; response agentId, agentType; in auto also handback and handbackReport (text, toolUseId) |
| PostToolUse of Agent, background | tool_use_id and response agentId at launch, before the report |

| Case | Observed |
|---|---|
| auto, foreground | Handback hooks, success true, stop message null, launch result handback `send`. |
| auto, two background roles | Events of the two agents interleave. Each handback carries its own agent_id. |
| default, two background roles | No handback. The stop event holds the report. |
| default, acceptEdits, dontAsk, plan, foreground | No handback. The stop event holds the report. No handback field. |
| auto, agent told not to call the handback | A stop event with text came first. The harness then required the call. A second stop had no text. |
| auto, agent told to call twice | One hook pair. Whether a second call was attempted is not known. |
| auto, handback refused by PreToolUse | Two refused calls, no PostToolUse and no failure event, several stop events with text, launch result handback `withheld`. |

| auto, two background requests, project setting env CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 | run_in_background absent from the tool input. Both launches completed in the foreground, at the same time, each with launch result handback `send`. |

Conclusions:

- A launch can be correlated with an agent, but not by one event before the report. SubagentStart lacks the launch tool_use_id. The spec therefore permits one unbound ticket for each role and confirms the binding with the launch result.
- In auto mode a stop message can exist for a report that was not delivered.
- In background launches the handback outcome `withheld` or `flagged` of the launch result is not available.

Not verified:

- A handback flagged or withheld by the auto mode review. It was not provoked. The observed `withheld` value came from a hook refusal.
- Interactive sessions and the VS Code extension.
- Resumption of an agent. The guard refuses SendMessage during a run.
- bypassPermissions is refused by the framework and was not probed.

## F-06: concurrent writes

2026-12-18, simulated hooks, real `record_role` in two processes started at the same instant, 20 trials, Windows 11. 20 of 40 writes were lost: 19 FileExistsError from the state lock and 1 stale digest refusal. F-06 P1 is confirmed for simultaneous writes. The frequency with real harness timing is not measured. Linux was not run.

## D-12 probes: foreground feasibility and delivery records

2026-12-18, Claude Code 2.1.352 and the 2.1.351 binary of the VS Code extension, probe hooks only. "VS Code entry point" means `CLAUDE_CODE_ENTRYPOINT=claude-vscode`; the extension UI was not driven.

| Case | Observed |
|---|---|
| CLI `-p`, run_in_background omitted | Background (`async_launched`). |
| CLI `-p`, hook injects false | Foreground, `completed`, handback `send`. |
| CLI `-p`, hook refuses explicit true | Refusal honored; relaunch with false completed. |
| CLI `-p`, two forced foreground roles | Ran at the same time; both completed. |
| CLI `-p`, CLAUDE_AUTO_BACKGROUND_TASKS=1 | A foreground launch became `async_launched` after 120 s. |
| VS Code entry point | No run_in_background parameter; explicit and injected false dropped; agent frontmatter `background: false` ignored; every launch asynchronous. Option C not viable. |
| VS Code entry point, CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 | Two roles in parallel, both `completed` with `send` (option A works). |
| VS Code entry point, background delivery | Main transcript entry with origin kind `peer`, handback true, senderTaskId equal to the agent ID, handbackReportText, handbackToolUseId equal to the hook's call ID. |
| VS Code entry point, refused handback | Main transcript entry of kind task-notification with a noReportNote; no peer entry. |
| UserPromptSubmit | Fires with the delivered report, without an origin field. Not used as confirmation. |

## Issue 3 probe

Same date and version, prompt on standard input of `claude -p`, project command `v2-probe`.

| Input | UserPromptSubmit | UserPromptExpansion |
|---|---|---|
| typed command | yes | yes |
| two blank lines, then command | yes, raw text | no |
| command inside pasted_content tags | yes, raw text | no |

The VS Code text box was not tested.

## Static references at the release tag

- [record_role](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L395-L410), [assess and mediate gates](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L807-L814), [attach](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L326-L337), [guard](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/guard.py#L99-L127), [entry text](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/workflows/entries.json#L10-L11).

## Native validation with the framework installed

2026-12-18, Claude Code 2.1.352, Windows 11, `claude -p` with stream-json input, disposable Git projects, synthetic data, project settings only. "VS Code entry" means `CLAUDE_CODE_ENTRYPOINT=claude-vscode`; the extension interface was not driven. The candidate build was a clean worktree of the branch (content of a branch commit, no tag). An approval command in these runs was fixture input typed by the probe. It is not a maintainer approval.

| Case | Build | Outcome |
|---|---|---|
| `/v2-spec`, auto, VS Code entry | cdc44db | Pass. Analyst and architect confirmed by the transcript record; comparison recorded; stopped at approval. |
| `/v2-feature`, auto, VS Code entry, after a fixture approval | cdc44db | Pass. Architect, developer (2), tester, reviewer and security accepted and confirmed; review bound to content; AC-001 pass; two low findings open; stopped in deliver. |
| `/v2-spec`, default mode, VS Code entry | cdc44db | Pass. Source is the stop message; both accepted; comparison; approval. |
| `/v2-spec`, auto, CLI entry point | cdc44db | Pass. Confirmed handbacks; one justified no-findings; comparison; approval. |
| `/v2-spec`, auto, VS Code entry, released 2.0.0 | v2.0.0 | Original incident reproduced: no report was delivered, next moved to mediate with empty needs, two assessments recorded. |
| Upgrade of that project to the candidate (fixture-only version label 2.0.2), run already in draft | after f750aa7 | Pass. Check and doctor ok, six hooks installed, user permissions kept; `flow next` refused and named `flow reassess`. |
| `flow reassess`, then both assessors again, auto, VS Code entry | after f750aa7 | Pass. History kept the reassess; both accepted and confirmed; comparison; approval. |
| Prompt with blank lines before `/v2-spec` | cdc44db | Pass. The user saw the hint; no run started. |
| Background general-purpose agent with no run state, auto | cdc44db | Pass. Launched and handed back; no refusal and no record. |

The repository version metadata was not changed; the 2.0.2 label existed only in the disposable release copy. In one fixture, a stale `build/` directory in the copied release source made `pip` install an older CLI. The repository has no such directory.

Not run natively at this stage: flagged or withheld auto mode review; interactive CLI or extension interface; Linux; task, bugfix, review and pr-feedback workflows; architect deviation; foreground-only confirmation in the installed framework (run later, see the final review section).

## Final review blockers R4 to R6

2026-12-18, Claude Code 2.1.352, Windows 11, `claude -p`, VS Code entry, disposable projects, probe hooks only, a synthetic echo agent. Framework not installed.

| Case | Observed delivered text |
|---|---|
| auto, outer blank lines and spaces, tab, non-ASCII | Equal to the handback message in the foreground result and in the background record. |
| auto, 43,499 characters | Equal in both. No truncation at this size. |
| auto, lines that imitate harness tags and a turn (`system-reminder`, `teammate-message`, `channel`, `task-notification`, `function_results`, `Human:`) | A backslash inserted after `<` or `</`, and `Human\:`. `<b>`, `</div>` and `<=` unchanged. No `flagged` mark and no `handbackNote`. |
| default, foreground | Launch result content: an optional `[harness: ...]` note block, then the neutralized report. The stop message has no outer white space; the content can have it. |
| default, background | No structured content; the report is in message text only. |

Before the fixes, the new regression tests failed on 78755c6: 31 failures and 1 error in 46 tests.

### With the framework installed, after the fixes

Candidate: a disposable clone at 1bd1de9 plus one fixture-only commit with the version label 2.0.2. Model Sonnet 5.5 for every role. The approval line was fixture input typed by the probe.

| Case | Outcome |
|---|---|
| `/v2-spec`, auto, VS Code entry (background) | Pass. Both reports confirmed with content comparison; comparison recorded; approval. |
| `/v2-feature`, auto, VS Code entry | Pass. Architect, developer (2), tester, reviewer and security accepted and confirmed; review bound; AC-001 pass; phase deliver. The developer stopped once for an undeclared checklist; a fixture answer waived it. |
| `/v2-spec`, default, CLI entry, background tasks disabled | Pass. Two foreground results; stop messages match the result content. |
| `/v2-spec`, auto, CLI entry, background tasks disabled | Pass. Two foreground results with handback `send`; delivered text matches. |

Not run natively: a rejected content comparison, a pending or withheld reviewer or security launch, and a reused finding ID. These are simulated only.

## Regression

Local, Windows 11, Python 3.13, 2026-12-18, after the fixes of R4 to R6.

| Suite | Result |
|---|---|
| `tests/v2` | 438 run, OK, 8 skipped (symlink tests among them: no privilege on this host) |
| `plugins/workflow/skills/api/tests` | 147 run, OK, 9 skipped |
| `tests/isolation` | 7 skipped: not run on this host |
| `scripts/legacy_guard.py check` | legacy surface matches the lock (39 files) |

These results are for the code of e4d3dea. CI runs the final commit.

## Acceptance coverage

Simulated tests are in `tests/v2`. "Native" refers to the table above. Each criterion has at least one test or native case. The independent review of 6aa4b21 covers AC-001 to AC-031; it does not cover AC-032.

| Criteria | Simulated tests | Native |
|---|---|---|
| AC-001, AC-002 | test_spec_review: invalid reports, justified no-findings, two completions of one role | original incident and recovery |
| AC-003, AC-004, AC-014 | test_spec_review: attach after assessments, changed baseline, change during an assessor, earlier run | not run |
| AC-005, AC-006, AC-020 | test_spec_review: linked and resolved comparison, replaced report, records kept in draft | consensus comparison only |
| AC-007, AC-016, AC-017, AC-023 to AC-025 | test_delivery | successful confirmation only; no refused or flagged case |
| AC-008 | test_spec_review: unattached run | not run as a separate case |
| AC-009 | test_spec_review: old checkpoints in mediate and later | upgrade and reassess |
| AC-010 | not applicable | default and auto mode |
| AC-011 | test_delivery: launched role only; test_native_workflow: review, security, deviation | reviewer and security results in a feature run; no deviation |
| AC-012 | test_native_workflow: settings, rollback, drift, doctor | upgrade from 2.0.0 (doctor hook report added after that run) |
| AC-013 | test_prompt_warning | blank lines before the command |
| AC-015, AC-018, AC-019, AC-021, AC-028 | test_spec_review: change during review, later invalid report, duplicate events, protected findings, pending or undelivered security | not run |
| AC-029 | test_delivery: divergent, absent, truncated, extended and neutralized text on both handback paths; foreground stop result | successful confirmation; neutralization probes |
| AC-030 | test_spec_review: InvocationGateTest, reviewer and security | not run |
| AC-031 | test_spec_review: FindingIdentityTest | not run |
| AC-032 | test_spec_review: ParallelReviewTest | two reviewers in parallel, findings only; see "Version 2.0.1" |
| AC-022, AC-026 | test_state_concurrency, test_delivery: parallel roles and order of binding | two assessors in parallel |
| AC-027 | test_delivery: no run | background agent with no run state |

## Independent review and integration

| Fact | Record |
|---|---|
| Independent final review | GO for merge on 6aa4b21ff815a50ee6503beaf4072a47433806ee, reported by the maintainer on 2026-12-18. The report is not in this repository. |
| R4, R5, R6 | Resolved in that revision: AC-029, AC-030 and AC-031. |
| CI of 6aa4b21 | 5 of 5 jobs passed, run 50319713025. |
| Merge | PR #5, squash, 2026-12-18, 5e0d3e3f3e4969fe720572db8d8b9978e69ef0db. Same tree as 6aa4b21. |
| Workflow approval | None. No `/v2-approve` was given. |

## AC-032: parallel reviews

Before the fix, the 11 new tests of `ParallelReviewTest` gave 19 failures and 1 error. They showed that the delivery order decided the criterion result, a closure, the severity, the level, the late mark and the reference of a `pass`.

## Version 2.0.1

2026-12-18, Windows 11, Python 3.13, disposable projects, synthetic data. This work has no independent review.

### Suites

Code of 6a01312. The later commits change documentation only.

| Suite | Result |
|---|---|
| `tests/v2` | 450 run, OK, 8 skipped |
| `plugins/workflow/skills/api/tests` | 147 run, OK, 9 skipped |
| `tests/isolation` | 7 skipped: not run on this host |
| `scripts/legacy_guard.py check` | legacy surface matches the lock (39 files) |

### Packages, upgrade and rollback

Wheels of the tag `v2.0.0` and of 6a01312, installed in separate environments. Release source: a local mirror with a fixture-only tag `v2.0.1` on 6a01312. No tag was created in the repository.

| Case | Outcome |
|---|---|
| `ai-dev` 2.0.1 on a 2.0.0 project with an open run | `check` ok; `flow status` reads the run |
| Upgrade dry run, then upgrade | The dry run writes nothing. `check` ok, project hooks ok, user settings and user hook kept, run state unchanged, `flow reassess` works |
| Rollback | No file differs from the 2.0.0 project; `check` ok with both versions |
| Fresh installation of 2.0.1 | `check` and `doctor` ok |
| `ai-dev` 2.0.0 after rollback, run state written by 2.0.1 | Fails: `$: unexpected field`, hooks block, also after `/v2-stop abort`. A new run starts after `session.json` is moved aside. Documented in `cli/README.md` |
| `ai-dev` 2.0.0 `check` on the upgraded project | Reports ok: it does not warn that it is too old |
| Wheel | 18 modules equal to the commit, line endings aside (built from a CRLF export); version 2.0.1 |
| Release cache | 118 of 118 files equal to the commit, no extra file; a changed file is refused |

### Native run

Claude Code 2.1.352, `claude -p`, auto mode, installed candidate dc8c9e2, model Sonnet 5.5, session e5675dc8. A fixture instruction asked for two reviewers in one message.

`/v2-review main` completed. Both reviewer launches existed before a result was recorded, both reports were accepted, and two findings with the ID `F-1` and different rules stayed separate. The run has no specification, so no criterion result was combined natively.

