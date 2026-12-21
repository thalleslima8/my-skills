# Evidence

Status: Implemented, verified by native-contract tests. Independent review: pending (T-10). Baseline: master `f19b522`, core code identical to v2.0.1.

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

- `cd tests/v2 && python -m unittest test_exception_targets`: 30 tests, OK.
- `python -m unittest discover -s tests/v2` from the repository root: 485 tests, OK, 8 skipped (master baseline 455 and 8 skipped, plus the 30 new tests).
- `python scripts/legacy_guard.py check`: legacy surface matches the lock (41 files).

## Limitations

- The concurrency test widens the race with a slow read and uses threads of one process. It does not prove a lock between two operating system processes. That property comes from `locked` in `runtime.py`, which this change reuses.
- A `test-b` record made when a failure had no instance identifier is covered through the legacy path (a record without `targets`). A state file with a failure that lacks `instance` was not synthesized.
- The status text of a legacy record reports the effect that the present consumer rules give. It does not name a type.
