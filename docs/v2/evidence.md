# Validation evidence

This is draft verification, not release acceptance. The planned delivery gate
still requires native provider validation for unattended execution.

## Source and distribution compatibility

- Stable workflow, dotnet and writing marketplace files and the legacy
  token script were compared with my-skills base
  `b6f85c100c9dddd1c235b16deb2517c9b781a5eb`; no tracked differences.
- Starter kit `72aa2cb` preserves `CLAUDE.md`, `.claude/settings.json`
  and the coding standards. A temporary checkout exercised initialization,
  adding the second adapter, manifest verification (28 files), preview and
  migration of the legacy template (20 files), and rollback. Existing
  CLAUDE.md and settings were unchanged byte for byte.
- V2 profiles load separately. No legacy run is converted without a separate
  migration design. V1 command names are unchanged.

## Executed checks

- Portable suite: 28 tests passed, including 12 baseline contract subcases.
  The declarative instructions for controlled writing and the rule register
  are checked structurally; that is not a model behavior evaluation.
- Legacy HTTP helper: 147 tests passed. It uses loopback and temporary fixtures.
- Adapter rendering: identical skill bytes when both providers are selected;
  profiles specify only read/search tools, no shell, writes or merge.
- Runtime: verifies required criterion evidence, revision, late critical
  findings, scoped action denials and authenticated MUST approval.
- CLI: exercises all commands using clean temporary projects. It checks dry
  run, idempotence, rollback, local drift and symbolic-link refusal.

## Pending before release

1. Claude Code and GitHub Copilot CLI executables were absent in the Dot cloud
   environment. No native provider sessions, model evaluations, token totals,
   user-side VS Code tests or production changes were performed.
2. The runtime broker requires a trusted host and isolated platform. The
   cloud could not start a local bubblewrap network namespace (operation not
   permitted). Test handlers in the deterministic suite use disposable
   fixture data; they do not prove a production-grade OS sandbox. Native
   profiles intentionally fail closed for writes and tests.
3. Demonstrate a connected host with scoped writes, isolated tests, distinct
   specialist contexts, authenticated approval and comparison against the
   old workflow. Record provider version, interface and exact test results.
4. Keep both pull requests in draft until these limitations are addressed and
   the maintainer reviews. Do not merge automatically.

Reproduce the suites with `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover
-s tests/v2 -v` and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover
-s plugins/workflow/skills/api/tests -v` from the repository root.

## W01-W04 batch (commit 9539bee)

- GitHub CI run 47527891701: Windows 2025 ran 39 tests with no skips; Ubuntu
  24.04 ran 39 with 2 skips (Windows-only junction tests). Legacy HTTP helper:
  147 tests, 9 skipped on Windows and none on Ubuntu.
- Maintainer host, Windows 11, non-elevated: 39 tests, 38 passed, the symlink
  test skipped (NOT VALIDATED there). Both junction tests passed.
- Before the fix, `init` wrote 20 files outside a project whose `.claude` was a
  junction. The runtime now refuses that path.
- Limits: the hosted Windows runner is elevated, so its symlink result is not
  non-administrator evidence. Path checks do not stop a concurrent process
  that swaps a directory after the check. 8.3 short names of protected paths
  are not covered. No native model session ran for this batch.

## E12, E13 and E15 batch

- E12: `evals/parity/obligations.txt` holds the obligations with exact legacy
  anchors, checked against the committed legacy files. No row is `verified`.
  The audit is a single-author reading, not independently reviewed. The `api`
  script and humanizer patterns are audited at capability level only.
- E12 evaluations check traceability and four missing contract fields
  (expected failures). They are not model behavior evaluations. No v1 and v2
  model comparison ran.
- E13: see `e13-threat-model.md` for the one native probe and its limits.
- E15: proposed schemas and examples validate. No CLI behavior exists.
- W03 disposition after review: PARTIAL. Non-elevated symlink coverage is
  NOT VALIDATED.

## Restored procedures, gates and B1 patch

- Seven canonical skills now state the mediation, planning, rule register,
  implementation, review, verification and resume obligations. Prompt text is
  `partial` parity. No model evaluation ran.
- The gate blocks open MUST findings (also late ones), open SHOULD findings
  without an Architect deviation, and unresolved reported test failures. The
  engine counts at most two review and two CI fix rounds. No workflow loop calls
  the counter yet, and the host supplies all facts.
- A late MUST finding blocks. The v1 gate did not block late findings. This
  stricter rule needs maintainer confirmation.
- The four former expected failures are replaced by behavior tests.
- Open: independent review of the parity audit; no second reviewer was used.
- B1: patch and lock digests presented for approval; protected files unchanged.

## Batch after the integration decision (local, Windows 11, non-elevated)

- `legacy_guard.py check` and `parity.py check` pass; parity counts are the same.
- v2: 69 tests, 2 skipped (symlink creation needs privilege). NOT VALIDATED
  for those two on this host.
- B1: refined patch only; protected files unchanged. Model behavior not run.
- A2: retry limits and restart persistence tested on the reference host. No
  native harness calls it yet.
- A3: independent parity review is QUEUED. No reviewer or model run was started.
- E15: acquisition tested with a synthetic local repository. No real release,
  no HTTPS fetch.

## E15 implementation (local, Windows 11, non-elevated)

- Config and lock schemas, `init`, `check`, `upgrade`, `upgrade --to`,
  `adapter add`, `rollback`, `command`, format 1 manifest migration and the
  cache are tested with synthetic release repositories (no network).
- Tested: two projects on two versions; offline check; tampered cache, lock and
  pin; refusal without a confirmation; atomic migration and rollback.
- NOT VALIDATED: a wheel was not built or installed; no real HTTPS fetch; signed
  tags are not implemented; the two symlink tests are skipped on this host.

## E13 and E14 implementation (local, Windows 11, non-elevated)

- Approvals, runner, simulator, `ai-dev run` and four compositions (feature,
  bug-fix, code-review, pr-feedback) have deterministic tests.
- A composition keeps the review and CI round counters across workflows. The
  third review round writes a blocker. A CI failure after delivery returns to
  delta review and then the delivery gate.
- T5 on POSIX has a test that runs only on Linux. It is skipped on this host.
- NOT VALIDATED: any native session, real signer, real container, Windows T5,
  cancellation, plugin and hook bypass.

## E12 rules in code, and T5 on Linux

- `core/scripts/flowpolicy.py` enforces, as host-side checks, 19 legacy rules
  that were missing: refused Git and GitHub commands, commit message shape,
  run branch, clean tree, CI mode from workflow files, CI re-run and missing
  run, epic scope and order, pending PR feedback, one draft pull request,
  description sections, output tail and session budgets. Each row stays
  `partial`: no workflow calls these checks yet and no model ran.
- The commit imperative check is a heuristic.
- T5 (directory swapped for a link) passes on Ubuntu 24.04 in CI. The first
  version of the check was skipped there because of a wrong feature test. A
  separate test now fails on Linux if the feature test breaks again.
- Parity: 180 obligations, 58 missing, 109 partial, 13 equivalent unverified,
  0 verified.
- A3 (independent parity review) is QUEUED. Cost under the existing allowance
  could not be confirmed, so no model reviewer ran.

## Delivery policy on engine transitions

`engine.submit` now refuses a gate stage without trusted workspace facts and applies `flowpolicy`: run branch, head equal to the run revision (stale evidence), clean tree and, at the delivery gate, commit message, pull request state, description sections and default-branch separation. `engine.ci_transition` treats a result for another commit as no result, allows one re-run for an infrastructure failure and sends a real failure to a fix round; the third round writes a blocker. `engine.advance` pauses a run at a workflow boundary after 16 agent calls (12 in a mediation workflow) and `engine.resume_session` continues it with a fresh budget. `engine.begin_run` and `begin_feedback_run` apply scope, dependency order, the clean tree rule and the pending feedback rule. Counters live in the persisted run state, so they survive a restart. Tests: `tests/v2/test_policy_wiring.py`. Not wired: the Git command gate in a native provider session (reference host only), the tail limit for command output, and CI mode discovery from workflow files at run start.
