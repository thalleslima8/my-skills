# Execution Continuity and Evidence Provenance

Spec: 005-execution-continuity
Kind: full
Status: Draft

## Context

A single mutable checkpoint can be replaced when terminal; feature resumption checks Git history but has no explicit pinned governing digest. Restarting changes the diff comparison basis. The reported asynchronous decision delivery issue needs reproduction.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C3. Source edges: 03, 04, 05, 15, 18. Evidence sources: S1, S3–S5, S10 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Preserve run identity, prior work, decisions and trustworthy evidence across suspension, restart, drift and asynchronous human decisions.

## Scope

In: Pinned baseline; durable lineage and archive; artifact fingerprints and evidence dependency invalidation; explicit adoption of prior work; durable human decision receipt, delivery, acknowledgement and application; task completion safety.

Out: Amendment transitions owned by C4; severity and authority policy owned by C2; general multi-run scheduling; broad direct messaging permission; automatically deleting, committing or stashing prior work.

## Scope paths

- core/scripts/workflow.py
- core/scripts/runtime.py
- core/scripts/specs.py
- core/scripts/guard.py
- core/scripts/delivery.py
- core/scripts/flowpolicy.py
- core/scripts/engine.py
- core/schemas/**
- core/workflows/**
- core/skills/**
- adapters/**
- cli/**
- tests/v2/**
- tests/native/**
- docs/v2/**

## Requirements

- REQ-008 [MUST]: When a governed operation or resume encounters baseline drift, the system shall block affected progress until authorized reconciliation, even if the changed specification has separately been approved.
- REQ-009 [MUST]: When a run becomes terminal or superseded, the system shall preserve recoverable checkpoint history and lineage exactly once before creating a successor.
- REQ-010 [MUST]: When prior work is considered for adoption, the system shall classify committed, uncommitted, impacted, reusable, pending and unrelated work without silently promoting evidence or altering files.
- REQ-015 [MUST]: When a criterion or dependency changes, the system shall invalidate affected evidence and reuse unaffected evidence only when provenance and dependency closure are verified.
- REQ-019 [MUST]: When an authentic human answer arrives during specialist execution, the system shall persist it exactly once with governing context, authority and separate receipt, delivery, acknowledgement, application and supersession state.
- REQ-020 [MUST]: When a task with an applicable pending mandatory decision is submitted for completion, the system shall prevent final completion until authorized disposition and affected evidence reconciliation.
- REQ-021 [MUST]: When an urgent decision withdraws authority for affected work, the system shall prevent unsafe continuation or acceptance at the next enforceable boundary and report unsupported interruption.
- REQ-022 [MUST]: When a decision is safe to defer, the system shall deliver the current relevant decision at an authorized checkpoint where supported or use safe sequential fallback.
- REQ-024 [MUST]: When duplicate, stale, superseded, misrouted or undeliverable decision events arrive, the system shall preserve history and prevent invalid application or false acknowledgement.

## Business rules

- Run identity and ownership follow the [minimum identity contract](../../docs/v2/workflow-lifecycle/spec.md) shared with C7. Lineage, archive and decision records extend it and do not redefine it.
- Run, baseline, product artifacts and evidence are related but have different identities.
- A changed criterion's meaning invalidates dependent evidence even if its ID is unchanged. Unknown provenance stays unknown.
- Preserve prior committed, uncommitted and unrelated work; no implicit adoption, deletion or evidence promotion.
- Human receipt, applicability, delivery, acknowledgement and application are separate. Record exact authorized target/context and supersession.
- An urgent mandatory decision must stop unsafe affected work at an enforceable boundary; unsupported interruption means fail closed or safe sequential recovery.
- No unnecessary polling or unrestricted SendMessage grant. Safe follow-up invocation remains supported when necessary.
- State transitions and completion checks are atomic and idempotent; after-closure decisions require explicit reconciliation or reopening.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-008 [MUST] (REQ-008)

Given an externally changed specification (even independently reapproved)
When a feature phase advances or mutating operation begins
Then detect drift and require reconciliation

### AC-009 [MUST] (REQ-009)

Given terminal/superseded executions and concurrent/interrupted archive writes
When a new execution starts
Then preserve predecessor and checkpoint lineage exactly once, or refuse safely

### AC-010 [MUST] (REQ-010)

Given prior committed and uncommitted work with mixed scope
When adopting/resuming
Then identify reusable, impacted, pending and unrelated work; no evidence is implicitly promoted or code removed

### AC-015 [MUST] (REQ-015)

Given unchanged criterion ID but changed meaning/coverage
When carrying evidence forward
Then mark dependent evidence stale; unaffected evidence is reused only with proven dependency closure

### AC-019 [MUST] (REQ-019)

Given a human answer while a specialist is executing
When received
Then persist it exactly once with authority, question, governing baseline and impact/disposition; distinguish received, pending, delivered, acknowledged, applied and superseded states

### AC-020 [MUST] (REQ-020)

Given a mandatory applicable pending decision
When a task handback or completion gate runs
Then prevent final completion until authorized resolution and evidence reconciliation; test delivery/closure races and decisions arriving after closure

### AC-021 [MUST] (REQ-021)

Given a decision requiring immediate intervention
When supported
Then interrupt or freeze affected writes at an enforceable boundary; when unsupported, block unsafe continuation/acceptance and expose the limitation. No simultaneous writers or silently accepted unauthorized work

### AC-022 [MUST] (REQ-022)

Given a decision safe to defer or irrelevant to current work
When a supported safe checkpoint is reached
Then deliver only the relevant current decision and acknowledge it without an unnecessary agent restart where supported; otherwise use a documented sequential fallback

### AC-024 [MUST] (REQ-024)

Given duplicate, stale, superseded, misrouted or undeliverable decision events
When processing
Then retain audit history, reject invalid application, preserve permission policy and recover safely on resume without inventing delivery success

## Dependencies

D0; C7 identity contract; C1/C2 shared record contracts.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C07 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C10 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
