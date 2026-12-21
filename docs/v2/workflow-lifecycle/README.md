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
| C7 | Spec approved 2026-12-21 (digest `fb2230b42cae`). Implemented on `feature/c7-context-isolation`: 552 tests OK, 8 skipped; NH-1 to NH-5 with real sessions; one independent review and one fix round. Draft pull request to the integration branch. Not merged. | [evidence](../../../specs/002-workflow-context-isolation/evidence.md) |
| C6-B, C1, C3, C2, C4, C5 | Not started | — |

### Residual risks carried to integrated validation (C5, spec 008)

- RR-009-1: the cross-process property of the approvals lock and the run lock is not tested with two operating system processes. The tests use threads of one process.
- RR-009-2: no GitHub check ran for PR #10 (`v2-validation.yml` runs only for pull requests to `master` or `main`). It must run when the integration branch goes to `master`.
- RR-009-3: the evidence is native-contract and scripted, not harness evidence. No real Claude Code session exercised `/v2-approve exception`.
- RR-009-4: a rule with a character outside `A-Za-z0-9._-`, or over 64 characters, cannot be excepted by the command (accepted by the maintainer; no spec amendment).
- RR-009-5: wording and robustness items accepted without a round: `_blocked_gates` can name a gate that no exception unblocks; `_criterion_lines` raises a non-`Refused` error if the spec file is deleted while `spec_id` is set; a triage item without a rule prints `rule None`; one test computes its baseline in a fragile way.
- RR-009-6: `tests/packaging/smoke.py` ran against the installed package, not a wheel of this branch.

## Delivery order

D0 validates all field observations and confirms scope/contract decisions. C7 and the narrow C6-A correction are urgent; C7 must coordinate its run identity contracts with C3. C6-A is an independent corrective specification and must be approved separately; C6-B remains conditional on explicit policy decisions. C1, C3 and C2 follow shared-contract readiness; C4 depends on all three. C6-B follows acceptance policy and state contracts. C5 starts discovery and measurement at D0, and final integrated validation follows implementation of all approved increments.

Before implementation, obtain independent assessments of the exact target, resolve the relevant open questions, approve the specification, and authorize the plan/implementation as applicable. Plan and task placeholders are intentionally not completed in these drafts. No source changes or release are authorized.
