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

- `cd tests/v2 && python -m unittest test_exception_targets`: 32 tests, OK.
- `python -m unittest discover -s tests/v2` from the repository root: 487 tests, OK, 8 skipped (master baseline 455 and 8 skipped, plus the 32 new tests).
- `python scripts/legacy_guard.py check`: legacy surface matches the lock (41 files).

## Review

An independent reviewer (fresh agent, neutral briefing, read-only) reviewed f084849. Result and the one fix round:

1. Medium, accepted as a documented limit. The approved spec refuses a malformed token first. A finding or comment whose rule has a space-free character outside `A-Za-z0-9._-` or is longer than 64 characters therefore cannot be excepted by the command, which was possible in 2.0.1. The fix keeps such rules out of the refusal listing and out of the suggested `/v2-approve exception` lines (test `test_a_rule_that_the_command_cannot_take_is_not_suggested`). The limit itself needs a decision of the user if it is to change: see the PR.
2. Low, fixed. `test_a_forged_record_cannot_release_a_critical_finding` also asserts that `delivery_evidence` returns no `must_exceptions` and no `approvals`.
3. Low, fixed or narrowed. Added a test for one record that covers two types and a content change for the legacy record. Criterion causes other than "other content" and "no current passing verify" (no bound review, no reference) are covered by code reading only, not by a test.
4. Low, fixed. The blocked gate in a refusal names the gates of the eligible types.

## Limitations

- The concurrency test widens the race with a slow read and uses threads of one process. It does not prove a lock between two operating system processes. That property comes from `locked` in `runtime.py`, which this change reuses.
- A `test-b` record made when a failure had no instance identifier is covered through the legacy path (a record without `targets`). A state file with a failure that lacks `instance` was not synthesized.
- The status text of a legacy record reports the effect that the present consumer rules give. It does not name a type.
