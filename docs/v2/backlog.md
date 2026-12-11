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
- [ ] E11: deterministic verification run; native execution and trusted isolation smoke remain open.
- [ ] E12: obligation matrix and traceability evaluation delivered (`parity.md`);
  behavior evaluations and v1 comparison remain.
- [ ] E13: prototype and threat model only (`e13-threat-model.md`).
- [ ] E14: four compositions implemented and tested with the simulator only;
  `ai-dev run` accepts `--simulate` and `--dry-run`; no end-to-end run with a real model.
- [ ] E16: not validated against the final my-skills SHA.
- [ ] E18: not started.
- [ ] E15: implemented with local fixtures (`e15-contracts.md`); no wheel built, no real
  HTTPS release, signed tags not implemented.
- [ ] E17: W01, W02, W04 accepted provisionally; W03 PARTIAL.

Evidence levels (implemented, simulated, deterministic test, native validation)
and the status of each epic at `bba1231` are in `status.md`. No epic is complete
until the native level is recorded where its acceptance needs it.

The consolidated review on PR #1 reopened unmet acceptance. E04–E07 are
reopened by the E12 audit: obligations are lost in skill extraction, role
denial cases are incomplete, and workflow and isolation controls are partial.

E01 evidence: inspected both tracked layouts and default heads, legacy execution
and review rules, marketplace metadata, usage reporting, and starter conventions.
Architecture and backlog are documentation-only. Implementation and runtime
tests do not count as executed in E01.
