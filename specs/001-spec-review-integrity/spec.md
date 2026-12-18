# Reliable independent review in /v2-spec

Spec: 001-spec-review-integrity
Kind: full
Status: Draft

## Context

In 2.0.0 a specification run reached mediation without two usable reports. See [evidence](evidence.md) for the incident, source references and limits. This draft was authored outside a managed run. No review or approval is implied.

## Objectives

Require usable independent assessments and a traceable comparison before drafting. Support existing drafts without duplicate folders.

## Scope

In: F-01 to F-05, diagnostics, regression tests and documented recovery for interrupted specification runs.

Out: product changes, legacy plugin changes, automatic approvals, release publication and the separate [pasted command warning](https://github.com/thalleslima8/my-skills/issues/3).

## Scope paths

- specs/001-spec-review-integrity/**
- core/scripts/**
- core/skills/**
- core/workflows/**
- core/schemas/**
- adapters/**
- cli/**
- tests/v2/**
- tests/native/**

## Requirements

- REQ-001 [MUST]: When an assessor finishes, the system shall distinguish completion from receipt of a valid report.
- REQ-002 [MUST]: While either independent report is missing or invalid, the system shall block assess and identify the affected role and reason.
- REQ-003 [MUST]: When a draft is attached or its reviewed inputs change, the system shall exclude assessments and mediation records for other inputs.
- REQ-004 [MUST]: When mediation ends, the system shall require a comparison linked to both valid assessments, including explicit consensus or resolution of each conflict.
- REQ-005 [MUST]: If delivery fails, then the system shall report the failure without granting new general tool permissions or exposing private content.
- REQ-006 [MUST]: When no specification is attached, the system shall explain both creation and attachment of an existing draft.
- REQ-007 [MUST]: When an incomplete run resumes, the system shall prevent further advancement on missing evidence and provide a safe recovery instruction.

## Business rules

Count one independent result per required role (analyst and architect). Require identifiable reviewed inputs, role, run, phase and a substantive outcome. A justified no-findings outcome is valid. A completion event, placeholder or digest alone is insufficient. Keep the first briefs independent. Record comparison before drafting. A mediated edit must retain the link from reviewed inputs to the resulting decision. Preserve human approval of the final digest and existing round limits.

## Acceptance

- AC-001 [MUST] (REQ-001, REQ-002): Given a missing, blank, malformed or delivery-error report, when the role stops, then status names the missing evidence and next refuses without changing phase.
- AC-002 [MUST] (REQ-001, REQ-002): Given two completions of the same role, when next runs, then the other role remains required.
- AC-003 [MUST] (REQ-003): Given both roles finished before attachment, when an existing draft is attached, then neither completion counts and no duplicate folder appears.
- AC-004 [MUST] (REQ-003, REQ-004): Given a changed reviewed baseline or a result from another run, when next runs, then stale evidence cannot satisfy either gate.
- AC-005 [MUST] (REQ-004): Given two valid reports, when no comparison exists or a conflict remains unresolved, then mediation cannot advance.
- AC-006 [MUST] (REQ-004): Given a linked comparison recording consensus or resolved disagreements, when next runs, then drafting can begin without automatic approval.
- AC-007 [MUST] (REQ-005): Given a failed handback, when the hook processes the result, then diagnostics identify the failed stage without printing reports, prompts or credentials.
- AC-008 [MUST] (REQ-006): Given an unattached run, when status or next provides instructions, then both spec new and flow attach are discoverable.
- AC-009 [MUST] (REQ-007): Given a legacy checkpoint in mediate without valid reports, when resumed, then advancement is refused and recovery preserves the draft and existing limits.
- AC-010 [MUST] (REQ-001, REQ-005, REQ-007): Given a disposable native Claude Code project, when both specialists return independent reports, then the orchestrator receives both and the gates evaluate the same results.

## Dependencies

Claude Code adapter, SubagentStop, workflow state and CLI. See [plan](plan.md).

## Constraints

Preserve v1 compatibility, existing denial rules and independent review. Use synthetic fixtures. Do not modify live run state manually. Never commit transcripts or credentials.

## Open questions

- none

## Approval

Pending human review. Only the maintainer may invoke /v2-approve.
