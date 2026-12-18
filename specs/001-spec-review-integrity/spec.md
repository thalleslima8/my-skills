# Reliable role report delivery and independent review

Spec: 001-spec-review-integrity
Kind: full
Status: Draft

## Context

In 2.0.0 a specification run reached mediation without two usable reports. Investigation showed two causes. The engine does not check report content or review inputs (F-01 to F-03). On Claude Code, the guard refuses the `SubagentHandback` tool that delivers a subagent report in auto permission mode (F-04). When that delivery succeeds, `SubagentStop` carries no message, so the engine also loses review results in every workflow. Concurrent hook events can also lose records (F-06). See [evidence](evidence.md). This draft was authored outside a managed run. No review or approval is implied.

## Objectives

Deliver each role report to its caller and to the engine. Require usable independent assessments and a traceable comparison before drafting. Support existing drafts without duplicate folders.

## Scope

In: F-01 to F-06, report capture for all roles in all workflows, diagnostics, regression tests, documented recovery for interrupted runs, and the pasted command warning of [issue 3](https://github.com/thalleslima8/my-skills/issues/3) as a lower priority slice.

Out: product changes, legacy plugin changes, automatic approvals, release publication and execution of commands found in pasted text.

## Scope paths

- specs/001-spec-review-integrity/**
- core/scripts/**
- core/agents/**
- core/skills/**
- core/workflows/**
- core/schemas/**
- adapters/**
- cli/**
- tests/v2/**
- tests/native/**

## Requirements

- REQ-001 [MUST]: When an assessor finishes, the system shall distinguish completion from receipt of a valid report.
- REQ-002 [MUST]: While either independent report is missing or invalid, the system shall block assess and mediate and identify the affected role and reason.
- REQ-003 [MUST]: When a draft is attached or its reviewed inputs change before drafting, the system shall exclude assessments and mediation records for other inputs.
- REQ-004 [MUST]: When mediation ends, the system shall require a comparison linked to both valid assessments, including explicit consensus or resolution of each conflict.
- REQ-005 [MUST]: If report delivery fails, then the system shall report the failed stage without granting new general tool permissions or exposing private content.
- REQ-006 [MUST]: When no specification is attached, the system shall explain both creation and attachment of an existing draft.
- REQ-007 [MUST]: When an incomplete run resumes, the system shall prevent further advancement on missing evidence and provide a safe recovery instruction.
- REQ-008 [MUST]: When a role subagent delivers its report through the harness handback tool, the system shall permit that delivery and record the delivered report as the result of that role.
- REQ-009 [SHOULD]: When a submitted prompt contains a `/v2-` command that the harness did not expand, the system shall show a recovery hint and change no state.
- REQ-010 [MUST]: When hook events of one run arrive concurrently, the system shall keep every record or report the failure and block the gate that needs it.
- REQ-011 [MUST]: When a role delivers more than once, the system shall keep accepted evidence and protected findings unless a later accepted report changes them explicitly.

## Business rules

Count one independent result for each required role (analyst and architect). A role counts as run only when a delivery of an authorized invocation is accepted.

A valid assessment has one fenced `json` block with an `assessment` object. `outcome` is `findings` with at least one non-blank item, or `no-findings` with a non-blank reason. Do not use length thresholds. A completion event, placeholder, delivery notice or digest alone is not a report.

### Invocation correlation

1. When the guard permits a role launch, it opens a ticket: tool use ID, role, run, phase, session ID, prompt ID and reviewed inputs.
2. `SubagentStart` binds the agent ID to the oldest unbound ticket with the same role, session ID and prompt ID. This binding by order is provisional, because the event has no launch tool use ID.
3. The `PostToolUse` event of the launch tool is authoritative: it names the agent of the tool use ID. It confirms the binding or exchanges two bindings of the same role. An agent of another role or an agent that does not match confirms nothing. A background launch reports this at launch.
4. A launch of the same role in a later prompt supersedes the earlier tickets. Parallel launches in one prompt stay valid, and each of them stays relevant.
5. A record satisfies a gate only when its binding is confirmed and its delivery is confirmed. A provisional delivery never satisfies a gate.

Missing or different identifiers reject the delivery. The orchestrator, the brief and the report text are never a source of identity.

The handback is permitted only when the agent ID is bound to an open ticket, the agent type is the ticket role, the role takes part in the workflow, and the run, session and phase are those of the ticket. The permission applies to subagents only and permits no other tool.

### Reviewed inputs

Reviewed inputs are captured at launch: the run, the request, the specification ID, the baseline digest and, for a role that reviews product content, the content snapshot. Status and other lifecycle metadata are excluded. The same inputs are compared at delivery, when a gate reads the record and when `next` leaves assess or mediate. A report for other inputs is recorded as rejected and never counts for the current inputs. Its findings stay open. Drafting after mediation does not invalidate accepted records.

### Report source and delivery confirmation

| Permission mode | Report | Delivery confirmation |
|---|---|---|
| auto | The message of a successful handback call. The stop message is never accepted. | A harness-written confirmation for the same agent ID and handback call ID |
| default, acceptEdits, dontAsk, plan | The stop message, when the agent made no handback call. Otherwise the auto rule applies. | The confirmed binding. The result of a completed foreground launch must also carry the same text |
| any other | None | None |

A harness-written confirmation is one of:

- the result of a foreground launch with status `completed`, handback `send` and the same handback call ID;
- a delivery record in the main session transcript whose structured origin names a handback, the same agent ID and the same handback call ID.

A confirmation that carries a warning, a `flagged` mark or a `withheld` outcome rejects the report. Text in a prompt or in message content is never a confirmation. A missing or unreadable transcript confirms nothing.

The text that the confirmation carries (`handbackReport.text`, `handbackReportText` or the launch result content) must be the text that the gate evaluates. Absent or different text rejects the report. The only permitted difference is the neutralization that probes observed: a backslash that the harness inserts after `<` of a tag or in `Human:`. For the stop message, outer white space and the harness note block before the content are also ignored.

While a relevant invocation of a role whose result a gate reads is pending, the gate stays blocked. A later launch of the same role supersedes it only from a later prompt. `/v2-resume` gives a later prompt when a report cannot arrive.

For reviewer and security, a relevant invocation whose result did not count also blocks the review and delivery gates. A later accepted invocation that was launched after the rejection replaces it. An invocation that ran at the same time does not. A superseded invocation that delivers late adds its findings, and it approves and closes nothing.

### Repeated delivery and evidence integrity

A repeated event with the same tool use ID and content changes nothing. A later accepted report of the same role and phase replaces the earlier one. A failed, empty, invalid, stale or unauthorized delivery does not erase it. Each rejected attempt and each replacement stays in an auditable history with identifiers, digests and reason, without report text.

A comparison is valid only while both report digests that it names are the current accepted ones.

A finding is identified by its ID, rule and location. A row with a used ID and another rule or location is a different finding: it gets the ID with the role as suffix, and as a closure it changes nothing. This applies to every role, also to the role that raised the first finding.

Reviews are parallel when one is launched before the result of the other is recorded. A report replaces only the results recorded before its launch. Between parallel reports of one content, the worst criterion result stays (`fail`, then `missing` or a `pass` without reference, then `pass`), a finding that one of them reports open stays open, and its highest severity and level stay. The delivery order does not change the result. A review of corrected content starts from no criterion result. Every recorded result stays in the history.

A protected finding is open and is critical, MUST or raised by the security role. A later report that omits it, lowers its severity or level, or reuses its ID does not remove it. Only the role that the current rules authorize closes it, with an explicit status for that ID, rule and location in an accepted report for the current content. A user exception keeps its current rules.

### Other rules

`ai-dev flow reassess` returns a specification run of any phase to assess. It discards tickets, assessments and the comparison and keeps the draft, counters, approvals and history. A run past mediation without compared assessments cannot advance until it does this.

Runs created by 2.0.0 stay readable. A record without validity, binding and input data does not satisfy a new gate.

Keep the first briefs independent. Record the comparison before drafting. Preserve human approval of the final digest, existing approvals and the existing round limits. Recovery does not reset counters.

The pasted command warning ignores commands inside code blocks, quotations and ordinary sentences. It never starts, approves, stops or resumes a run and never logs prompt content.

## Acceptance

- AC-001 [MUST] (REQ-001, REQ-002): Given a missing, blank, malformed or delivery-error report, when the role stops, then status names the missing evidence and next refuses without changing phase.
- AC-002 [MUST] (REQ-001, REQ-002): Given two completions of the same role, when next runs, then the other role remains required.
- AC-003 [MUST] (REQ-003): Given both roles finished before attachment, when an existing draft is attached, then neither completion counts and no duplicate folder appears.
- AC-004 [MUST] (REQ-003, REQ-004): Given a changed reviewed baseline or a result from another run, when next runs, then stale evidence cannot satisfy either gate.
- AC-005 [MUST] (REQ-004): Given two valid reports, when no comparison exists or a conflict remains unresolved, then mediation cannot advance.
- AC-006 [MUST] (REQ-004): Given a linked comparison recording consensus or resolved disagreements, when next runs, then drafting can begin without automatic approval.
- AC-007 [MUST] (REQ-005): Given a handback that does not succeed, when the role stops, then diagnostics identify the failed stage without printing reports, prompts or credentials, and the report does not count.
- AC-008 [MUST] (REQ-006): Given an unattached run, when status or next provides instructions, then both spec new and flow attach are discoverable.
- AC-009 [MUST] (REQ-007): Given a legacy checkpoint in mediate, draft or approval without compared assessments, when resumed, then advancement is refused and a documented recovery returns the run to assess and preserves the draft and counters.
- AC-010 [MUST] (REQ-001, REQ-008): Given a disposable native Claude Code project in default and in auto permission mode, when both specialists return independent reports, then the orchestrator receives both and the gates evaluate the same content.
- AC-011 [MUST] (REQ-008): Given an active run of any workflow, when a role subagent hands back a review, security or deviation result, then the engine records it, and the same call from the orchestrator is refused.
- AC-012 [MUST] (REQ-005, REQ-008): Given an initialized 2.0.0 project, when it is upgraded, then the new hook is installed, user settings are kept and doctor reports a missing hook.
- AC-013 [SHOULD] (REQ-009): Given typed, pasted, leading-blank-line, quoted and code block inputs, when submitted, then only unexpanded command attempts show the hint and workflow and approval state do not change.
- AC-014 [MUST] (REQ-003): Given an assessor launched against baseline A, when the specification changes to baseline B while it runs, then its report is rejected for B and the role stays required.
- AC-015 [MUST] (REQ-003): Given a reviewer or security role launched on content A, when the content changes before delivery, then the report cannot satisfy the review gate and its findings stay open.
- AC-016 [MUST] (REQ-008): Given a handback from an unknown role, an unbound agent ID, another run or session, a superseded ticket or another phase, when it is called, then it is refused and nothing counts.
- AC-017 [MUST] (REQ-001, REQ-008): Given auto mode, when a subagent stops with text before the harness asks for the handback, then that text does not count and the later handback does.
- AC-018 [MUST] (REQ-011): Given an accepted report, when an empty, invalid or failed delivery follows, then the report stays and the history records the attempt.
- AC-019 [MUST] (REQ-011): Given duplicate hook events, when they are processed, then records, history and counters do not change.
- AC-020 [MUST] (REQ-004, REQ-011): Given a comparison, when an accepted report that it names is replaced, then the history records the replacement and the comparison no longer satisfies mediation.
- AC-021 [MUST] (REQ-011): Given an open critical, MUST or security finding, when a later report omits it, lowers it or reuses its ID, then the finding stays open at its level.
- AC-022 [MUST] (REQ-010): Given two roles that deliver at the same time, when both hooks write, then both records exist.
- AC-023 [MUST] (REQ-005, REQ-008): Given a successful handback without a confirmation, when a gate runs, then it stays blocked and names the pending delivery.
- AC-024 [MUST] (REQ-008): Given a background launch and a matching transcript delivery record, when a flow command runs, then the report counts.
- AC-025 [MUST] (REQ-005, REQ-008): Given a flagged, warned, withheld, mismatched or imitated confirmation, when a flow command runs, then the report does not count.
- AC-026 [MUST] (REQ-008, REQ-010): Given two different roles launched in parallel, when both deliver, then both count and neither launch is refused.
- AC-027 [MUST] (REQ-005): Given no active run, when agents are launched in the background or foreground, then the framework refuses nothing and records nothing.
- AC-028 [MUST] (REQ-002, REQ-011): Given a pending or undelivered reviewer or security invocation, when the review gate runs, then it stays blocked.
- AC-029 [MUST] (REQ-005, REQ-008): Given a confirmation whose delivered text is absent, truncated or different from the report, when a flow command runs, then the report does not count.
- AC-030 [MUST] (REQ-002, REQ-011): Given accepted reviewer or security evidence, when another relevant invocation of that role is pending or did not count, then the review and delivery gates stay blocked and the earlier evidence is kept.
- AC-031 [MUST] (REQ-011): Given a finding, when any role reports its ID with another rule or location, open or closed, then the first finding does not change.
- AC-032 [MUST] (REQ-011): Given parallel reviewer or security invocations on the same content, when they deliver in any order, then the recorded criterion results and findings are the same and the worst one stays; a later review of corrected content can resolve a failure.

## Dependencies

Claude Code adapter (including a transcript reader), `PreToolUse`, `PostToolUse`, `SubagentStart`, `SubagentStop` and `UserPromptSubmit` hooks, workflow state and CLI. See [plan](plan.md).

## Constraints

Preserve v1 compatibility, existing denial rules and independent review. Use synthetic fixtures. Do not modify live run state manually. Never commit transcripts or credentials.

## Open questions

- none

## Approval

Pending human review. Only the maintainer may invoke /v2-approve.

The independent technical review of the implementation and the merge authorization are recorded in [decisions](decisions.md). They are not a workflow approval of this specification.
