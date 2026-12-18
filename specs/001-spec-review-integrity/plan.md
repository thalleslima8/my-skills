# Implementation handoff

Start with spec.md and evidence.md. Read AGENTS.md, specs/README.md and docs/v2/backlog.md. No implementation or release approval is recorded.

## Slices

0. **Concurrent state (F-06, REQ-010).** Make each hook update a locked read, change and write with a bounded wait and a stale lock rule. If the write still fails, record a failure that the gates see. This slice comes first because all later records depend on it.
1. **Correlation and delivery (F-04, REQ-005, REQ-008).** Open a ticket at the Agent `PreToolUse`, bind it at `SubagentStart`, confirm it at the Agent `PostToolUse`. Authorize `SubagentHandback` in `guard.pre_tool` with the ticket. Store the delivered report at the handback `PostToolUse`. Apply the source table to `SubagentStop`. Install the new hooks in `adapters/render.py` and `cli/ai_dev.py`; cover upgrade and doctor.
2. **Validity, inputs and integrity (F-01, F-03, REQ-011).** Add the assessment contract to the analyst and architect profiles. Bind records to launch inputs, including the review content snapshot. Add rejection and replacement history. Protect open critical, MUST and security findings in `merge_review`, which today overwrites severity and level by ID.
3. **Comparison and recovery (F-02, REQ-007).** Add `specs/<id>/mediation.json`, recorded by `ai-dev flow compare <file>`: the two report digests and one row for each question, with result `consensus` or `resolved` and the decision. Add `ai-dev flow reassess` for a return from mediate to assess. It clears tickets, assessments and comparison, and keeps history, counters and approvals. Add both actions to the orchestrator allowlist only.
4. **Guidance (F-05).** Name `spec new` and `flow attach` in status, next and the assess entry text. Ask for the folder before the roles start.
5. **Pasted command warning (issue 3).** Add a `UserPromptSubmit` hook that only returns a hint. Keep it a separate commit.

## Tests

Write failing tests first. Extend the simulated hook tests with the handback event sequences. Run the suites on Windows and Linux.

| Dimension | Cases |
|---|---|
| Permission mode | default, auto, acceptEdits, dontAsk, plan; an unknown mode fails closed |
| Handback | delivered, absent, stop before handback, empty, duplicate, invalid content, refused, unsuccessful, withheld, flagged |
| Correlation | unknown role, unbound agent, other run, other session, other phase, superseded ticket, second launch of one role, missing identifiers |
| Inputs | specification change during an assessor; content change during reviewer and security |
| Integrity | invalid after valid, replacement, comparison invalidation, omitted, lowered or reused protected finding |
| Concurrency | simultaneous records on Windows and Linux, stale lock |
| Execution | foreground, background, two roles running at the same time |
| Role | analyst, architect, reviewer, security; architect deviation result |
| Workflow | spec, feature, task, bugfix, review, pr-feedback |
| Existing runs | 2.0.0 checkpoint in assess, mediate and review; upgraded project; counters and approvals kept |
| Security | handback refused for the orchestrator; other unknown tools still refused; bypass mode still refused; independent briefs enforced; no report, prompt or credential in diagnostics |

## Native validation with the framework installed

Required before acceptance. Simulated events and probe hooks do not replace it.

1. Install the candidate build in a disposable project with synthetic data.
2. Run `/v2-spec` in default and in auto mode, with foreground and background assessors.
3. Run two assessors in the background and confirm that both records exist. Run a workflow that reaches review with reviewer, and with security selected, in both modes.
4. Upgrade a 2.0.0 project that holds an interrupted run and apply the documented recovery.
5. Record harness version, platform, mode, outcome and a sanitized evidence link for each case. State each case that was not run.

## Open verification

T-03 results are in evidence.md. The following stay unverified and are part of native validation:

- Flagged or withheld handback from the auto mode review, foreground and background.
- Interactive CLI and VS Code: the same event fields, foreground choice and prompt ID.
- The permission of a launch can be refused after the guard permits it. The ticket then stays unbound until a later prompt supersedes it.

## Residual risk and alternative (D-12, decide before slice 1)

In a background launch the harness gives no handback outcome after the report. A report that the auto mode review withholds after a successful call could be recorded although the caller did not receive it.

| Option | Effect | Cost |
|---|---|---|
| A. Require foreground launches | `init` and `upgrade` set `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` in project settings. A record needs a completed launch result; an asynchronous launch is rejected. | Disables background tasks of the project also outside runs. A new owned setting with upgrade and doctor checks. Verified only in `claude -p`. |
| B. Accept the risk | Both launch types count. | A withheld report can count in background launches. |

Proposed: A, because it keeps the fail closed rule of D-02. With A, the background cases of the test matrix expect rejection.

## Limits

If this defect prevents the framework from reviewing its own fix, report the blocker to the maintainer. A 2.0.0 run in auto mode is affected. Do not manufacture gate evidence.
