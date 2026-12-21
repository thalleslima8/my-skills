# my-skills 2.0 delivery backlog

Mark an epic complete only when each listed acceptance condition has recorded
evidence. Review and fix before committing each epic. Incomplete work does not
move the release gate. The sole publication target is a draft pull request.

| Epic | Depends on | Requirements and acceptance evidence |
|---|---|---|
| E01 Architecture | — | Read both repositories; record role permissions, layer boundaries, state, compatibility and delivery rules. Verify Markdown diff and coverage against the mission. |
| E02 Baseline and evaluations | E01 | Pin both v1 revisions; execute existing tests; capture fixture obligations and distinguish source evidence from live harness evaluation. |
| E03 Canonical core | E02 | Introduce versioned portable layout, artifact inventory and AGENTS.md; validate core with no provider selected. |
| E04 Skill extraction | E03 | Move common procedures to open-format skills, retain provenance, avoid manually duplicating provider instructions. Validate names, dependencies and legacy behavior. |
| E05 Eight roles | E04 | Define eight separate contracts with positive and denial cases. Validate capabilities and references to skills. |
| E06 Workflows | E05 | Implement independent mediation, planning, implementation, review, checkpoint and handoff workflows; exercise transition dependencies, unresolved decisions and resume. |
| E07 Runtime and state | E06 | Validate schemas, persist state atomically and enforce gates and tool capabilities. Test omitted acceptance evidence, late critical findings, human MUST exceptions and isolated test enforcement. |
| E08 Adapters | E07 | Deterministically render Claude Code and GitHub Copilot assets from core. Validate output and fail closed where harness cannot supply critical guarantees. |
| E09 ai-dev CLI | E08 | Verify init, migrate, check, doctor, upgrade, rollback, adapter add, no-write migration/upgrade previews, conflict refusal and preservation of user-owned files. |
| E10 Starter kit | E09 | Publish compatibility-safe starter instructions and harness-agnostic template; exercise new project and legacy onboarding using the CLI. |
| E11 Verification | E10 | Execute compatibility and regression suites, inspect generated assets, report native harness status and disclose gaps. Verify both draft PRs; do not merge. |
| E12 Functional parity | E01 | Obligation-level matrix: legacy source, obligation, v2 destination, enforcement, evaluation, status. Each obligation has a verified equivalent or an approved scope change. |
| E13 Operational runtime | E12 contracts | Native entry point, engine, adapter, trusted host and eight roles. Allowed edit succeeds; out-of-scope edit and unauthorized operation fail; contexts and tests are isolated; resume succeeds; stale evidence is rejected. |
| E14 Workflow composition | E12, E13 | Feature, bug fix, code review and PR feedback run end to end without legacy flow; other workflows have complete contracts and validation criteria. |
| E15 Packages and versions | E01 | Installable CLI, immutable versions with integrity, project config and lockfile, explicit upgrade and rollback. Two projects use different versions at the same time. |
| E16 Starter integration | E15 | Owned by ai-starter-kit PR #1; no duplicated framework logic. |
| E17 Native and cross-platform | E13, E15 | Claude Code validation of contexts, scoped writes, isolated runner, resume, reviews and permissions. Linux and Windows CI. |
| E18 Behavior and release | E14, E16, E17 | v1 and v2 comparison, gate scenarios, new-project and legacy end-to-end runs, updated documentation. No automatic merge. |

## Checkpoint

- [x] E01: architecture and dependency backlog reviewed.
- [x] E02: baseline and behavioral fixtures; 147 legacy tests passed.
- [x] E03: canonical core, versioned manifest and repository guidance.
- [ ] E04 (reopened): 12 extracted open-format skills and a provenance map.
- [ ] E05 (reopened): eight role contracts and declared capability policy.
- [ ] E06 (reopened): seven independently validated workflow graphs.
- [ ] E07 (reopened): deterministic runtime, schemas, state and 9 runtime tests.
- [ ] E08 (reopened): deterministic Claude Code and Copilot read-only profiles; 3 adapter tests.
- [ ] E09 (reopened): ai-dev commands, dry runs, ownership, rollback and 7 CLI tests.
- [ ] E10 (reopened): opt-in starter kit (companion Draft PR #1; commit 72aa2cb).
- [ ] E11: deterministic verification run, including real-Docker runner isolation in CI
  (`runner-isolation`) and wheel install (`packaged-entry-point`); one experimental native probe;
  complete native execution remains open.
- [ ] E12: obligation matrix, traceability evaluation and independent review R1-R8
  delivered (`parity.md`, `evals/parity/review.txt`); run start and CI result wired at host
  level only; 10 rows missing; behavior evaluations and v1 comparison remain (`status.md`,
  "Step 2 result").
- [ ] E13: broker, reference host, policy wiring and Docker runner isolation tested in CI
  (`runner-isolation`); one experimental native probe (`e13-threat-model.md`); full native
  validation open.
- [ ] E14: four compositions implemented and tested with the simulator only;
  `ai-dev run` accepts `--simulate` and `--dry-run`; no end-to-end run with a real model.
- [ ] E16: not validated against the final my-skills SHA.
- [ ] E18: not started.
- [ ] E15: implemented with local fixtures (`e15-contracts.md`); CI builds and installs the
  wheel (Ubuntu, Windows); no real HTTPS release, signed tags not implemented.
- [ ] E17: W01, W02, W04 accepted provisionally; W03 PARTIAL.

Evidence levels (implemented, simulated, deterministic test, native validation)
and the status of each epic at `bba1231` are in `status.md`. No epic is complete
until the native level is recorded where its acceptance needs it.

The consolidated review on PR #1 reopened unmet acceptance. E04–E07 are
reopened by the E12 audit: obligations are lost in skill extraction, role
denial cases are incomplete, and workflow and isolation controls are partial.

## Acceptance criteria by epic (reviewed at `bba1231`)

Each criterion shows its best evidence: **D** deterministic test, **S**
simulated run, **N** native validation. `[x]` needs the level the criterion
requires; otherwise it stays `[ ]`. Review plan steps 2 to 6 on PR #1 name the
work that remains.

**E08–E11 (reopened)**
- [x] Claude Code and Copilot profiles render deterministically and are read-only (D).
- [ ] Claude Code loads all eight profiles and denies direct edits and shell (N).
- [ ] Copilot native validation: DEFERRED, NOT VALIDATED (DA-008).
- [x] CLI commands, dry runs, rollback, user-file preservation, junction and symlink refusal (D, Linux and Windows CI).
- [ ] W03 symlink refusal without administrator privilege (N: the CI runner is elevated).
- [ ] New-project and legacy onboarding on the final SHAs (E16).

**E12 — parity (step 2)**
- [x] 180-obligation matrix with source, destination, enforcement, evaluation, status (`parity.md`).
- [x] Independent review of the 180 rows: 10 missing, 139 partial, 31 equivalent-unverified, 0 verified; 130 native-required.
  (D: one verdict per row in `evals/parity/review.txt`, checked by `scripts/parity.py check`.
  Not covered: the reviewers are model agents that wrote none of the destinations, with no
  human review; the 130 native-required rows did not run natively. The 15 rows that the step-2
  code changed had an independent delta review, R9: 14 unchanged, FLOW-07 stays missing, 0
  regressions; `status.md`, "Step 2 result".)
- [ ] `begin_run`, `begin_task_run` and `ci_transition` wired into the production flow, not only called by tests.
  (Host level done, D: `ReferenceHost.begin_run`, `begin_task_run` and `ci_result`, DA-025 to
  DA-027. CLI pending: `ai-dev run` does not call them, step 4.)
- [ ] Positive and negative tests for review, CI, evidence, MUST approval, resume and session-limit gates.
  (D for each gate in `evidence.md`, "Gate matrix". Open: the polish-round bound (REV-20) has
  no code and no test.)
- [ ] Broker 64 KB edit limit: alternative implemented, or restriction accepted by the maintainer.
  (Restriction documented and submitted for maintainer acceptance, NOT accepted: DA-029,
  `e13-threat-model.md`.)
- [ ] Each obligation verified, or a maintainer-approved scope change.

**E13 — runtime (step 4)**
- [x] Allowed edit succeeds, out-of-scope edit fails, stale evidence rejected, resume works (S, D through `ReferenceHost`).
- [x] Docker runner boundary in a real container: network, scope, credentials, escape, privilege (D, CI `runner-isolation`).
- [x] Experimental headless native probe: broker as the only tool, in-scope edit, out-of-scope denial (one run; not full validation).
- [ ] Same results in a native Claude Code session, repeatable and complete (N).
- [ ] Native tools, plugins, hooks, extra MCP and subprocesses cannot bypass the broker (N).
- [ ] Independent specialist sessions, authenticated human approval, isolated test runner (N).

**E14 — workflows (step 4)**
- [x] Four compositions run through the simulator (S).
- [ ] `ai-dev run` operational beyond `--simulate` and `--dry-run`.
- [ ] feature, bug-fix, code-review and pr-feedback end to end with a real model (N).
- [ ] Other workflows have complete contracts and validation criteria.

**E15 — distribution (step 3)**
- [x] Resolution, cache, lockfile, upgrade, rollback and two versions at once, on local fixtures (D).
- [x] Wheel built in a clean environment and installed with its entry point, Ubuntu and Windows (D, CI `packaged-entry-point`).
- [ ] HTTPS acquisition of a real pre-release with immutable commit and verified digest.
- [ ] Install of a real release, offline cache from it, tampered version refused.

**E16 — starter kit (step 5)** (ai-starter-kit PR #1)
- [ ] Validated against the final my-skills SHA in disposable new and legacy projects, with one native flow each.
- [ ] Compatible SHAs of both repositories and merge order recorded.

**E17 — native and cross-platform (step 4)**
- [x] Linux and Windows CI (D).
- [ ] Claude Code validation of contexts, scoped writes, isolated runner, resume, reviews and permissions (N).

**E18 — release (step 6)**
- [ ] v1 and v2 comparison; tokens only where measured.
- [ ] Independent final review and CI at the final SHAs.
- [ ] Reproducible acceptance test and maintainer acceptance.
- [ ] README, CHANGELOG, architecture and limitations updated.
- [ ] Explicit maintainer authorization for release and merge. No automatic merge.

E01 evidence: inspected both tracked layouts and default heads, legacy execution
and review rules, marketplace metadata, usage reporting, and starter conventions.
Architecture and backlog are documentation-only. Implementation and runtime
tests do not count as executed in E01.

## Required before the 2.0.1 release

- [x] Parallel reviewers: the criterion result of the last delivery wins, so a later `pass` can replace a `fail`.
  Keep the worst result. Add a regression test that delivers `fail` and then `pass`.
  Done (specification 001, AC-032). Independent review pending.

## Optional follow-ups of specification 001

Not required for its acceptance.

- Reject a background ticket from the task notification that says no report was delivered, so that a relaunch in the same prompt is possible.
- Mark a finding as raised by security when security reports again a finding of the reviewer.
- Close a finding whose location text changed: today the closure needs the original ID, rule and location.

## Open follow-up of issue 3

- [ ] Native check of the `/v2-` command warning in the VS Code text box. The warning exists (specification 001, REQ-009 and AC-013; `guard.unexpanded_command`) and was tested with `claude -p` and the VS Code entry point. The extension interface was not driven. Tracked in specification 008 (epic C5) of the workflow lifecycle initiative. See [issue 3](https://github.com/thalleslima8/my-skills/issues/3) and [CLI troubleshooting](../../cli/README.md#when-a-v2-command-does-not-start-a-run).
