# Exception Target Validation and Gate Diagnostics

Spec: 009-exception-target-validation
Kind: full
Status: Draft

## Context

The typed exception recorder accepts an arbitrary rule string with justification. The shared delivery gate separately requires passing evidence for a mandatory criterion, and native exception evidence selects eligible noncritical MUST findings. Source and existing test analysis confirm the mismatch; the Babylog incident is reported, not independently reproduced.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C6-A. Source edges: 19; related 03, 04, 09, 15, 18. Evidence sources: S13–S16 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Correct ineffective exception registration and feedback without changing any acceptance or publication gate.

## Scope

In: Typed target applicability, refusal before operational approval, valid existing consumers, criterion-only diagnostics, existing ineffective record visibility.

Out: C6-B closure and publication semantics, criterion exceptions, new acceptance states, blanket criterion waivers; treating a failure or missing evidence as pass; automatically accepting a reported preexisting defect; automatically creating or merging a PR with open mandatory obligations; out-of-scope Babylog changes.

## Scope paths

- core/scripts/guard.py
- core/scripts/workflow.py
- core/scripts/approvals.py
- core/scripts/runtime.py
- core/scripts/flowpolicy.py
- core/scripts/engine.py
- core/schemas/**
- core/policies/**
- core/workflows/**
- core/skills/**
- adapters/**
- tests/v2/**
- tests/native/**
- docs/v2/**

## Requirements

- REQ-025 [MUST]: When an exception command names a nonexistent, ambiguous, incompatible or prohibited target, the system shall refuse it before recording an operational approval and identify the applicable blocked gate.
- REQ-026 [MUST]: When an authentic exception for an eligible noncritical MUST rule, TEST-B authorization or PR-feedback rule is supplied, the system shall preserve its intended effect only for the authorized target and context.
- REQ-033 [MUST]: When a criterion-only blocker is reported, the system shall identify the evidence state and valid next actions without recommending inapplicable exception commands or guaranteed evidence-free reruns.

## Business rules

- Resolve target type, existence, eligibility and applicable gate before accepting operational approval; identify exactly which gate effect is granted.
- Preserve valid noncritical MUST finding, TEST-B and PR-feedback authorization paths and their scope.
- A criterion ID is not a finding or rule authorization. An invalid, prohibited or incompatible command must not create an operational approval, even if it may be recorded as a refused attempt.
- A prior ineffective record remains historical, never retroactively grants an effect. Report stale/no-effect applicability precisely.
- Mandatory criterion pass evidence remains required. Critical findings remain blocking; extend tests to assert both early refusal where applicable and the independent critical guard.
- User may investigate or add evidence; do not recommend a reviewer rerun without new evidence as a guaranteed fix.

## Acceptance

### AC-025 [MUST] (REQ-025)

Given a nonexistent, incompatible, ambiguous or prohibited exception target
When the user enters the approval command
Then reject it before recording an operational approval and explain why and what gate remains blocked

### AC-026 [MUST] (REQ-026)

Given an eligible noncritical MUST finding, TEST-B authorization or PR-feedback exception
When a valid authenticated approval is submitted
Then preserve the existing intended effect only in its applicable context; stale, wrong-target or mismatched receipts cannot substitute for it

### AC-033 [MUST] (REQ-033)

Given criterion-only blocking diagnostics
When status/next reports the failure
Then name the type, evidence state and allowed corrective action, and do not suggest a finding-only exception or rerun without new evidence as a guaranteed remedy

## Dependencies

D0 and PD-C11; independent of C6-B closure policy.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C11 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md). Confirm the typed interface and historical no-effect reporting.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
