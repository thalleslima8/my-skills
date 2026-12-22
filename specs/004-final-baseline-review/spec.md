# Final Baseline Review Integrity

Spec: 004-final-baseline-review
Kind: full
Status: Draft

## Context

The v2.0.1 design binds assessment inputs at launch and before drafting but intentionally stops comparison after mediation (D-03/M-06). The final digest approved by the user may not match the reviewed candidate. Same-brief instruction exists but no common manifest digest is enforced.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C1. Source edges: 06, 07, 16. Evidence sources: S2–S4, S6, S8, S11 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Require independent specialist review of the exact candidate that the user approves, with a safe delta path that never relies on a judgement of the reviewer, and one brief for both specialists.

## Scope

In: A phase `spec-review` (an id distinct from the existing `review` phase of the delivery entries) in the `spec` entry after `draft`; a review ledger written only by the engine; a brief digest and a policy digest per run; the check of review evidence in `approve_spec` for the typed `/v2-approve` and for `advance`; the delta rule; reports of a foreign session or a previous owner; compatibility with approved specifications and with 2.0.1.

Out: The rules of a reduced specification and of a reduced direct task (`task` entry, basis `initial-request`); the definition of `specs.baseline_digest`; a retroactive re-gate of approved specifications; the C2 convergence budget; the C3 persistence model; a new command.

## Scope paths

- core/scripts/workflow.py
- core/scripts/specs.py
- core/scripts/review.py (new)
- core/schemas/review.json (new)
- core/workflows/entries.json
- core/skills/mediate-decisions/**
- tests/v2/test_spec_review.py
- tests/v2/test_final_review.py (new)
- docs/security.md
- docs/troubleshooting.md
- docs/v2/workflow-lifecycle/**
- CHANGELOG.md
- specs/004-final-baseline-review/evidence.md

`guard.py`, `runtime.py`, `delivery.py`, `approvals.py`, `flowpolicy.py`, `adapters/**` and `tests/native/**` are not in scope. `guard.py` stays unchanged because the check sits in `approve_spec`, which the typed path and `advance` both call. Generated provider files are not edited; if one changes, the plan regenerates it through the adapters and amends the scope. The plan shall justify each path and shall not broaden them.

## Requirements

- REQ-001 [MUST]: When a full specification is submitted for approval, the system shall refuse the approval, by the typed `/v2-approve`, by `approve_spec` called from any caller and by `advance`, unless the review ledger holds for the current baseline digest one record of the Analyst and one record of the Architect, each created by the engine from a distinct launched agent and each bound to the same brief digest and policy digest of the run.
- REQ-002 [MUST]: Where a delta review is requested, the system shall accept it only if the review ledger holds a full or delta record of the same specification for both roles at the named base digest, the engine computes the changed set and its closure from the two texts, and the report cites every identifier of the closure as covered. When any condition fails, the system shall require full review.
- REQ-003 [MUST]: When two independent assessments or reviews are compared or recorded, the system shall derive one brief digest for the run from the request digest, the rule paths with their content digests and the question list, and shall reject a report whose brief, baseline or policy digest differs from that of the run, while each role keeps its own report and neither role receives the other's report before its own is delivered.

## Business rules

- This specification supersedes D-03 only, and only for the final candidate of a full specification. M-06 (launch, delivery and gate input binding) stays. The `assess`, `mediate` and `draft` phases keep their meaning. The new `spec-review` phase follows `draft`. Every branch of the code that keys on the phase id `review` stays unchanged, and the plan shall prove it. Tests that assert that approval needs no review of the final digest are replaced in the same change by the negative tests of this specification, and the plan lists each replaced test.
- The candidate digest is `specs.baseline_digest`. It is not changed by this epic. Any edit inside a baseline section, including whitespace that the digest does not normalize away, changes it and invalidates the evidence. An edit outside the baseline (the `Status` line, the approval block) does not change it and needs no review. Evidence never expires by time.
- Review evidence is bound to the digest and the run. It is never bound to the owner session. After a `/v2-resume` takeover (spec 002) a report of a role that the previous owner launched is not recorded.
- The ledger is a separate file next to the approvals store. It holds digests, identifiers and the role, never report text. Each record carries an identifier that is the digest of the record. The ledger is written by the engine only, under the run lock and then the approvals lock. A change made outside the engine can be detected by the identifier. It is not prevented, the same as the other records of the approvals store.
- Delta rule, fixed and conservative. A delta review is allowed only when all of these hold: the base is a ledger record of a full or delta review of the same specification for both roles; the base and the target differ; the engine computes the changed set from the two texts, the reviewer does not declare it; every change is inside a requirement or an acceptance criterion, and the closure is the changed identifiers, the acceptance criteria that name a changed requirement, the requirement that a changed acceptance criterion names, and the identifiers of the other requirements that share its section; no MUST requirement is removed or weakened; the changed identifiers are at most half of all requirement and acceptance identifiers; and the base is itself a full review, or a delta that was fully covered. Any change of the context, objectives, scope, scope paths, business rules, constraints or dependencies, any added or removed identifier, an empty or unreadable closure, a missing base record, a base that was never approved or reviewed, and a base of another specification require full review. A protected finding of the base inside the closure stays blocking.
- A reduced specification and a reduced direct task keep their present approval rules. An approval with basis `initial-request` in the `task` entry is recorded as it is today, with no review record, and is never accepted as base evidence of a later delta. The `feature` and `spec` entries do not accept the basis `initial-request` as a replacement for review.
- Approved specifications and sessions that exist before this change keep working. Their approval is treated as having no recorded review. It is not re-gated and is not shown as reviewed. The first amendment of such a specification that changes the baseline digest needs a full review. A session in the `approval` phase that has no ledger record is told to run the `spec-review` phase; its earlier approvals stay valid. No migration runs by itself.
- Rollback. A ledger file and the new keys inside the free `inputs` and `comparison` objects of the checkpoint are ignored by 2.0.1, and the approval records keep their shape. A run that is in the `spec-review` phase is not compatible with 2.0.1: the previous version fails closed with an unknown phase. The documentation says so, and a test records the result. A rollback is supported for runs that are not in the `spec-review` phase.
- The brief digest is created once by the engine at the first launch of a specialist in the run and is fixed. A specialist never creates or changes it. A report recorded after a launch that has another brief digest is rejected with the name of the digest that differs. The policy digest is the digest of the applicable core policy files and skill files that the brief names, and the framework version.
- The ledger and the digests bind identifiers and digests. They do not claim to prove that a model reviewed well. They prove that two distinct launched agents delivered a report for the exact digest through the harness record, which is what the engine checks today for the assessments.

The initiative's approved invariants apply. This draft authorizes no implementation. The resolutions of PD-C02 and PD-C05 below become binding when the maintainer approves this exact digest. A later plan must not silently broaden approved scope.

## Resolutions of PD-C02 and PD-C05 (proposed by the Architect, binding at approval of this digest)

- PD-C02: D-03 is superseded for the final candidate of a full specification only. Reduced specifications and reduced direct tasks are unchanged. Specifications approved before this change are not re-gated and are not marked reviewed. The first amendment of one needs a full review. Runs in the `spec-review` phase are not compatible with 2.0.1.
- PD-C05: evidence is reused only through the delta rule above, with a closure that the engine computed. Any doubt means a full review. A removed or weakened MUST requirement is always a full review. Any change of the baseline digest invalidates the evidence, with no grace period.

## Acceptance

### AC-001 [MUST] (REQ-001)

Given a full specification and the review ledger
When approval is attempted
Then it is refused, with a reason that names the missing role or the digest, in each of these cases, by the typed `/v2-approve` with no active run, by `approve_spec` and by `advance`: the specification has no ledger record; only one role has a record; the baseline digest changed after the review (an edit inside a baseline section, including whitespace); the two records have different brief or policy digests; a record belongs to another specification or run; the record came from a report of a foreign session or of a previous owner after `/v2-resume`
And it is accepted when both records match the current digest, including after an edit of the `Status` line only, which does not change the digest
And a reduced specification and an `initial-request` approval in the `task` entry are accepted as before, and the test proves that the gate does not apply to them

### AC-002 [MUST] (REQ-002)

Given a delta review
When it is recorded
Then it is rejected, and full review is required, when the base record is missing for a role, the base was never approved or reviewed, the base belongs to another specification, the base equals the target, the report digest does not match, or the closure is not cited in full
And it is rejected when the change is outside a requirement or an acceptance criterion, adds or removes an identifier, removes or weakens a MUST requirement, changes more than half of the identifiers, or when the engine cannot compute the closure
And it is accepted only when every condition of the delta rule holds, and the ledger then holds one record for each role at the target digest

### AC-003 [MUST] (REQ-003)

Given two independent assessments or reviews of one run
When one is recorded or the two are compared
Then the run has one brief digest that the engine created at the first launch; a report with another brief, baseline or policy digest is rejected with the name of the digest that differs; a missing specialist report refuses the comparison; the comparison stores the brief digest; and neither specialist received the output of the other before its own report was delivered
And an amendment of an approved specification that changes the baseline digest needs a new review, and the old approval does not carry over
And a session of 2.0.1 in the `approval` phase with no ledger record loads in the new code, is told to run the `spec-review` phase, and keeps its approvals; a session in the `spec-review` phase fails closed in 2.0.1 and this is recorded

## Dependencies

D0; the identity contract and the owner file of C7 (spec 002, merged). The ledger record shape and the brief digest fields defined here are the contract that C2 (spec 006) and C3 (spec 005) consume. They change only by a versioned addendum.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication or release is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Mandatory native-harness evidence

Fixtures decide the rules. During the verification of C1, with a real Claude Code harness, in a disposable synthetic project, these runs are mandatory and are recorded in `specs/004-final-baseline-review/evidence.md`: NH-1 a real typed `/v2-approve` is refused without review and accepted after both roles reviewed; NH-2 the real Analyst and Architect launches have distinct agent identifiers and the same brief digest; NH-3 after a `/v2-resume` takeover the report of a role that the previous owner launched is not recorded. Simulated events alone do not close AC-001 and AC-003.

## Open questions

- None for approval. PD-C02 and PD-C05 are resolved above and become binding when the maintainer approves this digest. PD-C07 and PD-C08 are delegated to the Architect (see the [decision register](../../docs/v2/workflow-lifecycle/decisions.md) and decisions.md of this spec).
- Plan questions, not blockers: whether the gate keys on the specification kind or on the entry for a full specification in a `task` run, and how `advance` refuses the `initial-request` basis for a full specification; proof that `guard.py` allows the Analyst and Architect launches in `spec-review`, with `writes` set to `specs` in `entries.json`; a new run when a rule or skill file changes after the first launch, because the policy digest is fixed per run; a note that the brief carries the digests of the rule paths and not the candidate, which the baseline digest binds; the exact fields of the ledger record and of `review.json`; the section classification and the parsing of identifiers; the printed form of the review state in `ai-dev flow status`; the wording of the refusals; a two-process test of the ledger lock.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
