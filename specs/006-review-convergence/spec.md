# Review Convergence and Decision Governance

Spec: 006-review-convergence
Kind: full
Status: Draft

## Context

The current mediation limit exists but does not bound all specification refinement. Finding shape and decision lifecycle do not encode all required governance. Several reported orchestrator behaviors require independent reproduction.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C2. Source edges: 08–14, 18. Evidence sources: S2, S6–S10 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Converge on a sufficiently correct verifiable specification, with bounded review, explicit protected blocking, stable decisions and delegated authority.

## Scope

In: Structured spec findings; severity and policy-level separation; explicit triage and closure; decision lifecycle and ownership; limited retries/escalation; hypothesis grades; urgency and impact policy for in-flight decisions.

Out: Weakening MUST/critical gates; forcing consensus; auto-approving specifications; granting new arbitrary tool permissions; storing private reasoning or unrestricted transcripts.

## Scope paths

- core/scripts/workflow.py
- core/scripts/specs.py
- core/scripts/runtime.py
- core/scripts/flowpolicy.py
- core/schemas/**
- core/policies/**
- core/agents/**
- core/workflows/**
- core/skills/**
- adapters/**
- tests/v2/**
- tests/native/**
- docs/v2/**

## Requirements

- REQ-004 [MUST]: When a proposed review round exceeds the approved budget or only optional findings remain, the system shall respectively block and escalate or close refinement without additional required edits.
- REQ-011 [MUST]: When an approved decision is challenged, the system shall require a concrete reopening justification and preserve the former authority and supersession history.
- REQ-012 [MUST]: When findings disagree or are omitted, the system shall preserve protected blocking status until authorized close and record severity, disposition and supporting evidence.
- REQ-013 [MUST]: When a decision is classified, the system shall assign it to the authorized role and require human approval for decisions reserved to the user by policy.
- REQ-014 [MUST]: When a technical assertion is unverified, the system shall record an evidence grade and route material hypotheses to verification without treating them as established facts or changing scope.

## Business rules

- Severity and normative requirement level are independent; retain existing protected finding semantics.
- An omitted or disputed protected finding shall not silently disappear.
- Decisions reopen only with concrete changed scope, new evidence or demonstrated contradiction/infeasibility; history is retained.
- The user owns business scope, risk acceptance, specification approval and permitted exceptions; specialists own reversible in-scope choices under policy.
- Keep observations optional unless substantiated as blocking. Route them to plan, implementation, tests or backlog without changing the frozen specification.
- Hypotheses, risks and confirmed observations are distinguishable. Material unverified technical claims can require a spike, not automatic scope expansion.
- Exhausted review budgets stop and escalate without weakening gates or resetting counters; exact numeric budget is a decision.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-004 [MUST] (REQ-004)

Given the approved review budget is exhausted and a blocking finding remains
When another round is proposed
Then block and escalate without bypassing applicable gates

Given only optional findings remain
When another review round is proposed
Then close refinement without required edits, preserving the optional findings and all applicable review gates

### AC-011 [MUST] (REQ-011)

Given an approved decision
When challenged again
Then require new evidence, changed scope or a demonstrated contradiction; keep prior decision and authorization

### AC-012 [MUST] (REQ-012)

Given opposite severity assessments on one finding
When mediated
Then maintain protected blocking conditions, record reason and route optional findings; omission does not close

### AC-013 [MUST] (REQ-013)

Given a reversible technical or editorial question within existing policy and scope
When classified
Then use delegated role authority; human scope/risk/approval remains mandatory

### AC-014 [MUST] (REQ-014)

Given an unverified technical hypothesis
When drafting
Then record its evidence grade and route a material spike; do not represent it as reproduced or silently widen scope

## Delivery convergence refinement (proposed)

Extend REQ-004 and AC-004 to implementation review and PR feedback, not only specification refinement. The Orchestrator shall classify findings against approved scope, evidence, regressions and material risk, arbitrate disagreements within delegated authority, and close the run when applicable delivery gates and definition of done are satisfied. Default to one broad review, one consolidated correction batch and targeted verification; an exhausted budget with genuine blockers yields a consolidated NO-GO and bounded human decision, not automatic restart. New material evidence remains actionable. Optional findings are deferred or discarded, not mandatory edits. Extend REQ-013/AC-013 to reversible delivery decisions and REQ-014/AC-014 to hypotheses raised during implementation. Verify these behaviors with representative scenarios, including conflicting external PR feedback, optional-only findings and a genuine blocker. Prefer existing agent instructions and workflow limits; justify any new deterministic mechanism. Use risk-proportionate review and test depth without bypassing mandatory gates.

## Dependencies

D0; C1 review manifest; coordinate C3 decision model.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C04 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C06 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C10 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
