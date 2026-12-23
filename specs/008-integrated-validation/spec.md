# Harness Resilience, Measurement and Release Validation

Spec: 008-integrated-validation
Kind: full
Status: Draft

## Context

Native and simulator workflow contracts differ. Field reports include blocked handback and context restrictions. Capability and operational metrics must be measured without inferring success from unverified harness behavior.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C5. Source edges: 17, 18, 20; all edges regression. Evidence sources: S2, S12, S15–S17 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Prove integrated behavior, compatibility, safe failure and delivery readiness with deterministic and native evidence on supported environments.

## Scope

In: Native validation of the unexpanded `/v2-` command warning (issue 3, specification 001 REQ-009) in the VS Code extension text box, kept separate from `claude -p` evidence; harness capability detection, diagnostics, safe fallback; cross-platform upgrade/rollback and legacy compatibility; traceable measurements and integrated validation against exact candidate; release readiness report.

Out: Mandatory support claims for unverified harnesses; invented token numbers; raw private prompts; production data; merging, tagging, publishing or releasing without authorization.

## Scope paths

- core/scripts/**
- core/schemas/**
- core/policies/**
- core/workflows/**
- core/skills/**
- adapters/**
- cli/**
- tests/**
- docs/v2/**
- .github/workflows/**

## Requirements

- REQ-016 [MUST]: When required harness capabilities or report handback are unavailable, the system shall expose a safe diagnostic and retain mandatory gates without broad permission grants.
- REQ-017 [MUST]: When a consumer project upgrades or rolls back, the system shall preserve recoverable state, mandatory controls and compatible workflows or require safe explicit recovery.
- REQ-018 [MUST]: When workflow measurements are reported, the system shall derive counts and timings from actual recorded events and identify unavailable measurements without revealing private logs.

## Business rules

- Begin capability discovery and baseline measurements during D0; final release readiness follows all approved increments.
- Gate on the risks RR-004-1 to RR-004-5 of C1 (see the [initiative progress](../../docs/v2/workflow-lifecycle/README.md#residual-risks-of-c1-spec-004)): C5 decides each with evidence before release readiness. They cover the unsigned review ledger, the kind outside the baseline digest, the limit of what a review record proves, the headless evidence and the missing CI and process tests.
- Gate on the security risks RR-002-1 to RR-002-7 of C7 (see the [initiative progress](../../docs/v2/workflow-lifecycle/README.md#residual-risks-of-c7-spec-002)): C5 decides each with evidence before release readiness. They cover a coordinated rewrite of the owner record and approvals by a program of the user, the limits of credential protection, an adversarial test of the shell scan, takeover of an active run, real-harness runs in an interactive session and on other systems, and the CI and packaging checks.
- Carry forward the residual risks RR-009-1 to RR-009-6 of C6-A (see the [initiative progress](../../docs/v2/workflow-lifecycle/README.md)): a two-process test of the locks, a GitHub run of `v2-validation.yml` on the integration branch, native harness evidence for `/v2-approve exception`, and a wheel build of the candidate.
- Distinguish simulator/test fixtures from actual installed native harness evidence. Unsupported capabilities are explicit.
- Do not weaken the core guard to recover a blocked handback, invocation or local operation.
- Preserve compatible legacy surface, existing commands and approved project state; migrators fail safely when context is uncertain.
- Release readiness requires independent review of the exact candidate revision, reproducible tests, explicit limitations and upgrade/rollback evidence.
- Metrics count real events and unavailable values remain unavailable, not zero. No reduction target may weaken gate coverage.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-016 [MUST] (REQ-016)

Given blocked report handback, tool/hook mismatch, unsupported capability or role violation
When the workflow needs evidence
Then expose a safe diagnostic and preserve the gate; never grant broad permissions to recover
And the native check of the unexpanded command warning in the VS Code text box is recorded as passed, failed or not run, with the harness version; the warning implemented in 001 is not reimplemented

### AC-017 [MUST] (REQ-017)

Given old native state, installed v2 projects, reduced tasks and legacy commands
When migrating or rolling back
Then retain recoverable state, existing authority and compatibility; ambiguous runs require safe recovery, not auto-approval

### AC-018 [MUST] (REQ-018)

Given multiple review rounds
When metrics are produced
Then count actual recorded accepted/rejected events and human decisions without private logs or invented token consumption; mark unavailable measures unavailable

## Test efficiency and productivity refinement (proposed)

Include actual test-suite optimization in scope, not measurement alone. Profile the current suite (reported Windows baseline: 607 passing tests in 1,718 seconds; reproduce on a comparable revision/environment). Identify expensive and redundant integration setup; move isolated rule checks to unit tests where equivalent, reuse immutable fixtures/releases safely, and parallelize independent tests where isolation permits. Keep representative integration and native coverage and all mandatory gates. Establish a bounded improvement target after profiling, implement the highest-value changes, and compare before/after wall-clock timings under comparable conditions. Record coverage/contract equivalence, remaining bottlenecks and any limitations; do not claim a speedup without evidence. Start profiling before the final integrated validation where practical, without reopening completed epics.

Extend REQ-018/AC-018 to report available delivery lead time, review rounds, human interventions, test wall time and token consumption where actually available. Evaluate focused feedback during development and reuse of equivalent final CI evidence. Prefer simple changes with measurable benefit; no new telemetry infrastructure solely for these metrics. Triage carried residual risks once: resolve release blockers, document explicitly accepted risks, and defer optional improvements without automatic successor obligations.

## Dependencies

D0 discovery; final release requires C1–C4, C6, C7.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C07 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C09 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C10 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.
- PD-C13 — resolve the applicable decision in the [consolidated decision register](../../docs/v2/workflow-lifecycle/decisions.md) before approving this specification.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
