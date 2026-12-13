# Delivery and decision protocol

Status: draft for maintainer acceptance. Do not start a new implementation cycle solely because this folder exists.

## Reconcile once

1. Compare the current implementation at 610fac2 and existing docs/v2 backlog E01–E18 against P-01–P-13 and AC-01–AC-12. Keep epic IDs, prior approvals and evidence; do not recreate the code or backlog from scratch.
2. Produce one traceability table: requirement/scenario, existing epic(s), relevant parity IDs, evidence, status (pass/fail/not run/blocked), concrete gap, next action. For each gap identify whether code, deterministic test, native validation or owner action is missing.
3. Identify genuine scope conflicts in one consolidated review. Propose a default and impact for each. Do not assume this draft waives any existing obligation. Once accepted, freeze the product baseline and use change control.
4. Finish deterministic gaps and operational launcher wiring; distribution and starter interface work may proceed independently. Perform native validation and final starter integration, then final acceptance. Existing review order can be adjusted for dependencies, not to remove acceptance criteria.

Known gaps at baseline (not an exhaustive audit): ten missing parity rows FLOW-07, DOD-06, DOD-07, REV-02, REV-08, REV-14, ROLE-01, ROLE-05, ROLE-15, USE-01; REV-20 polish bound; CI-02 and trusted CI result; start/CI wiring through operational ai-dev run; native isolation and workflow acceptance; real HTTPS distribution; final starter compatibility; DA-029 edit limit. Review R9 evidence and stale PR summary. Source: PR #1 report at 610fac2. Do not claim these are resolved.

## Authority

The implementer owns reversible technical choices within the approved baseline. Record rationale and test; proceed without requesting owner approval. Reviewer must cite requirement/acceptance ID, concrete failure, reproduction or evidence and severity for every blocker. Optional improvements go to future backlog. No new release gate from preference alone.

Escalate only material scope changes, reduced compatibility or security, irreversible operations, new external access/cost, protected legacy changes requiring approval, or final release/merge. Consolidate foreseeable decisions once; continue independent work. Never impersonate a human approval. A genuine new safety blocker may still stop affected work. Existing retry limits (DA-011) apply; no unbounded reviewer/implementer loop.

## Definition of done

All mandatory scenarios and parity dispositions have required evidence on final compatible revisions; no unresolved mandatory or critical findings; final independent review and CI pass; owner receives reproducible acceptance procedure and explicitly accepts. Release and merge remain separately authorized. At that point stop implementation and review. Record optional work separately; do not create new epics as a condition of completion.

## Proposed owner disposition queue

- Approve or amend this product baseline once (not an approval of code).
- DA-029: proposed safe bounded edit alternative in architecture.md; no acceptance of current limit implied.
- Real HTTPS test release source and any needed external permissions: use existing project infrastructure where authorized; do not publish a final release or incur new costs. If authorization is genuinely absent, report one precise blocker.
- Final native/manual acceptance and release/merge authorization remain separate end-of-project actions, not repeated implementation questions.
