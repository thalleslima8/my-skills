# Reliable role report delivery and independent review

Spec: 001-spec-review-integrity
Kind: full
Status: Draft

## Context

In 2.0.0 a specification run reached mediation without two usable reports. Investigation showed two causes. The engine does not check report content or review inputs (F-01 to F-03). On Claude Code, the guard refuses the `SubagentHandback` tool that delivers a subagent report in auto permission mode (F-04). When that delivery succeeds, `SubagentStop` carries no message, so the engine also loses review results in every workflow. See [evidence](evidence.md). This draft was authored outside a managed run. No review or approval is implied.

## Objectives

Deliver each role report to its caller and to the engine. Require usable independent assessments and a traceable comparison before drafting. Support existing drafts without duplicate folders.

## Scope

In: F-01 to F-05, report capture for all roles in all workflows, diagnostics, regression tests, documented recovery for interrupted runs, and the pasted command warning of [issue 3](https://github.com/thalleslima8/my-skills/issues/3) as a lower priority slice.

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

## Business rules

Count one independent result for each required role (analyst and architect).

A valid assessment has one fenced `json` block with an `assessment` object. `outcome` is `findings` with at least one non-blank item, or `no-findings` with a non-blank reason. Do not use length thresholds. A completion event, placeholder, delivery notice or digest alone is not a report.

Reviewed inputs are the run, the request, the specification ID and the baseline digest of the specification when the report arrives. Status and other lifecycle metadata are excluded. The inputs are compared when `next` leaves assess and when it leaves mediate. Later drafting does not invalidate accepted records.

The report source is the message of a successful handback call. Without a handback call, the source is the final message of the subagent. A handback call that did not succeed is a delivery failure, and the final message does not replace it.

The handback permission applies to subagents only. It permits no other tool.

An absent, empty or invalid report does not count. A repeated delivery from the same agent in the same phase keeps one result for the role: a later successful and valid delivery replaces it, and a failed, empty or invalid one does not erase it. Repeated stop events do not change the result. The same capture rules apply to foreground and background subagents.

Runs created by 2.0.0 stay readable. A record without validity and input data does not satisfy a new gate.

Keep the first briefs independent. Record the comparison before drafting. Preserve human approval of the final digest and the existing round limits. Recovery does not reset counters.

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
- AC-009 [MUST] (REQ-007): Given a legacy checkpoint in mediate without valid reports, when resumed, then advancement is refused and a documented recovery returns the run to assess and preserves the draft and counters.
- AC-010 [MUST] (REQ-001, REQ-008): Given a disposable native Claude Code project in default and in auto permission mode, when both specialists return independent reports, then the orchestrator receives both and the gates evaluate the same content.
- AC-011 [MUST] (REQ-008): Given an active run of any workflow, when a role subagent hands back a review, security or deviation result, then the engine records it, and the same call from the orchestrator is refused.
- AC-012 [MUST] (REQ-005, REQ-008): Given an initialized 2.0.0 project, when it is upgraded, then the new hook is installed, user settings are kept and doctor reports a missing hook.
- AC-013 [SHOULD] (REQ-009): Given typed, pasted, leading-blank-line, quoted and code block inputs, when submitted, then only unexpanded command attempts show the hint and workflow and approval state do not change.

## Dependencies

Claude Code adapter, `PreToolUse`, `PostToolUse`, `SubagentStop` and `UserPromptSubmit` hooks, workflow state and CLI. See [plan](plan.md).

## Constraints

Preserve v1 compatibility, existing denial rules and independent review. Use synthetic fixtures. Do not modify live run state manually. Never commit transcripts or credentials.

## Open questions

- none

## Approval

Pending human review. Only the maintainer may invoke /v2-approve.
