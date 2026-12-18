# Implementation handoff

Start with spec.md and evidence.md. Read AGENTS.md, specs/README.md and docs/v2/backlog.md. No implementation or release approval is recorded.

## Slices

1. **Delivery (F-04, REQ-005, REQ-008).** Permit `SubagentHandback` in `guard.pre_tool` only when the event has an agent type. Add a `PostToolUse` hook for that tool in `adapters/render.py` and `cli/ai_dev.py`. Mark the handback attempt by agent_id at PreToolUse, store the delivered report at PostToolUse, and consume it at SubagentStop. Do not let an empty stop event replace a delivered report. Cover upgrade and doctor.
2. **Report validity and inputs (F-01, F-03).** Add the assessment contract to the analyst and architect profiles. Store outcome, content digest, run and reviewed inputs. Report the reason of each rejected attempt in status.
3. **Comparison and recovery (F-02, REQ-007).** Add `specs/<id>/mediation.json`, recorded by `ai-dev flow compare <file>`: the two report digests and one row for each question, with result `consensus` or `resolved` and the decision. Add `ai-dev flow reassess` for a return from mediate to assess. Keep counters. Add both actions to the orchestrator allowlist only.
4. **Guidance (F-05).** Name `spec new` and `flow attach` in status, next and the assess entry text. Ask for the folder before the roles start.
5. **Pasted command warning (issue 3).** Add a `UserPromptSubmit` hook that only returns a hint. Keep it a separate commit.

## Tests

Write failing tests first. Extend the simulated hook tests with the handback event sequences. Run the suites on Windows and Linux.

| Dimension | Cases |
|---|---|
| Permission mode | default, auto |
| Handback | delivered, absent, empty, duplicate, invalid content, refused or unsuccessful call |
| Execution | foreground, background, two roles running at the same time |
| Role | analyst, architect, reviewer, security; architect deviation result |
| Workflow | spec, feature, task, bugfix, review, pr-feedback |
| Existing runs | 2.0.0 checkpoint in assess, mediate and review; upgraded project; counters and approvals kept |
| Security | handback refused for the orchestrator; other unknown tools still refused; bypass mode still refused; independent briefs enforced; no report, prompt or credential in diagnostics |

## Native validation with the framework installed

Required before acceptance. Simulated events and probe hooks do not replace it.

1. Install the candidate build in a disposable project with synthetic data.
2. Run `/v2-spec` in default and in auto mode, with foreground and background assessors.
3. Run a workflow that reaches review with reviewer, and with security selected, in both modes.
4. Upgrade a 2.0.0 project that holds an interrupted run and apply the documented recovery.
5. Record harness version, platform, mode, outcome and a sanitized evidence link for each case. State each case that was not run.

## Verify before coding slice 1

- Behaviour when handback is available and the subagent ends without a call. The stop event alone may look like default mode.
- Behaviour of a handback that auto mode flags or withholds, and the matching PostToolUse response.
- Foreground and background subagents, and the VS Code extension.

## Limits

If this defect prevents the framework from reviewing its own fix, report the blocker to the maintainer. A 2.0.0 run in auto mode is affected. Do not manufacture gate evidence.
