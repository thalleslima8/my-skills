# Consolidated maintainer decisions

Status: Entries are proposals unless an Approved record follows them. Approved: PD-C07, PD-C08 (delegated), PD-C09 (provisional), PD-C11, PD-C13. No decision is implied by branch creation. Resolve each in a single consolidated review where possible and record authority, rationale, affected specs and date. Decisions can be deferred if not a prerequisite.

- PD-C01: Approve one initiative with seven epics rather than one monolithic epic (C6 added for EDGE-19 and C7 for EDGE-20; prior identifiers retained).
- PD-C02: Approve replacement/addendum to D-03/M-06: final specification approval requires exact-target independent review; define treatment of previously approved baselines and reduced direct tasks.
- PD-C03: Choose amendment subworkflow vs successor-based model; recommended single logical run with child context and explicit successor adoption for terminal cases.
- PD-C04: Choose convergence budget and escalation authority; keep existing mediation budget; default proposed one planned delta validation + one extra correction/validation.
- PD-C05: Define full-review thresholds and evidence reuse proof; default conservative full review when uncertain.
- PD-C06: Approve decision responsibility and severity rules without weakening current MUST, critical or security protections.
- PD-C07: Decide versioned session/archive migration, retention, compatibility/rollback and privacy.
- PD-C08: Decide external command/interface shape after discovery; avoid a new command unless required.
- PD-C09: Confirm candidate v2.1.0 release line, branch strategy and rollout gates.
- PD-C10: Approve the in-flight decision coordination contract and safe-checkpoint semantics after reproducing EDGE-18; decide adapter capabilities and fallback, completion race handling and escalation for urgent decisions. Do not broaden SendMessage permissions without separate security review and explicit authorization.
- PD-C11: Approve target-aware exception registration/feedback as a defect correction, including preservation of existing exception consumers. Decide the typed interface and how existing ineffective approval records are surfaced without retroactively granting effect.
- PD-C12: Decide whether development closure with pending acceptance is supported; define closure vs draft PR vs merge/publication gates, eligible/non-waivable categories, authority, scope, expiry and carry-forward of obligations; default deny publication without applicable evidence. Approve the C6 design only after policy and enforcement validation.
- PD-C13: Approve trusted execution-context applicability instead of a project-wide policy switch; define ordinary/auxiliary context authority, shared-resource conflict rules, explicit context switches, local operation profiles, harness capability checks, and safe fallback. Preserve deny-by-default for managed execution and fail closed where isolation is not enforceable.

## Delivery-oriented refinements for maintainer review

- PD-C04: apply bounded convergence to specification, implementation and PR feedback; close on satisfied definition of done, escalate genuine blockers without automatic restart.
- PD-C06: Orchestrator arbitrates in-scope delivery decisions; human authority over scope, protected risk and approvals remains unchanged.
- PD-C03: prefer backlog and later increments over optional amendments.
- PD-C05: use targeted verification and equivalent evidence reuse within approved freshness rules; do not silently supersede the C1 approval.
- PD-C12: choose the simplest safe closure-only disposition, preserving evidence truth and publication gates.
- C5: require measurable test-suite optimization and operational productivity assessment, with target set after profiling.

These refinements are proposed planning changes, not exact-digest approvals or implementation authorization.

## Approved records

Authority: the maintainer, in the chat message of 2026-12-21 that accepted D0. The proposals above stay as written.

- PD-C11 — Approved, option A. Validate target type, existence, eligibility and context before an operational exception is recorded. Keep the MUST-finding, TEST-B and PR-feedback consumers. Refuse incompatible exceptions with a diagnosis. Keep older no-effect records as history without retroactive validity. No gate is relaxed and no exception for an acceptance criterion is introduced. Affects: spec 009.
- PD-C13 — Approved, option C. Apply workflow policy to the authenticated execution context, not to every session of the project. Keep ordinary harness permissions for authorized independent operations and protect shared resources. Missing trusted identity blocks only operations that may conflict or touch protected resources. No generic allowlist, bypass or hook removal. Affects: spec 002.
- PD-C09 — Approved provisionally. The target version stays v2.1.0. The CHANGELOG entries on master stay. Do not change versions, tags or releases; settle the release strategy near the end of the initiative. Note: master already carries 2.1.0 in `pyproject.toml` and `CHANGELOG.md`, unpublished.
- PD-C07, PD-C08 — Delegated to the Architect for reversible technical details of persistence, migration, interfaces and state representation inside approved contracts. Escalate any decision that affects security, compatibility, recoverability or human authority.
- C6-A closure (2026-12-21) — The maintainer authorized the merge of PR #10 into `feature/workflow-lifecycle-convergence` only. Merge commit `a301d2d2e70dd88cf6593b08533bd2d01c4aa20c`. No merge to `master`, tag or release; no temporary pull request to `master`. Residual risks RR-009-1 to RR-009-6 move to C5 (see the initiative README).
- PD-C04, PD-C06 (spec 006, 2026-12-23) — Approved by the maintainer in chat for the digest `4e18f419ba75`. D-1: the default of 2 correction rounds is a ceiling, not a quota. The run ends as soon as the applicable criteria are met, a second round needs real blocking findings, and an exhausted budget never restarts a run by itself. D-2: the human approval of the candidate does not close a protected finding, does not waive mandatory evidence and does not authorize a blocked transition. Approval, risk acceptance and delivery authorization stay distinct. These decisions bind when the digest is approved. Affects: spec 006.
- C3 closure (2026-12-23) — The maintainer merged PR #13 into `feature/workflow-lifecycle-convergence` only. Merge commit `c6816fa92a8472de2ca64f421f60e109a972ff01`. No merge to `master`, tag or release. The authentic approval record of the spec 005 digest was not located in this session. The approval, and so the binding of PD-C07 and PD-C10, is not verified, and none is deduced from the merge. The waivers of DEC-005-14 stand as recorded (RR-005-2). C5 classifies RR-005-1 to RR-005-4 as mandatory verification or residual risk under the acceptance policy. BL-005-1 to BL-005-9 are optional and are not reopened.
- C1 closure (2026-12-22) — The maintainer authorized the merge of PR #12 into `feature/workflow-lifecycle-convergence` only. Merge commit `65540af15e210801d86eefb877486caf356973ae`. No merge to `master`, tag or release. PD-C02 and PD-C05 were approved with the digest of spec 004. Potentially blocking security risks RR-004-1 to RR-004-5 are gates of C5. The non-blocking items BL-004-1 to BL-004-7 are not reopened.
- C7 closure (2026-12-21) — The maintainer authorized the merge of PR #11 into `feature/workflow-lifecycle-convergence` only. Merge commit `b3a6855f1e0b6084f1aae2537cf80a9d058d268d`. No merge to `master`, tag or release. Potentially blocking security risks RR-002-1 to RR-002-7 are gates of C5. New process rule: each epic has one independent review, one consolidated batch of corrections and one targeted final verification; non-blocking improvements go to `backlog.md`.
