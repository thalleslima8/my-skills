# Final Baseline Review Integrity

Spec: 004-final-baseline-review
Kind: full
Status: Draft

## Context

The v2.0.1 design binds assessment inputs at launch and before drafting but intentionally stops comparison after mediation (D-03/M-06). The final digest approved by the user may not match the reviewed candidate. Same-brief instruction exists but no common manifest digest is enforced.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C1. Source edges: 06, 07, 16. Evidence sources: S2–S4, S6, S8, S11 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Require independent specialist review of the precise candidate submitted for human approval, with a safe delta path instead of avoidable full reassessment.

## Scope

In: Final-baseline review gate; typed full/delta review manifest and report identity; common briefing and independence; protected findings/regressions in impacted scope; direct approval negative path.

Out: Changing existing reduced-task approval rules without a decision; requiring full re-review for every unchanged artifact; implementing the C2 convergence budget or C3 persistence model here.

## Scope paths

- core/scripts/workflow.py
- core/scripts/specs.py
- core/scripts/guard.py
- core/scripts/delivery.py
- core/scripts/approvals.py
- core/scripts/runtime.py
- core/schemas/**
- core/workflows/**
- core/skills/**
- adapters/**
- tests/v2/**
- tests/native/**
- docs/v2/**

## Requirements

- REQ-001 [MUST]: When a new or amended specification is submitted for approval, the system shall require independent review evidence for its exact candidate digest and refuse stale review evidence through every approval path.
- REQ-002 [MUST]: When delta specification review is requested, the system shall validate the base, target, impacted scope and report identity and require full review if dependency coverage cannot be established.
- REQ-003 [MUST]: When independent specialist assessments are compared, the system shall require the same neutral briefing manifest, baseline and applicable policy context, while preserving independent reports.

## Business rules

- A report for baseline A shall not establish review of B; approval authority and review evidence are independent.
- Analyst and Architect evaluate a common immutable neutral input, retaining distinct role outputs and independent first assessment.
- Delta review names known base, target and impacted dependency closure; if impact cannot be proven, require full review.
- Existing historical approvals are not retroactively represented as exact-target reviewed. Compatibility treatment requires PD-C02.
- The prior D-03/M-06 contract is deliberately superseded only after approval, not silently treated as a test defect.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-001 [MUST] (REQ-001)

Given approved candidate evidence for A
When semantic content changes to B
Then neither the approval gate nor a direct typed approval path can establish a new reviewed specification without required current review evidence (preserve legitimate reduced-task rules separately)

### AC-002 [MUST] (REQ-002)

Given a delta review
When its base, target, impacted scope or report identity is missing/mismatched
Then reject it; when dependencies cannot be established, require full review

### AC-003 [MUST] (REQ-003)

Given independent assessments on different common briefing manifests or baseline digests
When comparison runs
Then reject; accepted independent reports and explicit comparison bind the same manifest

## Dependencies

D0; review manifest contract with C2/C3.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C02 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C05 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
