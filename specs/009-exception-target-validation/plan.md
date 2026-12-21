# Plan

Status: Active. Approved spec digest `116b0ea242845ba666de97b3e542753a72b124c0e393976bd94a45da13bbdda8` (DEC-009-06). The Architect role decided the reversible details below. They stay inside the approved scope paths.

## Design

All code is in `core/scripts/workflow.py` and `core/scripts/guard.py`. No schema, policy, gate or `runtime.py` change.

1. `resolve_exception_target(root, state, rule)` in `workflow.py`. It applies the resolution order of the spec and returns the target types with a context for each type, or raises `Refused` with the reason, the blocked gate and the eligible rule IDs.
   - Token check: `^[A-Za-z0-9._-]{1,64}$`.
   - `must-finding`: an open review finding with level `must`, severity not `critical` and the same rule. Context: the content digest.
   - `test-b`: rule `TEST-B` and `failure.unclassified` true. Context: `failure.instance` or `None`.
   - `triage-must`: triage items of kind `contradicts-standard`, level `must` and the same rule. Context: their comment IDs.
   - No eligible type: an open critical finding with the rule is `prohibited`; a rule equal to an acceptance criterion ID of the run spec is `incompatible`; otherwise `nonexistent`. A run without a spec skips the criterion check.
2. `approve_exception` becomes a `@transaction`. It resolves the target, then stores the record with an added `targets` object: `{type: context}`. The existing keys do not change. A refusal raises before `_store_approval`, so nothing is written.
3. `_keep_verification` adds `failure.instance` (random 12 hex characters) to each new failure. `failure` is an open object in `session.json`.
4. Consumers filter on the record:
   - `delivery_evidence`: a record counts when it has no `targets` (legacy), or has `must-finding` in `targets` (content is already compared).
   - `classify`: a `TEST-B` record counts when it has no `targets`, or has `test-b` whose instance is `None` or equals `failure.instance`. The instance is read before `failure` is replaced.
   - `next_needs` (triage): a record covers a triage item with the same rule when it has no `targets`, or its `triage-must` comment IDs contain the item ID.
5. `status` gains `exceptions`: one row per approval of the active run with `rule`, `targets` (or `legacy, no target type`) and `effect` (`applies` or `no effect: <reason>`), using the reasons of the spec by type. Legacy rows report the effect that the present consumer rules give.
6. Criterion diagnostics: the review branch of `next_needs` stops the blanket exception and "launch the reviewer again" lines. A new helper lists each mandatory criterion that has no pass, with its state (`fail`, or `missing` with cause: no review, unbound review, review of other content, no current passing verify) and the evidence that is required. Findings get their own line. An exception is suggested only for an open noncritical MUST finding, and names its rule. A critical finding gets only the fix path.
7. The guard command text names the target types that the record covers.

## Test strategy

- New file `tests/v2/test_exception_targets.py`, built on `Project` from `test_native_workflow.py`. It is native-contract evidence (hook events and the CLI), not harness evidence.
- First test reproduces EDGE-19 before any production change: an exception for a criterion ID and for an unknown rule is recorded, and `next` stays blocked.
- Then: refusals (malformed, nonexistent, prohibited, incompatible), eligible acceptance for each type, collision of rules, per-type contexts, legacy records, status rows, criterion diagnostics, two concurrent writers, no gate relaxation.
- Deliberate change of an existing test: `test_critical_finding_cannot_be_excepted` now asserts the early refusal and keeps the independent delivery block. The reason: the approved contract (AC-026) refuses an exception for a critical-only rule at the command.
- Targeted runs during TDD. Full `tests/v2` suite at verification.

## Risks

- A legacy approval stays as it is. A test covers it.
- The lock covers the state file lock only; the approvals file is shared with `approve_spec`, which stays outside the scope. The new lock covers the exception path.
