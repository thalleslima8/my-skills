# Review Convergence and Decision Governance

Spec: 006-review-convergence
Kind: full
Status: Draft

## Context

Three bounds exist today and are kept: `limits.mediation` (2), `limits.review_fix` (2) and `limits.ci_fix` (2), with `polish` (1). `_count` records a blocker at the limit, never resets a counter, and `.ai-dev/config.json` is a protected path that agents cannot write. These bounds do not cover the final-candidate loop of `/v2-spec`: the `spec-review` phase (spec 004) has no round counter, and the review gate is satisfied by a ledger record even when the report holds findings (BL-004-1, RR-004-3).

A specification review item is free text (`_filled`). The engine cannot tell a blocking item from an optional one, cannot keep a severity, and cannot stop a disputed or omitted item from disappearing. A product review already has the shape that is needed: `id`, `severity`, `level`, `rule`, `location`, `evidence`, `correction`, with `_protected` and "lowering refused" in `merge_review`. A decision is a `DA-###` line of `decisions.md`. `compare` overwrites the comparison of the run and keeps no history. The register of spec 005 holds human decisions only.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C2. Source edges: 08–14, 18. Evidence sources: S2, S6–S10 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). Edges 08, 10, 11 and 14 are partly reported by the field only. No independent runtime reproduction is claimed.

## Objectives

Close a specification, an implementation review and a pull-request feedback round in a bounded number of rounds, with findings that keep their severity, decisions that keep their history, and authority that follows policy. Add the least possible: reuse the existing counters, command, files and finding shape.

## Scope

In: the review loop of the `spec-review` phase (a round budget, structured findings, disposition and closure); one history of comparison rows with a reopening reason; an owner class and a human reference for each row; an evidence grade; verification of the same budget and disposition rules in implementation review and pull-request feedback by representative scenarios; the instructions of the Orchestrator and of the `mediate-decisions` skill.

Out: weakening a MUST, critical or security gate; forcing consensus; approving a specification; a new command, role, counter, schema file or permission; storing private reasoning or a transcript; the review ledger and the approval gate of spec 004; the sidecars and the human decision register of spec 005; amendments (C4); acceptance disposition (C6-B); test-suite optimization (C5). In the delivery path, the only pre-authorized change is the text of the blocker of `_count`, so that it lists the open blocking findings and the choices. Any other change there is allowed only if a scenario of AC-004 fails and the plan names it.

## Scope paths

- core/scripts/workflow.py
- core/workflows/entries.json
- core/skills/mediate-decisions/**
- core/agents/orchestrator.json
- tests/v2/test_review_convergence.py (new)
- tests/v2/test_spec_review.py
- docs/workflows.md
- docs/troubleshooting.md
- docs/v2/workflow-lifecycle/**
- CHANGELOG.md
- specs/006-review-convergence/evidence.md

`review.py`, `guard.py`, `delivery.py`, `approvals.py`, `continuity.py`, `decisions.py`, `core/schemas/**`, `core/policies/**` and `tests/native/**` are not in scope. `session.json` and the schemas do not change: the records sit in a free object of the checkpoint that the plan names. If no existing free object can hold them, the plan returns to this specification. Generated provider files are not edited; if the orchestrator instruction changes them, the plan regenerates them through the adapters and amends the scope. A plan that needs another path returns to this specification.

## Requirements

- REQ-004 [MUST]: When a review of a changed candidate would start after the correction budget of the run is used and a blocking finding is open, the system shall refuse it, keep every counter and name the open findings and the choices; when no blocking finding remains, the system shall require no further round. The same budget rule applies to implementation review and pull-request feedback through their existing counters.
- REQ-011 [MUST]: When a decision row of a comparison is challenged again, the system shall accept the new row only with a reopening reason of changed scope, new evidence or demonstrated contradiction, and shall keep the earlier row unchanged with its authority.
- REQ-012 [MUST]: When a finding of a specification review is recorded, the system shall take it from the accepted report of a launched specialist, keep its severity, level, grade, status and disposition reason, keep a protected finding open until the specialist that raised it closes it in a later report, and shall not let an omission, a classification, a `compare` file or `reassess` lower or close it.
- REQ-013 [MUST]: When a comparison row is recorded, the system shall derive its owner class from a closed list of row categories, shall refuse to record a row of a user category as consensus or resolved unless it names a human decision of the run register, and shall leave a reversible in-scope row with the delegated role.
- REQ-014 [MUST]: When a finding or a decision relies on a technical assertion, the system shall record an evidence grade, shall not record a hypothesis or a risk as an established fact, and shall record a material one with the disposition `spike` without a change of scope.

## Business rules

- Reuse first. No new command, counter, schema file or role. The budget of the correction rounds is `limits.review_fix`. Findings are taken by the engine from the accepted report of a specialist, as `_record` does for a product review. The Orchestrator adds only dispositions and rows, through the existing `ai-dev flow compare <file>` form extended to the `spec-review` phase. Findings, dispositions, rows and the digests already counted live in one free object of the checkpoint. `reassess` (which drops `assessments`, `comparison` and `tickets` today) is changed to carry that object across, and `compare` is changed to merge into it instead of overwriting it, and to run in the `spec-review` phase. `session.json` and the schemas do not change.
- Blocking. A finding is blocking exactly when it is protected: its severity is critical, its level is MUST, or the Security role raised it (`_protected`). A finding of severity high and level SHOULD is not blocking. It needs a disposition and a reason, and it stays visible. A contradiction, an untestable mandatory requirement and a demonstrated infeasibility are MUST findings.
- Round. The first review of a baseline digest is free. A review of a changed digest after a blocking finding is one correction round, counted once for the digest when its first launch starts, not for each launch of the parallel specialists. With `limits.review_fix` at 2, the first and the second changed-digest reviews run and the third is refused. The default gives one broad review, one consolidated correction with its targeted verification, and one extra correction with its verification, as the protocol proposes. A delta review of spec 004 is a review. `limits.mediation` and the `mediate` phase are unchanged. `reassess` does not reset a counter.
- Exhaustion. In the `spec-review` phase the launch is refused with the consolidated NO-GO and no blocker is saved, so the run stays usable. A human who raises `limits.review_fix` in the protected project configuration allows the next launch. In implementation review and pull-request feedback the existing blocker of `_count` stays, with the text of the consolidated NO-GO, and the human continues with a new run as today. The NO-GO lists each open blocking finding with its severity, evidence and owner, and the choices: a targeted correction, stop, or a scope split that only the human decides. The agent never restarts a round and no counter resets.
- Optional only. A finding that is not blocking needs no edit. The Orchestrator records it with the disposition `deferred` or `discarded` and a reason. The candidate digest stays frozen and the approval of spec 004 is not delayed. An edit after the freeze changes the digest and invalidates the evidence as before. A new finding with new evidence stays actionable.
- Finding. A report of the `spec-review` phase holds findings with the fields of a product review finding (`id`, `severity`, `level`, `rule`, `location`, `evidence`, `correction`) and a `grade`. A report with a free-text item does not count, and the refusal names the shape. The assessment of the `assess` phase keeps its free text. A finding with the same `id`, another rule or location is another finding. A finding carries over to a later digest by `id`, `rule` and `location`. When two reports disagree on severity or level, the higher one stays.
- Closure. Only the specialist that raised a protected finding closes it, in a later report of a launched agent. This is the rule of the raising role (analyst, architect or security). It differs from the product review rule, in which only the `reviewer` closes. The plan chooses a parameter of `merge_review` or a separate merge. The Orchestrator may give a finding that is not blocking the disposition `deferred`, `discarded` or `spike`. It cannot lower, close or drop a protected finding, and a `compare` file or a `reassess` cannot either.
- Open protected finding at approval. A typed `/v2-approve` of the human authorizes the candidate. It does not close the finding. The finding stays open, and `advance` still presents the approval line, which lists each open protected finding, as `status` does. No new approval field is written and the gate of spec 004 is unchanged (MS-012).
- Reopening. A new row that names an earlier row id carries `reopens`, a reason (`changed-scope`, `new-evidence` or `contradiction`) and one line of evidence. The earlier row stays unchanged. A row without a valid reason is refused with the missing part named.
- Owner. Each row names a category from a closed list: scope, business behavior, priority, risk acceptance, approval, exception, architecture, test strategy, implementation detail, editorial. The categories scope to exception belong to `user`. The others follow the matrix of section 9 of the discovery assessment. The engine derives the owner from the category. An agent cannot name another owner for a user category. A user row is never `consensus` or `resolved` by agreement. It needs a reference to a decision of the run register of spec 005 in the state bound, delivered, acknowledged or applied. A row of a specialist owner is `provisional` with the other view and how to revert.
- Grade. The grades are `reproduced`, `analysis`, `hypothesis`, `risk` and `recommendation`, one validated field. A hypothesis or a risk is never stated as reproduced. A technical result is material when it would change the scope, the risk or a requirement. A material one gets the disposition `spike` that names the check and adds no requirement. A `spike` does not close a protected finding. A critical or MUST finding with the grade `hypothesis` stays protected until verified.
- Delivery. Implementation review, CI and pull-request feedback already have `review_fix`, `ci_fix`, `polish`, `open_findings`, "lowering refused" and the triage kinds `change`, `reply-only` and `contradicts-standard`. A conflict of external feedback is two comments that ask for incompatible changes to one location. Verify with scenarios that the same rules hold; change code only for the blocker text or a scenario that fails.
- Compatibility. A comparison that exists before this change stays valid. A `spec-review` run is already not compatible with 2.0.1 (spec 004). The new object is ignored by 2.0.1. A rollback is supported for runs that are not in the `spec-review` phase.
- Limit. The record proves what was recorded and who owns it. It does not prove that a finding was correct or that a classification was wise.

The initiative's approved invariants apply. This draft authorizes no implementation. The resolutions of PD-C04 and PD-C06 below become binding when the maintainer approves this exact digest. A later plan must not silently broaden approved scope.

## Resolutions of PD-C04 and PD-C06 (proposed, binding at approval of this digest)

- PD-C04: the budget is the existing `limits.review_fix`, default 2, for correction rounds of a specification, of an implementation review and of pull-request feedback. The same counter serves each kind of run, because a run has one entry. The existing mediation limit stays. At exhaustion a consolidated NO-GO is given. Only the human continues, by raising the limit in the protected configuration (specification) or by a new run (delivery). No counter resets and no round restarts by itself.
- PD-C06: the Orchestrator arbitrates findings that are not protected, routes optional ones and settles reversible in-scope rows. It cannot lower, close or approve a protected finding, a scope or risk decision, a specification approval or an exception. A typed approval authorizes the candidate and leaves an open protected finding open and listed.

## Acceptance

### AC-004 [MUST] (REQ-004)

Given the correction budget is used and a blocking finding is open
When a review of a changed candidate is started, in a specification, in an implementation review and in pull-request feedback
Then it is refused with the consolidated NO-GO that lists each open blocking finding and the choices, every counter keeps its value, and `reassess` does not reset one
And with the limit at 2 the first and the second changed-digest reviews run and the third is refused, the three parallel launches of one digest count once, and a raised limit allows the next launch of a specification

Given only findings that are not blocking remain (including severity high with level SHOULD), and a conflict of external pull-request feedback
When another round is proposed
Then no round is required, each finding has a disposition and a reason, the candidate digest is unchanged, and the gates of spec 004 stay applicable

### AC-011 [MUST] (REQ-011)

Given an approved decision row
When a new row challenges it, with and without a valid reason
Then a row with no reason, or with a reason of another kind, is refused with the missing part named, and a valid row is recorded with `reopens`, while the earlier row stays unchanged with its authority

### AC-012 [MUST] (REQ-012)

Given two reports with opposite severities on one finding, a protected finding that a later report omits, a `compare` file that omits or lowers it, a `reassess`, a typed approval, and a classification of the Orchestrator
When the findings are recorded and compared
Then the higher severity stays, the protected finding stays open and listed in each case, only the specialist that raised it closes it, a typed approval does not close it, the approval line lists it while it is open, and a finding that is not blocking receives a disposition
And a report with a free-text item in `spec-review` does not count and names the shape

### AC-013 [MUST] (REQ-013)

Given a reversible technical row in scope, a row of scope, risk, approval or exception, and the same user row labeled with another owner by the Orchestrator
When the rows are recorded
Then the first is settled by its delegated owner with the other view and the way to revert, the second and the third are refused as `consensus` or `resolved` without a reference to a decision of the run register, the owner comes from the category, and agreement of two specialists does not satisfy it

### AC-014 [MUST] (REQ-014)

Given a finding that relies on an unverified technical assertion, with a material and a non-material case
When it is recorded
Then it carries a grade, a hypothesis or a risk is not stated as reproduced, the material case has the disposition `spike` with the named check and adds no requirement, and a critical hypothesis stays protected and open under a `spike`

## Mandatory native-harness evidence

Fixtures decide the rules. During the verification of C2, with a real Claude Code harness in a disposable synthetic project, these runs are mandatory and are recorded in `specs/006-review-convergence/evidence.md`: NH-1 a `/v2-spec` run whose `spec-review` reports a protected finding, a correction, a review that closes it, and a run that reaches the budget and blocks with the consolidated list; NH-2 a comparison with a reopened row and a `user` row that needs a register reference. Implementation review and pull-request feedback are verified by the scenarios of AC-004 with fixtures, as the code is unchanged unless a scenario fails.

## Dependencies

D0; C1 review ledger (spec 004, merged); C3 decision register (spec 005, merged). C4 and C6-B use the finding, disposition and owner records of this epic and shall not redefine them.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Preserve mandatory gates and authenticated approvals. Use synthetic fixtures and disposable environments. Do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- PD-C04 — maintainer decision D-1 of the consolidated batch (budget and continuation).
- PD-C06 — maintainer decision D-2 of the consolidated batch (an open protected finding at approval).
- Plan questions, not blockers: the form and the precondition of the `spec-review` extension of `compare`; the free object that holds the records; the counting point in `open_launch`; the printed form of findings in `status`; the wording of the refusals.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
