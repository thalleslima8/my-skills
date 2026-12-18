# Implementation handoff

The slices below are implemented. Start with spec.md and evidence.md. Read AGENTS.md, specs/README.md and docs/v2/backlog.md. No specification approval or release approval is recorded.

## Slices

0. **Concurrent state (F-06, REQ-010).** Each hook update is a read, change and write under an operating system file lock with a bounded wait (D-13). A failed write leaves no record, so the gates stay blocked. This slice comes first because all later records depend on it.
1. **Correlation and delivery (F-04, REQ-005, REQ-008).** Open a ticket at the Agent `PreToolUse`, bind it by order at `SubagentStart`, settle it at the Agent `PostToolUse` (D-14). Authorize `SubagentHandback` in `guard.pre_tool` with the ticket. Store the delivered report at the handback `PostToolUse`. Apply the source table to `SubagentStop`. Install the new hooks in `adapters/render.py` and `cli/ai_dev.py`; cover upgrade and doctor.
2. **Validity, inputs and integrity (F-01, F-03, REQ-011).** Add the assessment contract to the analyst and architect profiles. Bind records to launch inputs, including the review content snapshot. Add rejection and replacement history. Protect open critical, MUST and security findings in `merge_review`, which today overwrites severity and level by ID.
3. **Comparison and recovery (F-02, REQ-007).** Add `specs/<id>/mediation.json`, recorded by `ai-dev flow compare <file>`: the two report digests and one row for each question, with result `consensus` or `resolved` and the decision. Add `ai-dev flow reassess` for a return from mediate to assess. It works in every phase of a specification run (D-17), clears tickets, assessments and comparison, and keeps history, counters and approvals. Add both actions to the orchestrator allowlist only.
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

The native results are in evidence.md. The following stay unverified:

- Flagged or withheld handback from the auto mode review. It is covered by simulated events only.
- The interface of the interactive CLI and of the VS Code extension.
- A native run on Linux. CI runs the simulated tests there.
- A native workflow other than spec and feature, and a native architect deviation result.

## Delivery confirmation (D-12, option D)

Foreground launches confirm through the launch result. Background launches confirm through the delivery record that the harness writes in the main transcript. Both carry the delivered text, which must be the evaluated text (D-20). The reader is part of the Claude Code adapter; the core receives neutral receipts. The transcript format is not a stable interface: if it changes, gates stay blocked. Option A stays the documented fallback for the maintainer and the framework never sets it.

## Limits

If this defect prevents the framework from reviewing its own fix, report the blocker to the maintainer. A 2.0.0 run in auto mode is affected. Do not manufacture gate evidence.
