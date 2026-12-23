# Workflow Lifecycle & Convergence — proposed development initiative

Status: Draft; documentation only. Candidate v2.1.0 subject to PD-C09.

- [Master specification](spec.md)
- [Discovery and evidence](discovery.md)
- [Consolidated decisions](decisions.md)
- [Development protocol](development-protocol.md)

## Epic specifications and traceability

The C identifiers are initiative-local epic labels, not replacements for E01–E18. C6 is split into two separately approvable specifications (eight native specs across seven epics). Each full spec follows the native v2 template; the approved v2 baseline and spec 001 remain unchanged.

| Epic | Spec | Source edges | Primary acceptance ownership | Dependencies |
|---|---|---|---|---|
| C7 | [002-workflow-context-isolation](../../../specs/002-workflow-context-isolation/spec.md) | 20; related 02, 03, 04, 17, 18 | AC-035, AC-036, AC-037, AC-038, AC-039, AC-040, AC-041, AC-042, AC-043, AC-044 | D0; C3 identity contract; C5 capability discovery |
| C6-A | [009-exception-target-validation](../../../specs/009-exception-target-validation/spec.md) | 19 | AC-025, AC-026, AC-033 | D0, PD-C11; independent of C6-B |
| C6-B | [003-acceptance-disposition](../../../specs/003-acceptance-disposition/spec.md) | 19; related 03, 04, 09, 15, 18 | AC-027, AC-028, AC-029, AC-030, AC-031, AC-032, AC-034 | C6-A, C2/C3 contracts, coordinated with C4; PD-C12 |
| C1 | [004-final-baseline-review](../../../specs/004-final-baseline-review/spec.md) | 06, 07, 16 | AC-001, AC-002, AC-003 | D0; review manifest contract with C2/C3 |
| C3 | [005-execution-continuity](../../../specs/005-execution-continuity/spec.md) | 03, 04, 05, 15, 18 | AC-008, AC-009, AC-010, AC-015, AC-019, AC-020, AC-021, AC-022, AC-024 | D0; C7 identity contract; C1/C2 shared record contracts |
| C2 | [006-review-convergence](../../../specs/006-review-convergence/spec.md) | 08–14, 18 | AC-004, AC-011, AC-012, AC-013, AC-014 | D0; C1 review manifest; coordinate C3 decision model |
| C4 | [007-integrated-amendments](../../../specs/007-integrated-amendments/spec.md) | 01, 02, 03, 05, 15, 16, 18 | AC-005, AC-006, AC-007, AC-023 | C1, C2, C3 identity and contracts; C7 context coordination |
| C5 | [008-integrated-validation](../../../specs/008-integrated-validation/spec.md) | 17, 18, 20; all edges regression | AC-016, AC-017, AC-018 | D0 discovery; final release requires C1–C4, C6, C7 |

All 44 original acceptance criteria appear exactly once as primary criteria and all 20 edges are referenced. Cross-epic dependencies do not duplicate ownership.

## Progress

| Epic | State | Record |
|---|---|---|
| D0 | Accepted 2026-12-21 | [decisions](decisions.md) |
| C6-A | Closed 2026-12-21. Merged by PR #10 into the integration branch as `a301d2d2e70dd88cf6593b08533bd2d01c4aa20c`. 497 tests OK, 8 skipped; two independent reviews. No merge to `master`. | [evidence](../../../specs/009-exception-target-validation/evidence.md) |
| C7 | Closed 2026-12-21. Spec 002 approved (framework baseline digest `8fcdfc0e5dd9`). Merged by PR #11 into the integration branch as `b3a6855f1e0b6084f1aae2537cf80a9d058d268d`. 552 tests OK, 8 skipped; NH-1 to NH-5 with real sessions; one independent review and one fix round. No merge to `master`. | [evidence](../../../specs/002-workflow-context-isolation/evidence.md) |
| C1 | Closed 2026-12-22. Spec 004 approved (baseline digest `92c89b9637aa`). Merged by PR #12 into the integration branch as `65540af15e210801d86eefb877486caf356973ae`. 579 tests OK, 8 skipped; NH-1 to NH-3 with real sessions; one independent review and one fix batch. No merge to `master`. | [evidence](../../../specs/004-final-baseline-review/evidence.md) |
| C3 | Closed 2026-12-23. Spec 005 baseline digest `0d6b00c916b7`; the authentic approval record was not located in this session, so the approval is not verified. Merged by PR #13 into the integration branch as `c6816fa92a8472de2ca64f421f60e109a972ff01`. 609 tests OK, 8 skipped; NH-2 to NH-4 with real sessions, NH-1 shown through NH-2; one independent review and one fix batch. Three parts of MUST criteria were waived (DEC-005-14). No merge to `master`. | [evidence](../../../specs/005-execution-continuity/evidence.md) |
| C2 | Specification ready for approval (spec 006, baseline digest `4e18f419ba75`): two independent assessments, one consolidated batch, one targeted verification and one extra correction with a final check (both APPROVE). D-1 and D-2 decided by the maintainer 2026-12-23; waits for the approval of the digest | [spec](../../../specs/006-review-convergence/spec.md) |
| C6-B, C4, C5 | Not started | — |

### Residual risks carried to integrated validation (C5, spec 008)

- RR-009-1: the cross-process property of the approvals lock and the run lock is not tested with two operating system processes. The tests use threads of one process.
- RR-009-2: no GitHub check ran for PR #10 (`v2-validation.yml` runs only for pull requests to `master` or `main`). It must run when the integration branch goes to `master`.
- RR-009-3: the evidence is native-contract and scripted, not harness evidence. No real Claude Code session exercised `/v2-approve exception`.
- RR-009-4: a rule with a character outside `A-Za-z0-9._-`, or over 64 characters, cannot be excepted by the command (accepted by the maintainer; no spec amendment).
- RR-009-5: wording and robustness items accepted without a round: `_blocked_gates` can name a gate that no exception unblocks; `_criterion_lines` raises a non-`Refused` error if the spec file is deleted while `spec_id` is set; a triage item without a rule prints `rule None`; one test computes its baseline in a fragile way.
- RR-009-6: `tests/packaging/smoke.py` ran against the installed package, not a wheel of this branch.

### Residual risks of C7 (spec 002)

Security risks that can block a release are gates of C5 (spec 008): C5 shall decide each one, with evidence, before release readiness. Risks that do not block go to the [initiative backlog](backlog.md).

Potentially blocking, carried to C5:

- RR-002-1: a program that runs as the user can rewrite the owner file, the fingerprint and the approvals store together, or delete the owner file. This is neither prevented nor detected. The last controls are the human approval of a digest and the delivery gates. C5 decides whether to protect the approvals store and the owner record with a means outside the reach of the user's programs, or to accept the risk with a stated reason.
- RR-002-2: credential protection works by file name and only for the read tools and recognized commands. A program of any context reads any file that the user can read. Program output (logs) can show a secret to the model. `local.settings.json` is not on the name list. C5 shall decide the name list and a statement of the limit for release.
- RR-002-3: the scan of a foreign shell line reads text. It finds nothing that a script, an alias or an installed program starts by itself. An unknown form of nesting can still hide `git`, `gh` or `ai-dev`. C5 shall run an adversarial test of the scanner with the supported shells.
- RR-002-4: the harness gives the same event for a typed command and for pasted text that is the first token of a prompt. Takeover of an active run needs only that event. C5 shall decide whether takeover of an active run needs a second confirmation.
- RR-002-5: the evidence of the real harness is headless, on Windows, with one harness version. C5 shall repeat NH-1 to NH-5 in an interactive session, on Linux and macOS, and on the supported harness versions.
- RR-002-6: the fix round of C7 had no second review, and concurrency is tested with threads of one process. The two-process takeover is not tested.
- RR-002-7: GitHub CI does not run for pull requests to the integration branch. `tests/packaging/smoke.py` did not run. Both must pass when the integration branch goes to `master`.

Not blocking: the session identifier is trusted as the harness gives it; the time between a hook decision and the execution is not closed; a suspended run has no hook restriction; `.git/config` and `.claude/settings.local.json` are outside the fingerprint. They are stated in `docs/security.md`.

### Residual risks of C1 (spec 004)

Potentially blocking, carried to C5 (spec 008):

- RR-004-1: the review ledger is not signed. A program that runs as the user can rewrite it (with a valid record id) together with the approvals store. This is detected only by the id of an altered record and is not prevented. C5 decides whether to protect the ledger and the approvals store outside the reach of the user's programs, or to accept the risk with a stated reason. It shares its answer with RR-002-1.
- RR-004-2: `Kind` is outside the baseline digest (BL-004-2). A reduced specification that has every full section can change to full with no new digest, and the review gate then reads the current kind. C5 shall decide whether the kind is stored in the approval record.
- RR-004-3: the ledger proves that two launched agents delivered a report for the digest. It does not prove the quality of the review. A review with findings still satisfies the gate (BL-004-1). C5 shall state this limit for release.
- RR-004-4: the native evidence is headless, on Windows, with one harness version, and the takeover run is one timing-dependent run. C5 repeats NH-1 to NH-3 together with the C7 runs (RR-002-5).
- RR-004-5: the ledger write is tested with threads only (BL-004-7); GitHub CI and `tests/packaging/smoke.py` did not run (as RR-002-7).

Non-blocking items are BL-004-1 to BL-004-7 in the [backlog](backlog.md).

### Residual risks of C3 (spec 005)

C5 (spec 008) classifies each item. A residual risk is not an implementation obligation by default.

Mandatory verification, carried to C5:

- RR-005-3: the native evidence is headless, on Windows, with one harness version. The NH-1 capability probe was shown only through the NH-2 runs. C5 repeats NH-1 to NH-4 together with the C7 and C1 runs (RR-002-5, RR-004-4).
- RR-005-4: concurrency is tested with threads only, and GitHub CI and `tests/packaging/smoke.py` did not run (as RR-002-7).

Residual risks subject to the acceptance policy: C5 implements the control or accepts the risk with a stated reason and the authority that the policy requires.

- RR-005-1: the sidecars (`baseline.json`, the archive, the decision register, the evidence ledger) are unsigned. A program that runs as the user can rewrite them. It shares its answer with RR-002-1 and RR-004-1.
- RR-005-2: three parts of MUST criteria were waived in the review of spec 005 (DEC-005-14): AC-021 (BL-005-6), AC-022 (BL-005-7) and the two-process and crash-injection test of AC-009 (BL-005-8).

Optional improvements: BL-005-1 to BL-005-9 in the [backlog](backlog.md). They are not reopened.

## Delivery-oriented roadmap refinement

Preserve integrated C6-A, C7, C1 and C3. Refine the remaining drafts before approval: C2 owns delivery convergence and Orchestrator arbitration; C4 protects scope and defaults to spiral delivery; C6-B simplifies closure and acceptance disposition; C5 owns actual test-suite optimization and integrated validation. Keep the existing epic structure and candidate v2.1.0. Prioritize simplicity, speed and productivity with mandatory protections intact. No new epic or major version is required. Profile test cost early, and distinguish release-blocking residual risks from optional backlog items.

## Delivery order

D0 validates all field observations and confirms scope/contract decisions. C7 and the narrow C6-A correction are urgent; C7 must coordinate its run identity contracts with C3. C6-A is an independent corrective specification and must be approved separately; C6-B remains conditional on explicit policy decisions. C1, C3 and C2 follow shared-contract readiness; C4 depends on all three. C6-B follows acceptance policy and state contracts. C5 starts discovery and measurement at D0, and final integrated validation follows implementation of all approved increments.

Before implementation, obtain independent assessments of the exact target, resolve the relevant open questions, approve the specification, and authorize the plan/implementation as applicable. Plan and task placeholders are intentionally not completed in these drafts. No source changes or release are authorized.
