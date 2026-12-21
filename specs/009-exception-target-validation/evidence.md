# Evidence

Status: Implemented, verified by native-contract tests. Independent review of f084849: no blocking defect; one consolidated fix round applied (see Review). Baseline: master `f19b522`, core code identical to v2.0.1.

## Evidence class

All tests are native-contract evidence: hook events and the `ai-dev flow` CLI with scripted role results. No model ran and no real harness was driven. A simulation is not claimed as harness evidence. Babylog was not read or changed; every fixture is synthetic.

## Trace

| Edge | Requirement | AC | Task | Implementation | Evidence (`tests/v2/test_exception_targets.py` unless noted) |
|---|---|---|---|---|---|
| 19 | REQ-025 | AC-025 | T-01 | reproduction before the change (red on 2.0.1: both commands recorded) | `Edge19Reproduction` |
| 19 | REQ-025 | AC-025 | T-02 | `workflow.resolve_exception_target`, `RULE_TOKEN` | `Refusals` (malformed, nonexistent, prohibited, incompatible, no eligible rule, no state change, reason and run still required, rule shared with a criterion) |
| 19, 15 | REQ-026 | AC-026 | T-03 | `targets` in the record; `failure.instance`; filters in `delivery_evidence`, `classify`, `missing` (triage) | `Eligible` (each type, per-type context, legacy records, mixed critical rule, new failure instance) |
| 18 | REQ-025 | AC-025 | T-04 | `approve_exception` is a `@transaction` | `Concurrency.test_two_writers_do_not_lose_a_record` |
| 19 | REQ-025 | AC-025 | T-05 | `workflow.exception_rows`, `status.exceptions` | `Status`, `Eligible` (effect text by type) |
| 19, 09 | REQ-033 | AC-033 | T-06 | `_criterion_lines`, `_finding_lines` in the review branch of `missing` | `CriterionDiagnostics` |
| 19, 03, 04 | REQ-026 | AC-026 | T-07 | `test_critical_finding_cannot_be_excepted` (`test_native_workflow.py`) | see the deliberate change below; `NoRelaxedGate` |
| - | - | - | T-08 | `docs/troubleshooting.md`, `CHANGELOG.md` | diff |

## Deliberate change of an existing test

`test_critical_finding_cannot_be_excepted` first asserted that the command was accepted and that the gate still blocked. The approved contract (AC-026) refuses an exception for a critical-only rule at the command. The test now asserts the early refusal (`prohibited`) and keeps the assertion that `next` stays blocked with `flow fix review`. Classification by the test-failure triage rule: intentional rule change, backed by the approved spec digest `116b0ea2...` (DEC-009-06). No other existing test changed.

## No gate relaxation

`runtime.py`, `engine.py`, `flowpolicy.py`, schemas and policies are unchanged. `NoRelaxedGate` shows that a criterion failure still blocks with a record present, and that a forged record for a critical-only rule (made without the command) does not release the critical finding. A legacy record keeps its present effect and gains no wider one.

## Commands and results

- `cd tests/v2 && python -m unittest test_exception_targets`: 42 tests, OK.
- `python -m unittest discover -s tests/v2` from the repository root: 497 tests, OK, 8 skipped (master baseline 455 and 8 skipped, plus the 42 new tests).
- `python scripts/legacy_guard.py check`: legacy surface matches the lock (41 files).

## Review

An independent reviewer (fresh agent, neutral briefing, read-only) reviewed f084849. Result and the one fix round:

1. Medium, accepted as a documented limit. The approved spec refuses a malformed token first. A finding or comment whose rule has a space-free character outside `A-Za-z0-9._-` or is longer than 64 characters therefore cannot be excepted by the command, which was possible in 2.0.1. The fix keeps such rules out of the refusal listing and out of the suggested `/v2-approve exception` lines (test `test_a_rule_that_the_command_cannot_take_is_not_suggested`). The user decided to keep this validation as approved.
2. Low, fixed. `test_a_forged_record_cannot_release_a_critical_finding` also asserts that `delivery_evidence` returns no `must_exceptions` and no `approvals`.
3. Low, fixed. Added a test for one record that covers two types and a content change for the legacy record. The criterion causes `no bound review` and `no reference` got tests in the second round.
4. Low, fixed. The blocked gate in a refusal names the gates of the eligible types.

## Second round (user decisions of 2026-12-21)

The user kept the identifier validation as approved: no amendment of spec 009. One consolidated round:

1. Comment triage no longer prints an exception command for a rule that the command cannot take. It says so (test `test_a_comment_rule_that_the_command_cannot_take_is_not_suggested`).
2. A refusal names the gates that block the run now (classification, triage, delivery), from the run state. It no longer depends on which targets are eligible. Tests: `test_the_refusal_names_the_gate_that_blocks_not_the_gate_of_the_targets`, `..._names_every_blocked_gate`, `..._says_when_no_gate_waits_on_an_exception`, `test_the_triage_gate_is_named_for_a_comment_rule`.
3. `_store_approval` takes an approvals-file lock (`_approvals_locked`, a lock file next to the approvals, outside the project). `approve_spec` and `approve_exception` both write through it. Order: the run lock first when a caller holds it, then this lock; nothing is taken while it is held, so no cycle exists. Tests: `ConcurrentApprovals` (exception with spec approval, two spec approvals; a join timeout detects a deadlock). A mutation that removes the lock makes both fail.
4. New tests for the two criterion causes `no bound review` and `no reference`, and for a `TEST-B` record made during a legacy failure without an instance (stored context `None`, run-level matching, never bound later).

Checks run locally: `python -m unittest discover -s tests/v2` (497 OK, 8 skipped); `legacy_guard check`; `plugins/workflow/skills/api/tests` (147 OK, 9 skipped); `tests/isolation` (7 skipped: no container runtime); `tests/packaging/smoke.py` (passed, but it ran against the installed package, not a wheel of this branch). The GitHub workflow `v2-validation.yml` runs only for pull requests to `master` or `main`. PR #10 targets the integration branch, so no GitHub check runs for it. The same workflow runs when the integration branch goes to `master`.

## Delta review of the second round

A second independent read-only reviewer checked only the delta `f3a5ca2..46bff14`. No high or medium finding. It confirmed the lock order (run lock, then approvals lock; nothing taken while the approvals lock is held), reentrancy and file-descriptor safety, the lock file outside the project, and that removing the lock makes both `ConcurrentApprovals` tests fail. Gate code, schemas and policies are unchanged. Low findings, accepted without a new round:

- `_blocked_gates` can name a gate that no exception unblocks (for example a delivery gate with only a criterion open), and the text `none: no gate waits on an exception now` is exact only when no gate waits. Wording only.
- `_criterion_lines` raises a non-`Refused` error if the spec file is deleted while `spec_id` is set. `missing()` has the same pre-existing exposure.
- A triage item without a rule prints `rule None`. Cosmetic and pre-existing.
- `test_spec_approvals_do_not_drop_each_other` computes its baseline in a fragile way. It is correct today.

## Limitations

- The concurrency test widens the race with a slow read and uses threads of one process. It does not prove a lock between two operating system processes. That property comes from `locked` in `runtime.py`, which this change reuses.
- The status text of a legacy record reports the effect that the present consumer rules give. It does not name a type.
