# Acceptance contract

Status: draft. Scenarios are finite release checks, not a requirement to invent new features. D = deterministic test; N = real native Claude Code execution. Evidence must include scenario ID, exact revision, environment, command or procedure, expected/observed outcome, result and artifact reference. Mark skips and unsupported environments explicitly. A scenario may prove multiple requirements and parity obligations.

| ID | Requirements | Acceptance scenario | Evidence |
|---|---|---|---|
| AC-01 | P-01,P-02 | Validate exactly eight roles, core without harness, deterministic generated adapters, valid references and no manual duplicate source. | D |
| AC-02 | P-03,P-04 | Run a feature from independent Analyst/Architect inputs to decision, rule register, acceptance, slices, implementation, test, full review and delivery. Demonstrate disagreement, bounded mediation and scoped context. | D+N |
| AC-03 | P-04,P-13 | Run bug-fix and direct task; run independent code-review and explicitly triggered PR-feedback; verify scope and applicable gates, delta review and rejection of unrequested feedback. | D+N |
| AC-04 | P-05,P-13 | Reject missing/stale evidence, late critical finding, unsigned or mismatched MUST approval; accept valid scoped human approval only for an eligible exception. | D+N |
| AC-05 | P-06,P-12 | Allow authorized edit; reject out-of-scope edit and unauthorized tool/Git/shell/network/credential/merge access. Attempt bypass via native tools, hooks, plugins, MCP and subprocesses in disposable environment; isolate test execution with positive and negative controls. | D+N |
| AC-06 | P-04,P-13 | Interrupt then resume from checkpoint in a fresh session; preserve counters; prove bounded review, CI and polish loops, one permitted infrastructure rerun per red CI run, trusted revision-bound CI evidence and persistent blocker on exhaustion. | D+N |
| AC-07 | P-07,P-08 | Install CLI; acquire a real immutable version over authorized HTTPS; verify integrity, reject tampering, operate offline, use two versions, preview upgrade, upgrade and roll back; preserve custom files and reject conflicts. | D + real distribution |
| AC-08 | P-07,P-09,P-10 | Migrate a disposable legacy project, including B1 layouts, preserve code/specs/decisions/config/instructions; prove preview, repeat/idempotence, backup and recovery; run one native workflow; retain v1 continuation path. | D+N |
| AC-09 | P-07,P-09,P-12 | Initialize disposable starter project with final compatible SHAs, check config/lock, load roles and complete a native workflow. | D+N |
| AC-10 | P-02,P-07 | Add alternate adapter without modifying canonical core or unrelated project content; report Copilot as deferred/unvalidated. | D |
| AC-11 | P-10,P-11 | Reconcile all legacy obligations; compare representative v1/v2 outcomes, extension behavior and token reporting; unknown metrics remain unknown. | D+N where behavior needs model |
| AC-12 | all | Green applicable Linux/Windows CI on final SHAs, independent final review, documented limitations, reproducible owner acceptance instructions, explicit owner acceptance and separate release/merge authorization. | D + human |

## Evidence rules

Implementation, simulation, deterministic test and native evidence are distinct. Do not count a test fixture or one experimental probe as full native validation. Map each of the existing 180 parity IDs to requirements and scenarios, with evidence or explicit maintainer-approved scope change. A single run can cover many rows; no requirement for 180 separate model calls. If a row remains unverified it is not passed. Fix any tooling rule that prevents recording genuine native verification without weakening evidence checks. Do not reopen a passed scenario unless its evidence is invalidated by a relevant change or a reproducible mandatory defect. Existing approved controls remain in force.
