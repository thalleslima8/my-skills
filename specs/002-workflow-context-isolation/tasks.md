# Tasks

Order follows dependencies. Status: `[ ]` open, `[x]` done with evidence in `evidence.md`.

- [x] T-01 Owner schema and file, `read_owner`, `context_of`, bind at start (AC-041, AC-042).
- [x] T-02 Takeover by typed `/v2-resume` with revision check, history, ticket note (AC-042, AC-043).
- [x] T-03 `save` refuses a checkpoint that differs from the recorded digest (AC-037, AC-041).
- [x] T-04 Fingerprint components, single-writer updates, commit allowance, `require_clean` and its gate wiring (AC-037, AC-040).
- [x] T-05 `/v2-resume reconcile` and `status.drift` (AC-040).
- [x] T-06 Guard context dispatch, `permission_mode` rule for foreign, previous-owner role denial (AC-035, AC-036, AC-042).
- [x] T-07 Foreign write, read and Agent rules (AC-037).
- [x] T-08 Shell scanner, git and gh and ai-dev option allowlists, credential printers (AC-035, AC-037, AC-039).
- [x] T-09 Typed command refusals and native origin check (AC-038, AC-042).
- [x] T-10 Compatibility tests: legacy run, 2.0.1 schema, existing suites (AC-044).
- [x] T-11 `docs/security.md`, `docs/troubleshooting.md`, CHANGELOG (REQ-044).
- [x] T-12 Native-harness evidence NH-1 to NH-5 in a disposable project (AC-035, AC-039, AC-042, AC-044).
- [x] T-13 Independent review of the exact revision, one consolidated fix round, draft PR to the integration branch.

Closed 2026-12-21 on branch `feature/c7-context-isolation`. Evidence: `evidence.md`. The pull request to `feature/workflow-lifecycle-convergence` is a draft. Nothing is merged to `master`; no tag or release.
