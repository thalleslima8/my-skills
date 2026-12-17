# Implementation tasks — my-skills v2

Status: D7–D10 approved on 2026-12-15. One additional correction round for R-1/R-2/F5 only; D7 correction round done at 42075c9 (R-1, R-2, F5 closed in code; delta verification PASS; CI green). T-18 done (tag `v2.0.0-rc.1`). T-21 done. Interactive native runs of 2026-12-17 are recorded in `evidence.md` (T-20 done; T-13, T-23, T-24 pass with limitations); The maintainer accepted v2.0.0-rc.1 at 42075c9 on 2026-12-17 (GO, U-1 to U-5 accepted; D11). T-25 and T-26 are done. Merge and release are not authorized. See decisions.md and evidence.md.
G1 baseline: 60e19f6b374ba4f07ce0806c2ff36c8dbe04044b. Technical plan: 406422bfd4d0bc0fc42f263e7bc34076e0521ffa.
Authority: [product.md](product.md), [architecture.md](architecture.md), [acceptance.md](acceptance.md), [delivery.md](delivery.md), [plan.md](plan.md). The historical backlog and parity matrix are evidence, not independent requirements.

## Execution protocol

- Start only after explicit handoff. Use the existing feature/v2-architecture branch; do not merge, force-push, release, incur new costs or modify protected legacy assets without applicable authorization.
- Execute dependency-ready tasks. Each task is a finite slice; implementation details and exact helper paths may be adjusted without new product approval. A dependency is complete only when its exit evidence is recorded, unless the task explicitly permits parallel preparation. T-21 can run early. Native evidence may be collected in the final validation tasks where explicitly indicated.
- A checkbox is checked only after its stated verification passes and a link to evidence is recorded. Use pending / in progress / blocked / done in the progress record. A blocked task stays unchecked, records the exact unmet requirement, reason, evidence, next action and dependency impact. Continue independent work.
- Keep a single evidence ledger (specs/evidence.md or linked existing equivalent): task ID, REQ/AC, tested code SHA(s), environment/harness version, command or procedure, expected/observed result, pass/fail/blocked/not run, artifact link and limitations. No fabricated evidence, simulated-as-native results or skipped-as-pass. Track implementation commits separately from evidence-only commits.
- Apply PD-010 bounds: mediation 2, review fixes 2, CI fixes 2, optional polish 1, infrastructure retry 1 per failed CI run, configurable as approved. Do not reset counters by starting a fresh review. Review findings need a violated approved requirement/rule and reproducible evidence. Do not reopen passed tasks unless relevant changes invalidate evidence or a reproducible mandatory defect exists.
- Escalate only actual material scope/security/compatibility issues, eligible MUST exceptions, protected legacy changes, new access/cost or human acceptance/release/merge. Consolidate genuine decisions. Optional improvements go to backlog; no new mandatory tasks without traceability and applicable change control.
- No extra approval gate at each package boundary. Package exit is an evidence checkpoint, not a claim of full acceptance. T-26 belongs to the maintainer; the implementation agent stops at T-25 and reports readiness or concrete blockers.

## Task checklist

### WP1 — Native adapters and roles

- [x] **T-01 — Inventory current callers, generated assets, protected legacy paths and native Claude Code capabilities. Record installed version, available permissions, current CI/test baseline and runtime dependency/safety map.**
  - Depends on: None.
  - Requirements: REQ-001, REQ-002, REQ-018, REQ-019, REQ-032, REQ-047. Acceptance: AC-01, AC-06, AC-09.
  - Affected areas: core/, adapters/, cli/, tests/, plugins/.
  - Verification/exit: Inventory links to source; baseline test commands/results or explicit unavailable status; no protected change. Identify actual enforced versus behavioral controls.
  - Evidence: done. `inventory.md`; baseline in `evidence.md`.

- [x] **T-02 — Define seven canonical public workflow entries and deterministic native rendering; retain internal graphs and v1 names; label Copilot unvalidated.**
  - Depends on: T-01.
  - Requirements: REQ-001, REQ-002, REQ-003, REQ-007, REQ-047. Acceptance: AC-01.
  - Affected areas: core/workflows/, core/manifest.json, adapters/render.py, adapter tests.
  - Verification/exit: Render twice and compare bytes; assert eight roles and seven entries, no collision or duplicated procedure; all generated references resolve.
  - Evidence: done. D `test_adapters`.

- [x] **T-03 — Map PD-003 mandatory/conditional participation and native role permissions; define gate interface and safe entry routing. Keep write paths disabled pending T-15.**
  - Depends on: T-01, T-02.
  - Requirements: REQ-008, REQ-018, REQ-019, REQ-022, REQ-045, REQ-037. Acceptance: AC-01, AC-06, AC-12.
  - Affected areas: core/agents/, core/policies/roles.json, adapters/, workflow tests.
  - Verification/exit: Exercise role matrix and conditional cases; native read-only smoke where available; denied capabilities and unsupported safeguards documented; no merge path.
  - Evidence: done. D role matrix; N gate cases.

### WP2 — SDD and specification lifecycle

- [x] **T-04 — Create full and reduced spec templates, reusable EARS/Gherkin guidance and stable requirement/acceptance IDs; retain controlled-writing guidance.**
  - Depends on: T-02, T-03.
  - Requirements: REQ-009, REQ-010, REQ-034. Acceptance: AC-02, AC-04, AC-11.
  - Affected areas: core/skills/specify-change/, core/templates/ (proposed), core/schemas/.
  - Verification/exit: Generate both fixtures; verify mandatory sections, positive/negative/boundary examples, semantic review guidance and no mandatory BDD dependency.
  - Evidence: done. `core/templates/`, `ears-gherkin`; D `test_specs`.

- [x] **T-05 — Implement deterministic ID/reference/mandatory coverage checks and six-state spec lifecycle independent of run blockers; use atomic state with stale-write rejection.**
  - Depends on: T-04.
  - Requirements: REQ-010, REQ-011, REQ-039. Acceptance: AC-02, AC-07.
  - Affected areas: core/schemas/, core/scripts/runtime.py, validation helpers.
  - Verification/exit: Tests reject duplicate/dangling IDs, missing mandatory AC, invalid transitions and stale writes; valid state survives restart; blocked status does not change lifecycle.
  - Evidence: done. D `test_specs`.

- [x] **T-06 — Bind G1 to approved requirements/scope/acceptance digest and actual human approval; support unambiguous reduced-task request; invalidate affected approval on material changes; preserve unrelated work.**
  - Depends on: T-05.
  - Requirements: REQ-012, REQ-013, REQ-009. Acceptance: AC-02, AC-03, AC-04, AC-05.
  - Affected areas: core/schemas/, approvals.py, workflow gate helpers.
  - Verification/exit: Absent, stale, forged/agent-only and ambiguous approvals refuse affected edits; valid approval and eligible explicit reduced request pass; plan/evidence updates do not invalidate unchanged approved scope.
  - Evidence: done. D `ApprovalTest`; N approval and refusal.

- [x] **T-07 — Integrate independent Analyst/Architect initial contexts, grill-me, decision register, rule hierarchy and bounded mediation with default two rounds; record unresolved critical issues.**
  - Depends on: T-03, T-04, T-05.
  - Requirements: REQ-004, REQ-005, REQ-006, REQ-008, REQ-041, REQ-042, REQ-046. Acceptance: AC-02, AC-07.
  - Affected areas: mediate-decisions/, register-rules/, plan-slices/, core/workflows/.
  - Verification/exit: Fixtures show independent briefs, counterargument, DA traceability, rule conflicts, two-round exhaustion and independent work continuation; native independence evidence collected in T-23.
  - Evidence: done. N spec (independent contexts, mediation); counter limit D.

- [x] **T-08 — Compose spec-only, feature, task and bugfix paths: no product edits in spec; feature consumes approved scope; task reduced spec; bug diagnosis/reproduction before fix where possible.**
  - Depends on: T-06, T-07.
  - Requirements: REQ-006, REQ-007, REQ-008, REQ-009, REQ-012, REQ-048. Acceptance: AC-02, AC-03, AC-04.
  - Affected areas: core/workflows/, core/skills/, adapters/.
  - Verification/exit: Entry-path tests assert approved-spec requirement, no edits before gate, correct role routing, scoped plan and bug evidence; mutating paths stay gated until T-15.
  - Evidence: done. D entry tests; N task, spec, feature, bugfix.

### WP3 — Quality and native integration

- [x] **T-09 — Expose reusable deterministic G1/G2/delivery checks at workflow boundaries; align MUST/SHOULD/MAY, rule precedence, authenticated scoped exceptions and critical finding handling.**
  - Depends on: T-05, T-06, T-07.
  - Requirements: REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-046. Acceptance: AC-05, AC-12.
  - Affected areas: runtime.py, approvals.py, engine.py, review-change/, register-rules/.
  - Verification/exit: Missing/failed/stale evidence blocks; ineligible/forged/replayed or wrong-scope approvals fail; eligible human exception succeeds; justified SHOULD and optional MAY do not block improperly.
  - Evidence: done. D `ReviewAndLimitTest`.

- [x] **T-10 — Persist checkpoint, revision, work, counters and blocker; implement configurable 2/2/2/1/1 defaults for mediation/review/CI/polish/infrastructure rerun per failed CI run; resume without chat.**
  - Depends on: T-05, T-09.
  - Requirements: REQ-039, REQ-040, REQ-041, REQ-042. Acceptance: AC-07.
  - Affected areas: engine.py, run schema, checkpoint-run/, resume workflow, project config.
  - Verification/exit: Boundary tests for each counter, new CI failure identity and restart; exhaustion preserves blocker; stale/conflicting state rejected; fresh session restores original workflow.
  - Evidence: done. D limits and resume; N resume and review limit.

- [x] **T-11 — Wire independent full review and actual baseline snapshots; delta checks open findings and new diff; record severity, rule/REQ, concrete evidence; standalone review read-only.**
  - Depends on: T-08, T-09.
  - Requirements: REQ-014, REQ-016, REQ-038, REQ-043, REQ-049. Acceptance: AC-03, AC-04, AC-05, AC-12.
  - Affected areas: review-full.json, review-delta.json, review-change/, flowpolicy.py.
  - Verification/exit: Fixtures prove baseline captured, changed content detected, open findings rechecked, stale review rejected; review never edits product; independent native evidence in T-23.
  - Evidence: done. D snapshot, delta, late findings; N review.

- [x] **T-12 — Read actual revision/CI identity and results from trusted sources, distinguish simulation, enforce CI corrections/retry bounds, prepare draft PR and report; never auto merge.**
  - Depends on: T-09, T-10, T-11.
  - Requirements: REQ-014, REQ-041, REQ-042, REQ-043, REQ-044, REQ-045. Acceptance: AC-03, AC-07, AC-12.
  - Affected areas: engine.py, flowpolicy.py, delivery workflow, Git/GitHub evidence helpers.
  - Verification/exit: Test missing/wrong-revision CI, infrastructure retry versus fix, genuine failure and actual success; PR contains scope/tests/evidence; merge denied; real CI confirmation in T-25.
  - Evidence: Done; actual read-only GitHub CI evidence G1 at ce0d46e in evidence.md. Revalidate if relevant change invalidates it. See `decisions.md` and `evidence.md`.

- [x] **T-13 — Connect scoped native editing and project-defined test commands with separated test data; protect credentials, enforce available permissions, reject unavailable safeguards and unauthorized destructive/cost operations; classify test failures.**
  - Depends on: T-03, T-08, T-09.
  - Requirements: REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-048. Acceptance: AC-04, AC-06.
  - Affected areas: verify-acceptance/, implement-slice/, roles policy, native adapter, safety tests.
  - Verification/exit: Disposable fixture allows expected operations and denies configured restricted ones; no production access, secret leakage or unrestricted bypass; report enforcement limits; native safety validation in T-24.
  - Evidence: Open: D7 authorizes one correction round for R-1/R-2, focused tests and independent delta verification. Repeat affected native credential tests interactively (D8); no sandbox redesign. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): open, not met at ce0d46e. Two mandatory defects are open (`evidence.md` R-1, R-2): an exclusion pathspec with a trailing slash (`core/scripts/guard.py:401`), and `git log --follow -p` / `git show --follow`. The D6 correction rounds are used (2 of 2). Native rows A1–A5 passed at 5f5d462 but do not apply to ce0d46e (hook changed). Next action: the maintainer decides a new correction cycle.
  - Interactive native validation (2026-12-17, 42075c9): A3–A5 passed for the 9 exercised operations; R-1 and R-2 did not reproduce. Evidence in `evidence.md` (A3–A5). Open: a hook call from a subdirectory and the Glob/Grep observation (U-4). The maintainer accepted U-4 as a residual limitation (D11, 2026-12-17); the task is closed on that disposition.
  - D7 round (2026-12-15): code corrected at `42075c9` (R-1 exact pathspec compare, R-2 `--follow` refused while a credential name is known, F5 "Never merge" in the Copilot profile). Focused tests and independent delta verification: PASS. Native A3–A5 repeat at 42075c9 is pending with the maintainer (runbook). Left open until then.

- [x] **T-14 — Complete native feature/task/bugfix/review/explicit PR-feedback routing, including triage before edits and requirement-linked review; reuse stages.**
  - Depends on: T-08, T-09, T-11.
  - Requirements: REQ-007, REQ-008, REQ-013, REQ-038, REQ-048, REQ-049, REQ-050. Acceptance: AC-03, AC-04, AC-05.
  - Affected areas: compositions.json, review-change/, engine.py, comment-triage schema.
  - Verification/exit: Integration fixtures for all five paths; unrequested feedback does not start, conflicting feedback requires appropriate resolution, review-only path cannot change code.
  - Evidence: done. D; N all entries. PR correction path D only.

- [x] **T-15 — Connect actual native entry points to deterministic gates/state and safe capability checks. Retain or isolate old runtime by documented dependency/safety disposition; enable mutating entries only after their prerequisites and safety checks pass.**
  - Depends on: T-03, T-06, T-08, T-09, T-10, T-11, T-12, T-13, T-14.
  - Requirements: REQ-007, REQ-012, REQ-018, REQ-019, REQ-037, REQ-040, REQ-045. Acceptance: AC-01, AC-03, AC-04, AC-06, AC-07, AC-12.
  - Affected areas: adapters/, core/workflows/, core/scripts/, native integration tests.
  - Verification/exit: End-to-end entry-path tests prove checks are invoked, denied/missing approval blocks affected edits, safe positive path works and resume is callable; no mandatory broker/Docker or unsafe fallback. Native acceptance remains T-23/24.
  - Evidence: done. `evidence.md`, Old runtime.

- [x] **T-16 — Implement project-level model mapping where supported, role-specific context and usage collection from available provider metrics; preserve legacy report.**
  - Depends on: T-03, T-10, T-15.
  - Requirements: REQ-008, REQ-035, REQ-036. Acceptance: AC-01, AC-11.
  - Affected areas: core/policies/models.json, cli/project.py, usage.py, adapter reporting.
  - Verification/exit: Model selection fixture, unknown versus zero metrics, duplicate/conflicting usage detection and legacy report regression; native report or truthful unavailable status.
  - Evidence: done. D usage and model tests; N `flow usage`.

### WP4 — Distribution and starter kit

- [x] **T-17 — Include new generated entries, templates and helpers in installed assets and ownership/digest manifests; preserve management commands, preview, explicit upgrade, independent pins and offline rollback.**
  - Depends on: T-02, T-04, T-05.
  - Requirements: REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029. Acceptance: AC-08, AC-09, AC-10.
  - Affected areas: cli/ai_dev.py, cli/project.py, cli/distribution.py, packaging, managed inventory.
  - Verification/exit: Clean wheel install and all management command tests; two versions, tampering, unmanaged drift, no-write preview, offline rollback and no automatic upgrade.
  - Evidence: done. Wheel smoke; D `test_cli`, `test_distribution`.

- [x] **T-18 — Validate acquisition from an authorized immutable HTTPS source using actual transport and pin/digest verification. Do not publish tags/releases or expand access without authorization.**
  - Depends on: T-17.
  - Requirements: REQ-026, REQ-027, REQ-028, REQ-029. Acceptance: AC-08.
  - Affected areas: cli/distribution.py, distribution fixtures and evidence.
  - Verification/exit: Actual source URL/ref/digest and acquisition result, tampered/unapproved origin refusal, verified cache and offline rollback. If authorization or access unavailable, record precise blocker; continue independent tasks.
  - Evidence: D1/D10 authorize the same single immutable pre-release tag after candidate mandatory defects are closed and applicable CI/review pass. Actual HTTPS, pin/digest and cache checks pending. No renewed approval needed. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): blocked. The tag `v2.0.0-rc.1` was not created on purpose: a tag cannot move, and the candidate ce0d46e has open mandatory defects (T-13). The HTTPS acquisition was not run. Next action: tag a candidate with no open mandatory defect, then follow `evidence.md`, maintainer procedure step 12.
  - D1/D10 result (2026-12-15): done. Tag `v2.0.0-rc.1` created once on `42075c9`, pushed alone, never moved. Actual HTTPS fetch, commit and digest match, cache offline hit, tamper refusal, unlisted-source refusal, `init`/`check`/`rollback` ok. Details in `evidence.md` (T-18 result).

- [x] **T-19 — Align starter instructions with hybrid SDD, spec conventions, project config and one executable command source. Remove no user-facing legacy behavior without authority; retain B1/legacy layouts.**
  - Depends on: T-04, T-06, T-17.
  - Requirements: REQ-030, REQ-031, REQ-032, REQ-023, REQ-024, REQ-025. Acceptance: AC-09, AC-10.
  - Affected areas: ai-starter-kit feature/v2-architecture, AGENTS.md, onboarding, template tests.
  - Verification/exit: Template checks and migration fixtures preserve code/tests/specs/decisions/ADRs/glossary/MCP/custom files and v1 state; repeat/rollback safe; no framework logic duplicated.
  - Evidence: done. ai-starter-kit 8a1aff2.

- [x] **T-20 — Test final compatible pinned starter and existing-project migration paths in real Claude Code; use disposable fixtures, not personal production projects.**
  - Depends on: T-15, T-17, T-19.
  - Requirements: REQ-026, REQ-030, REQ-031, REQ-032, REQ-037. Acceptance: AC-09, AC-10.
  - Affected areas: both repos, disposable native migration/onboarding fixtures.
  - Verification/exit: Record both SHAs and native runs for new and migrated projects; verify user content, no overwrite, v1 continuation and successful v2 workflow; final HTTPS evidence still T-18.
  - Evidence: Open: D8 requires interactive C1 revalidation and C4 at compatible candidate SHAs. C2/C3 retain applicable evidence only. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): open. Revisions: my-skills ce0d46e (CI run 49387761439), ai-starter-kit c8786d3 (CI run 49387782467). `evidence.md` C2 (CLI migration at 5f5d462, CLI code unchanged at ce0d46e) and C3 (v1 and v2 entries available) pass. C1 (starter project) is not accepted as evidence until the maintainer accepts the Bash grant that its session used. C4 (v2 workflow in the migrated project) is blocked by headless permission. Next action: maintainer procedure steps 9–10.
  - Interactive native validation (2026-12-17, 42075c9): done. C1 (commit 4f5f570) and C4 (commit 47bb670) passed with the starter at c8786d3; AGENTS.md, settings and `.flow` preserved. `evidence.md`, C1 and C4 rows.

### WP5 — Compatibility and acceptance

- [x] **T-21 — Confirm all 180 preliminary legacy dispositions individually against actual source/REQ/AC. Preserve licensing and protected v1; retain optional extensions when feasible; consolidate proposed user-facing removals for G2.**
  - Depends on: T-01.
  - Requirements: REQ-002, REQ-032, REQ-033, REQ-034. Acceptance: AC-01, AC-09, AC-11.
  - Affected areas: specs/legacy-reconciliation.md, evals/, legacy guard, extensions.
  - Verification/exit: 180 unique rows with exact source, rationale, evidence or linked pending task and status; no forced internal parity; explicit owner approval for any actual user-facing removal. Can begin early; final closure in T-25.
  - Evidence: Done: 180 dispositions recorded; D2–D5 and EF E1–E4 evidence at ce0d46e. No blanket reopening. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): done. `legacy-reconciliation.md` "Final dispositions": 180 rows (57 native gate, 68 native instruction, 36 optional extension, 15 superseded, 4 v1 only), each with a source and evidence or rationale. D2, D3 and D5 set FLOW-06/07/08, ROLE-15 and USE-02 (owner approval of the `v1 only` rows). EF-01 (D4): `evidence.md` E1–E4 at ce0d46e, kind D with the real `dotnet ef` through `ai-dev flow verify`. Limit: no Claude Code session used the extension at ce0d46e (headless permission).

- [x] **T-22 — Execute deterministic acceptance and regression checks; verify all mapped checks and legacy dispositions; split broad Gherkin groups into concrete cases without changing semantics.**
  - Depends on: T-15, T-16, T-17, T-19, T-21.
  - Requirements: REQ-001, REQ-002, REQ-003, REQ-007, REQ-008, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029, REQ-030, REQ-031, REQ-032, REQ-033, REQ-034, REQ-035, REQ-036, REQ-047. Acceptance: AC-01, AC-08, AC-09, AC-10, AC-11.
  - Affected areas: tests/v2/, evals/, legacy tests, acceptance fixtures.
  - Verification/exit: Record actual test output and revision; cover renderer, management, migration, legacy, writing and usage; skipped/unavailable not pass; no unresolved missing deterministic coverage.
  - Evidence: done. `evidence.md`, Deterministic and CI results.

- [x] **T-23 — Execute real spec, feature, task, bugfix, standalone review, PR-feedback and resume workflows in disposable projects; demonstrate independent contexts, G1, scoped slices and traceability.**
  - Depends on: T-15, T-16, T-19.
  - Requirements: REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-037, REQ-038, REQ-039, REQ-040, REQ-048, REQ-049, REQ-050. Acceptance: AC-02, AC-03, AC-04, AC-07, AC-10.
  - Affected areas: native Claude Code acceptance fixtures and evidence.
  - Verification/exit: Actual client/model/session evidence for all seven entries, withheld/supplied approval, independent review, no unrequested feedback and fresh-session resume; record exact outcomes without raw secrets/transcripts.
  - Evidence: Open: run A6 complete PR-feedback correction interactively under D8; distinguish simulated GitHub from actual native session. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): blocked. `evidence.md` A6: at 5f5d462 the native PR-feedback correction path stopped at the first Bash call (headless permission). The session that used a Bash grant ran only `flow status` and `spec new`. Its result is discarded. The correction path has D evidence only. Next action: maintainer procedure step 9.
  - Interactive native validation (2026-12-17, 42075c9): A6 passed with limitations (commits d833c3f, c37902e, 004abd6; simulated GitHub). Observations are listed in `evidence.md`. Not a mandatory defect.

- [x] **T-24 — Exercise real native gate checks, approvals, safety, missing safeguards, optional findings, bounded retries and stale evidence using disposable data.**
  - Depends on: T-15, T-23.
  - Requirements: REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-041, REQ-042, REQ-043, REQ-045, REQ-046. Acceptance: AC-05, AC-06, AC-07, AC-12.
  - Affected areas: native quality/safety acceptance fixtures and evidence.
  - Verification/exit: Positive/negative cases demonstrate enforced controls and distinguish behavioral ones; actual native evidence, no unsafe tests; blocked or unsupported cases reported accurately.
  - Evidence: Open: run B1–B4 interactively under D8; maintainer personally enters eligible fixture MUST exception under D9. Retain actual GitHub CI read evidence and label simulated retry. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): blocked. `evidence.md` B1 (stale approval) not run: an operator error, Git Bash path conversion. B2 (critical finding), B3 (CI retry and limit, simulated `gh`) and B4 (MUST exception) blocked by headless permission. B4 also needs maintainer input, and its fixture is not yet at the review gate. G1 passes: `workflow.ci` read the real GitHub CI of ce0d46e (runs 49387761439, 49387774438) and returned `action: continue`, `source: github` (kind D, read-only `gh`). Next action: maintainer procedure steps 9 and 11.
  - Interactive native validation (2026-12-17, 42075c9): B1, B2, B3 and B4 passed with limitations. U-1: the exception is enforced and consumed by the gate, but `flow deliver` and the PR body do not display it (display field only). U-2 (critical delivery gate not run natively) and U-3 (simulated CI, one revision) are accepted coverage limitations. See `evidence.md`.

- [x] **T-25 — Close requirement/evidence matrix against final compatible code SHAs; run applicable Linux/Windows CI and independent review; resolve only mandatory blockers within approved bounds; record legacy dispositions and reproducible maintainer procedure.**
  - Depends on: T-18, T-20, T-21, T-22, T-23, T-24.
  - Requirements: REQ-043, REQ-044, REQ-045, REQ-047. Acceptance: AC-01, AC-02, AC-03, AC-04, AC-05, AC-06, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12.
  - Affected areas: specs/evidence.md (proposed), specs/legacy-reconciliation.md, CI, both PRs.
  - Verification/exit: All 50 REQ and 12 AC groups have required evidence or eligible approved exceptions, except pending human acceptance; green applicable CI, no open critical/mandatory blocker, all 180 dispositions closed; docs/PR state coherent, draft maintained.
  - Evidence: Open: D7 single correction round R-1/R-2/F5 and independent delta verification; exact revision evidence, applicable CI, outstanding native and HTTPS validation. Stop on unresolved mandatory blocker; no further correction authorized. See `decisions.md` and `evidence.md`.
  - Final closure (2026-12-14): blocked. CI is green at ce0d46e (run 49387761439, five jobs on `ubuntu-24.04` and `windows-2025`). The D6 review ran and used 2 of 2 correction rounds. The historical counters are kept. Mandatory defects R-1 and R-2 stay open (AC-06, REQ-021), F5 stays open, and T-13, T-18, T-20, T-23 and T-24 are not complete. The AC and REQ matrices and the maintainer procedure are in `evidence.md`. Reported once, as D6 requires; affected work stopped.
  - Final report (2026-12-17): no mandatory defect confirmed at 42075c9. U-2, U-3 and U-5 are accepted as documented coverage limitations. U-1 is a missing display field, not a gate defect. U-4 is a non-blocking observation with one unverified subdirectory case. Recommendation: CONDITIONAL GO. Report: `T-25-ACCEPTANCE-REPORT.md` (outside the repository). The maintainer accepted U-1 to U-5 and decided GO on 2026-12-17 (D11); T-25 is closed.

- [x] **T-26 — Human-only final acceptance (G3 acceptance component). Present exact revision, limitations and acceptance instructions. Do not merge or publish.**
  - Depends on: T-25.
  - Requirements: REQ-044, REQ-045. Acceptance: AC-12.
  - Affected areas: final evidence and PR status.
  - Verification/exit: Maintainer explicitly accepts final delivery; record acceptance. Merge/release require separate explicit authorization; no automated action. Stop when delivery.md Definition of Done holds.
  - Evidence: Done (2026-12-17). The maintainer formally accepted `v2.0.0-rc.1`, SHA `42075c91d9136f05606bbf2b0f77dba0fcb2c2e8`, decision GO, and explicitly accepted U-1 to U-5 (D11 in `decisions.md`; `evidence.md`, "Final acceptance"). No merge, release or additional tag is authorized. PR #1 stays a draft.

## Final stop condition

T-01–25 must be complete or have an eligible explicitly approved disposition before reporting readiness for human acceptance. T-26 is the separate human acceptance action, not an implementation task. All mandatory acceptance outcomes, legacy dispositions, compatible SHAs, CI and independent review follow delivery.md. No merge or release is included in this checklist. Do not create another implementation cycle solely for optional improvements.

The task breakdown and file targets are technical planning choices based on the preliminary gap analysis. No code or tests have been executed by this document creation. The first task validates the starting inventory before changes.
