# Acceptance Disposition and Delivery Lifecycle

Spec: 003-acceptance-disposition
Kind: full
Status: Draft

## Context

The typed exception recorder accepts an arbitrary rule string with justification. The shared delivery gate separately requires passing evidence for a mandatory criterion, and native exception evidence selects eligible noncritical MUST findings. Source and existing test analysis confirm the mismatch; the Babylog incident is reported, not independently reproduced.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C6-B. Source edges: 19; related 03, 04, 09, 15, 18. Evidence sources: S13–S16 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Preserve evidence truth; distinguish implementation completion, acceptance, closure and delivery/publication readiness.

## Scope

In: Conditional, policy-governed typed acceptance disposition, closure and pending obligations; separate transition authority and release enforcement. Depends on separately approved C6-A.

Out: Blanket criterion waivers; treating a failure or missing evidence as pass; automatically accepting a reported preexisting defect; automatically creating or merging a PR with open mandatory obligations; out-of-scope Babylog changes.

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

- REQ-027 [MUST]: When criterion evidence is evaluated, the system shall distinguish current passing evidence from fail, missing, partial and blocked evidence and never use an exception as evidence of pass.
- REQ-028 [MUST]: When a preexisting or external blocker disposition is requested, the system shall require supporting impact, scope, dependency and ownership evidence before considering authority to proceed.
- REQ-029 [MUST]: Where explicit policy permits development-closure-only dispositions, the system shall allow only the authorized transition after all other applicable closure requirements pass and retain unresolved acceptance obligations.
- REQ-030 [MUST]: When an exception targets a critical, security or other non-waivable obligation protected by policy, the system shall reject the exception without weakening evidence or scope controls.
- REQ-031 [MUST]: When an exception target, semantic criterion, baseline, relevant context or policy changes, the system shall re-evaluate applicability and prevent stale authority from satisfying gates.
- REQ-032 [MUST]: When a run closes with authorized pending acceptance or a successor starts, the system shall persist and evaluate unresolved obligations without representing implementation completion as acceptance.
- REQ-034 [MUST]: When exception, closure, amendment, resume or publication-readiness transitions race, the system shall evaluate consistent authenticated context atomically and prevent closure-only authorization from granting publication.

## Business rules

- C6-A is eligible for separate implementation approval; C6-B remains disabled until PD-C12 is explicitly resolved.
- Exception receipt, target eligibility, operational effect, evidence and transition authorization are distinct.
- Resolve eligible targets in context; preserve valid noncritical MUST finding, TEST-B and PR-feedback authorization paths.
- Criteria retain observed pass/fail/missing, with reason and coverage where needed; partial/manual/external/preexisting classifications are not pass.
- A preexisting or external issue requires evidence, impact and ownership. Scope cannot widen silently.
- Critical/non-waivable controls remain protected. Default denies publication with missing mandatory evidence; closure-only dispositions do not grant publication.
- Publication enforcement is limited to verified integration points. Do not claim out-of-band manual merge/deploy is blocked without evidence.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-027 [MUST] (REQ-027)

Given a mandatory criterion with pass evidence and current references
When evaluated
Then satisfy its criterion gate

Given fail, missing, partial, awaiting manual validation, preexisting blocker or external blocker evidence
When the criterion is evaluated with or without a permitted disposition
Then retain its actual evidence status and reason without treating any exception as pass

### AC-028 [MUST] (REQ-028)

Given preexisting or external blocker evidence
When disposition is requested
Then require verified impact, ownership, dependency and scope classification; do not widen scope, override a known failure or assume a blocker is waivable

### AC-029 [MUST] (REQ-029)

Given a criterion explicitly eligible for a development-closure-only exception
When authenticated human approval is recorded
Then allow only the approved closure transition after other closure conditions pass; keep the criterion unresolved and delivery/publication blocked where required

### AC-030 [MUST] (REQ-030)

Given a protected criterion or unresolved critical/security/non-waivable obligation
When an exception is requested
Then deny it according to policy; no lowering, no false success and no implicit scope change

### AC-031 [MUST] (REQ-031)

Given a valid exception and a changed criterion meaning, baseline, relevant product context, policy or target
When a gate is evaluated
Then invalidate/revalidate applicability, retain prior approval history and block until obligations are resolved. Same-ID changes must not retain authority silently

### AC-032 [MUST] (REQ-032)

Given development closure with pending mandatory acceptance
When a successor run starts, state migrates, or publication readiness is checked
Then preserve unresolved obligations and apply the appropriate gate. Do not mark acceptance or spec Completed merely because implementation is complete

### AC-034 [MUST] (REQ-034)

Given concurrent approval, closure, amendment, resume or publication-readiness checks
When processed
Then use atomic consistent context, reject stale or conflicting authority and never grant publication because of a closure-only disposition; include external enforcement limits in the report

## Closure refinement (proposed)

Prefer the smallest safe closure mechanism using existing C2/C3 records and transitions. Distinguish optional backlog items, accepted residual risks and unresolved mandatory acceptance. Do not turn every deferred item into a successor obligation. A blocked delivery may be reported and execution stopped without false acceptance or automatic restart; any closure-only exception remains subject to PD-C12 and cannot authorize publication. Validate the distinction using AC-029 and AC-032; preserve protected gates.

## Dependencies

C6-A; approved C2/C3 contracts, coordinated with C4; PD-C12 explicit authorization.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C12 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
