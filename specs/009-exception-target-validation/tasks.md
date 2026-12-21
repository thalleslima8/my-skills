# Tasks

Order follows dependencies. Each task names the criteria it covers. Status: `[ ]` open, `[x]` done with evidence in `evidence.md`.

- [x] T-01 Reproduction test of EDGE-19 that fails on 2.0.1 behavior (AC-025, AC-033).
- [x] T-02 `resolve_exception_target` and refusals before the record (AC-025).
- [x] T-03 Record `targets`, failure `instance`, consumer filters, legacy records (AC-026).
- [x] T-04 `approve_exception` under one lock, concurrent writers test (AC-025).
- [x] T-05 `status.exceptions` with per-type reasons (AC-025).
- [x] T-06 Criterion diagnostics in `next` and `status` (AC-033).
- [x] T-07 Deliberate update of `test_critical_finding_cannot_be_excepted`; add the TEST-B, triage and mixed-rule tests (AC-026).
- [x] T-08 Docs: `docs/troubleshooting.md`, `CHANGELOG.md`, `docs/v2` evidence.
- [x] T-09 Verification: targeted tests, then the full `tests/v2` suite and `legacy_guard check`.
- [x] T-10 Independent review of the exact final revision, one consolidated fix round, then draft PR.

Closed 2026-12-21. Implementation merged by PR #10 into `feature/workflow-lifecycle-convergence` as `a301d2d2e70dd88cf6593b08533bd2d01c4aa20c`. Evidence: `evidence.md`. Nothing is merged to `master`; no tag or release.
