# Evidence available before implementation

Baseline [my-skills v2.0.0](https://github.com/thalleslima8/my-skills/tree/00c294086c5c4eb9d7b27e21fcc6e68bb0620930). This record separates operator observations, engine reproduction and native probes.

## Evidence classes

| Class | What ran | What it shows | What it does not show |
|---|---|---|---|
| Simulated hooks | Real engine and guard; hook events written by the probe | Engine and guard decisions for a given event | That the harness sends those events |
| Native probe | Real Claude Code; probe hooks only, framework not installed | Which events and fields the harness sends | The behaviour of the installed framework |
| Native with framework | Not performed | | |

The T-03 and F-06 sections below use the same classes.

No result in this record is a validation of the installed framework.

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

## Future evidence

All AC-001 through AC-022 remain unverified against a fix. Record each case, revision, platform, harness version, permission mode, test type, expected and actual outcomes, and a sanitized evidence link. Separate simulated events, CI and real native results.
