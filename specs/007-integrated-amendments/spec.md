# Integrated Specification Amendments

Spec: 007-integrated-amendments
Kind: full
Status: Draft

## Context

A functional amendment during feature execution currently requires ending or aborting the run to start a separate specification run. Existing approval records do not provide an integrated safe replan/recovery transition.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C4. Source edges: 01, 02, 03, 05, 15, 16, 18. Evidence sources: S1, S3–S5, S8, S10 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Amend the governing specification without forfeiting parent execution continuity or silently authorizing changed behavior.

## Scope

In: Parent/child amendment lifecycle or equivalent approved single-runnable model; candidate review and authentic approval; impact/replan, recovery, abort/cancel and safe continuation in all feature phases.

Out: Multiple independent runnable workflows in the same protected context; implicit amendment approvals; automatic reconciliation of uncertain work; automatically merging or deploying.

## Scope paths

- core/scripts/workflow.py
- core/scripts/guard.py
- core/scripts/specs.py
- core/scripts/approvals.py
- core/scripts/runtime.py
- core/scripts/delivery.py
- core/scripts/engine.py
- core/schemas/**
- core/workflows/**
- core/skills/**
- adapters/**
- tests/v2/**
- tests/native/**
- docs/v2/**

## Requirements

- REQ-005 [MUST]: When an amendment begins during an active or suspended feature, the system shall retain the parent identity and checkpoint and permit only the authorized amendment context to execute.
- REQ-006 [MUST]: When an amended baseline receives authentic approval, the system shall reconcile affected artifacts and replan from the earliest safe stage before allowing parent advancement.
- REQ-007 [MUST]: When an amendment is rejected, cancelled or interrupted, the system shall recover the prior valid governing state or retain a safe blocker without discarding product work or history.
- REQ-023 [MUST]: When a human decision changes approved functional scope during execution, the system shall require amendment approval before affected product work proceeds.

## Business rules

- Maintain one runnable governed context for a protected resource set; a parent may be frozen while its amendment is active.
- Preserve approved baseline, checkpoint, source changes, counters and records; do not auto-commit, revert or stash.
- Authenticated approval of a new digest does not grant plan or evidence freshness.
- Reconcile changes and return to earliest safe phase before resuming; selective reuse requires proven impact closure.
- Rejection/cancellation restores valid prior governing state or remains safely blocked.
- In-flight human decisions that change approved functional scope require amendment rather than direct implementation.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-005 [MUST] (REQ-005)

Given an active or suspended feature
When a valid amendment starts
Then retain parent identity/checkpoint and permit only the amendment's allowed actions; deny a competing independent run

### AC-006 [MUST] (REQ-006)

Given B approved within an amendment
When the parent resumes
Then it cannot advance against plan/evidence for A; impact and replan must be recorded first

### AC-007 [MUST] (REQ-007)

Given an interrupted/rejected amendment
When recovering
Then restore valid A or remain blocked; no code, counters or approvals disappear

### AC-023 [MUST] (REQ-023)

Given a decision that changes approved functional scope
When received or delivered during execution
Then require the amendment lifecycle before impacted implementation proceeds; acceptance of the message alone never authorizes scope expansion

## Scope protection refinement (proposed)

Default to incremental delivery: new optional needs and improvements belong in the backlog for a later prioritized increment. An amendment is appropriate only for an indispensable change to the current delivery or an explicit maintainer decision to change scope. Extend AC-023 to verify that optional findings do not trigger amendments or invalidate unaffected work. Prefer the simplest safe amendment mechanism using C1–C3 contracts; do not add a second orchestration system.

## Dependencies

C1, C2, C3 identity and contracts; C7 context coordination.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C03 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C05 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C07 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C08 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
