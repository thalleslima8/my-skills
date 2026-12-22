# Evidence

Candidate revision: `fa3685a74dcea3c6628e72a98b4bb741edde4e7d` on `feature/c1-final-baseline-review` (code and tests). The evidence file and the progress text were added after it. Specification: baseline digest `92c89b9637aaa4ed37d0bf352004e2b5f14af428e6101cbb9eae37d8f6fe7151`, approved by the maintainer with PD-C02 and PD-C05.

## Automated results

| Check | Result |
|---|---|
| `python -m unittest discover -s tests/v2` | 579 tests, 8 skipped. The first run had 13 failures, all in the new test file: the new record schema used a keyword (`maxLength`) that the repository validator does not know. The schema was corrected (`pattern`). The two test modules that cover the change (`test_final_review`, `test_spec_review`) were then run again: 71 tests OK. The other 566 tests of the first run passed |
| `scripts/legacy_guard.py check` | OK, 41 files |
| `plugins/workflow/skills/api/tests` | 147 tests OK, 9 skipped |
| `tests/packaging/smoke.py` | Not run: it needs an installed wheel |
| GitHub CI | Not run on the integration branch (the workflow runs for pull requests to `master`) |

The full suite was not run again after the schema correction. The correction touches only the new record schema, and the 71 tests that use it passed.

## Acceptance

- AC-001: `GateTest`, `PathTest`, `OwnerTest`, `LegacyTest` (no ledger record, one role, a changed digest, a whitespace change inside a line, different digests, a tampered record, the direct call with both bases, the typed approval with no run, a `Status` edit that keeps the review, a reduced specification that needs no review).
- AC-002: `ShapeTest` (every delta condition) and `DeltaTest` (accepted delta, short closure, unknown base, bad mode, a change outside the identifiers).
- AC-003: `BriefTest`, `GateTest.test_the_two_records_are_distinct_agents_of_one_run_and_one_brief`, `RollbackTest` (a release without the phase fails closed), `LegacyTest`.
- Tests of earlier behavior that changed: `test_spec_review.MediationTest.test_drafting_after_mediation_keeps_the_records` now expects the `spec-review` phase before `approval`. No test of the reduced or the `task` approval changed.

## Native-harness evidence (real Claude Code 2.1.352, `claude -p`)

Disposable synthetic project built by `scratchpad/nh/setup_real.py` from the working tree of the candidate. A hook-logging `ai-dev` shim wraps the real CLI. No real project, secret or customer data was used. The runs are headless on Windows with one harness version.

- NH-1: pass. A typed `/v2-approve 001-greeting 98c59b7e637e` in the owner session was blocked by the real `UserPromptExpansion` hook with "the final candidate was not reviewed: the analyst has no review ...; the architect has no review ...". No approval file existed. After both reviews, the same typed line was accepted: the specification became `Approved` and the approval record has basis `command` and the owner session.
- NH-2: pass. A real session launched `v2-analyst` and `v2-architect` for the exact digest. The ledger holds two `full` records for `98c59b7e637e` with two distinct agent identifiers and the same run, brief digest and policy digest. The assessment run (the earlier phase) produced two accepted assessments with the same brief. The agents have no `SubagentHandback` tool in this harness version, so their reports reached the engine through the final-message path that the engine already accepts.
- NH-3: pass. After an edit of the specification (new digest `86242dbf968c`), session A launched `v2-architect` for it. While it ran, a second session typed `/v2-resume` and took the run over (owner revision 2, previous owner listed). The report of A arrived and stayed on a ticket of the previous owner with status `open`. The ledger got no record for the new digest, and `flow status` still needed both roles. A first attempt of the takeover was refused because the edit of the specification is drift (`/v2-resume reconcile` first). That refusal is the expected C7 behavior.
- Extra observation: in the first NH-3 attempt, the report of the owner session (analyst, digest `e356fc25e855`) was recorded, as expected.

## Limitations

- The ledger is not signed. A process with the user's rights can rewrite it. The record id detects a change; it does not prevent one.
- The ledger and the digests prove that two launched agents delivered a report for the digest. They do not prove that a model reviewed well.
- Concurrency of the ledger write relies on the approvals lock. It is tested with the existing thread-based approvals test, not with two processes.
- The native runs are headless, on Windows, with one harness version. The NH-3 race is timing dependent. The run that is reported here is one run, with the ticket state shown above.
- The brief and policy digests are fixed at the first specialist launch of a run and are not read again from the files. A rule change in the middle of a run is not detected; `ai-dev flow reassess` computes them again (an absorbed change cannot dodge the gate, because both records of a candidate must carry equal digests).
- The delta closure adds every other requirement of the same section (DEC-004-09). A delta review therefore covers all requirements after any requirement change. This is conservative, not wrong.
