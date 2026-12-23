# Master specification — Workflow Lifecycle & Convergence

Status: Proposed / Draft. Not an executable feature specification. No implementation, merge or release authorization.
Source baseline: my-skills v2.0.1, e2f23a6de22dcd133db0ffe60458daa290b74951.
Candidate release: v2.1.0, pending PD-C09.

## Context and purpose

The 20 field observations expose gaps in review integrity, convergence, execution continuity, amendments, exception feedback, acceptance lifecycle and policy applicability. The current architecture and all approved mandatory controls remain in force until a specific change is approved. The goal is predictable, efficient workflow execution with sufficient, verifiable specifications and safe continuity, not perfection or unrestricted agent control.

## Delivery-oriented direction

Optimize the whole development loop for simplicity, speed and productivity, while preserving reliable delivery and existing mandatory protections. The approved specification is the delivery boundary, not a mandate to eliminate every conceivable gap. Deliver in spirals: complete a usable increment, learn from it, and prioritize optional improvements in later increments. The Orchestrator owns convergence and delivery decisions within delegated authority; specialists advise and verify independently. Prefer existing instructions and contracts over new runtime machinery; add deterministic enforcement only where an observable mandatory guarantee requires it. Measure actual delivery cost and improve the test feedback loop, not merely the number of controls.

## Initiative scope

In: the eight draft specifications for seven epics indexed in README.md, their shared contracts, compatibility, diagnostics, measurement and integrated validation. The referenced discovery assessment distinguishes confirmed source behavior from hypotheses.

Out: Babylog code or data; blanket permission grants; generalized parallel workflow scheduling; extra permanent roles; migration or version release without human authorization; adding new external paid services; replacing the existing development paradigm. The development protocol describes how to implement these fixes, not new runtime behavior.

## Shared invariant requirements

- MS-001 [MUST]: The framework shall maintain the existing eight roles, canonical core, generated adapters and mandatory security, review and approval controls except for explicit maintainer-approved contract changes.
- MS-002 [MUST]: When evidence or authorization is evaluated, the system shall bind it to verified identity, target, applicable baseline, context and policy; stale or unknown evidence shall not satisfy a gate.
- MS-003 [MUST]: When independent assessments are required, the system shall retain distinct reports and traceable comparison for the same candidate and common inputs.
- MS-004 [MUST]: When a workflow state or decision changes, the system shall preserve durable history, authority, affected dependencies and recoverable state with consistent atomic transitions.
- MS-005 [MUST]: When approval or exception is recorded, the system shall distinguish the authentic authorization and its scope from evidence of success; no exception shall manufacture positive evidence.
- MS-006 [MUST]: When a mandatory or protected obligation remains unresolved, the system shall maintain applicable blockers and provide precise, policy-compatible next actions.
- MS-007 [MUST]: When an operational request is independent of a governed workflow, the system shall permit authorized non-conflicting work without weakening protected workflow resources or managed execution authority.
- MS-008 [MUST]: When implementation or baseline changes affect prior artifacts, the system shall retain unaffected work and require reconciliation/revalidation of impacted or unknown provenance.
- MS-009 [MUST]: When a harness cannot provide a required guarantee, the system shall expose that limitation, use only safe supported fallback and fail closed for affected mandatory controls.
- MS-010 [MUST]: When consumers upgrade, roll back or resume a previous run, the system shall preserve compatible commands and recoverable history or require explicit safe recovery.
- MS-011 [MUST]: When a release candidate is evaluated, the project shall record exact revision, independent review, unit/integration/native evidence as applicable, limitations and migration/rollback evidence before authorization.
- MS-012 [MUST]: The framework shall preserve human authority over business scope, approved specification, permitted risk decisions, merge and release.

## Shared logical contracts (not implementation detail)

- Identity: run, trusted context/role, spec ID and governing baseline, product/artifact fingerprints, policy version.
- Evidence: target, base/target manifest, independent record, findings, provenance and dependency coverage; truth separate from disposition.
- Authority: actor, typed target, authorized transition, scope, reason, current validity and supersession.
- Lifecycle: one runnable governed context for each protected resource set; recoverable parent/successor lineage; safe checkpoints for amendment and decision handoff; independent operational requests remain subject to ordinary authority and shared-resource safety.
- Diagnostics: distinguish unsupported capabilities, missing evidence, conflict, prohibited authority, optional findings and valid next actions; do not report an unperformed action as successful.

### Minimum identity contract (shared by C7 and C3)

Status: proposed by the Architect under the delegation of PD-C07 and PD-C08 (2026-12-21); reversible; it changes no approved behavior. Source: `workflow.start` stores no owner today; `guard.pre_tool` applies to every session while the run is active; `delivery` already binds launches to the `session_id` of the harness event.

- Owner: an owner file next to the checkpoint records `owner = {session_id, bound_by, bound_at}` and an append-only `owners` history. The value comes only from the harness event of a typed `/v2-` command (`/v2-<workflow>` at start, `/v2-resume` at handoff or takeover). A prompt, a model statement or an environment variable never sets it.
- Context resolution of a tool event, in this order: `owner` when the event `session_id` equals the owner and the call is the main session or a launched role of the run (the launch ticket binds `agent_id`); `foreign` when the event has a `session_id` that differs from the owner; `unknown` when the `session_id` is missing, or the checkpoint has no owner (legacy run).
- Legacy and unknown: a checkpoint without `owner` keeps today's behavior for every session until a typed `/v2-resume` binds the owner. An `unknown` context never gets more authority than today.
- Handoff: ownership changes only by a typed `/v2-resume` in another session, on a suspended run or as a takeover of an active run. The previous owner is kept in `owners` and becomes `foreign`. A second run cannot start while one is active or suspended (unchanged).
- Additive data (amended by spec 002, DEC-002-06): owner and history live in a separate file; `session.json` does not change. Version 2.0.1 rejects unknown fields in `session.json` and does not read the new file, so a rollback restores the global guard, which is the stricter behavior. The earlier text that put `owner` and `owners` in `session.json` was incorrect.

Both epics use this contract and nothing else for identity. C3 adds lineage and decision records on top of it. C7 uses it for applicability.

These are observable data and behavior contracts. Physical storage, command syntax, schema evolution and implementation design require a plan and applicable decisions.

## Acceptance and traceability

- MA-001: Given a change to a mandatory control, When validation runs, Then an authorized decision and negative regression evidence exist and unauthorized operations remain denied. (MS-001, MS-006, MS-012; all epics.)
- MA-002: Given changed baselines, incomplete provenance or competing evidence, When approval/advancement occurs, Then stale or incomplete authority is rejected while verified unaffected work is preserved. (MS-002, MS-003, MS-008; C1, C3, C4, C6.)
- MA-003: Given interruption, conflicting operations, or pending human decisions, When recovery occurs, Then consistent state, authority, ownership and history survive and no false completion is recorded. (MS-004, MS-007, MS-009; C2, C3, C4, C7.)
- MA-004: Given missing criterion evidence and an authenticated exception, When the applicable gate evaluates, Then only an eligible authorized transition can proceed and evidence truth remains unchanged. (MS-005, MS-006, MS-012; C6.)
- MA-005: Given installed consumer projects and supported/unsupported harnesses, When upgrade, rollback and native validation run, Then mandatory protections, recoverability and truthfully reported capability limits are demonstrated. (MS-001, MS-009, MS-010; C5, C7.)
- MA-006: Given the exact integrated candidate revision, When release readiness is assessed, Then all approved epic requirements have traceable evidence and the maintainer separately decides whether merge/release is permitted. (MS-011, MS-012; C5.)

Epic-level criteria AC-001 to AC-044 implement this master scope; fulfillment requires actual evidence, not documents alone. See README.md for ownership. Resolve the consolidated decision register before approving affected specs; not all 13 decisions need to be answered before D0 or independent work.

## Approval boundary

This proposal is not approved. Human approval of this master document is a scope/contract decision and does not authorize implementation of every epic. Each epic needs its own exact reviewed specification approval, plan and implementation authorization where required. Do not alter existing approved product baseline files or override their authority until the maintainer explicitly approves a superseding contract.
