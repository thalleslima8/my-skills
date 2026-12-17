# Implementation plan — my-skills v2 hybrid framework

Status: planned, not authorized for implementation. Date: 2026-12-13.
Approved product baseline: 60e19f6b374ba4f07ce0806c2ff36c8dbe04044b (G1 recorded at 34c58d03c60135589c8703f8c592fb3faf15650d).
Code baseline: 610fac2. Companion starter baseline: b0c78fb.
Authority: product.md, architecture.md, acceptance.md, delivery.md. This plan refines gap-analysis.md; it does not add requirements or reopen PD-001–016. Reversible technical choices are delegated. No release, merge, paid service or new external permission is authorized.

## 1. Strategy

Evolve the existing branch incrementally. Preserve the eight canonical roles, reusable skills, management CLI, distribution integrity, state and deterministic checks. Make Claude Code the first operational harness. Use its native sessions, agent invocation, tools and permission facilities; do not build a second model execution platform. Retain simulations as test fixtures, never as native acceptance evidence. Use a small set of reusable workflow stages rather than duplicating prompts across entry points.

Before changing an interface, inventory its callers, generated artifacts, packaging and tests. Keep v1 plugin paths, commands and saved runs intact except separately approved legacy maintenance. Do not delete custom runtime or security code until its callers, replacement safeguards or safe non-use are demonstrated. No mandatory broker, launcher or Docker dependency. Keep unsupported operations disabled.

## 2. Technical design

### 2.1 Canonical versus generated assets

Use existing core/agents, core/skills, core/extensions, core/workflows, core/policies, core/schemas and core/scripts. Add canonical templates and workflow entry definitions where needed. adapters/render.py generates deterministic harness assets, including entry points and role profiles; generated content is not independently edited. Select the simplest supported Claude Code mechanism after checking the installed client version and official documentation. Names such as /spec and /feature remain provisional; use a v2 namespace if necessary to avoid v1 collisions. Copilot rendering remains explicitly unvalidated; no native Copilot delivery gate.

The top-level harness session coordinates the Orchestrator role. Native specialist sessions receive only relevant briefs, rule subsets, paths and expected output contracts. Keep initial Analyst and Architect assessments independent and Reviewer independent of implementation. Use the approved PD-003 participation matrix; conditionals are driven by documented need, not arbitrary mandatory calls. Resume restores the original workflow and role selection.

### 2.2 Project artifacts and state

Full specs use spec.md, decisions.md, plan.md, tasks.md and evidence.md under specs/<id>-<name>/. Reduced specs consolidate equivalent information in spec.md. The EARS/Gherkin skill owns semantic guidance. Deterministic checks cover unique IDs, references, mandatory acceptance coverage, lifecycle transitions and required records; agents assess ambiguity and semantic adequacy.

Keep .ai-dev/config.json and lock.json as the existing per-project configuration and resolution contract. Keep structured executable commands and explicit undefined values; do not create a second executable command source. Reuse state schemas and atomic persistence; choose a single documented v2 checkpoint location and keep v1 .flow state separate. Store spec identity, approved revision/content digest, workflow/stage, current code revision, counters, evidence references, pending work and blocker status. Do not persist secrets or raw transcripts. State changes must reject stale/conflicting writes. The spec lifecycle and execution interruption are distinct.

### 2.3 Approval and quality boundaries

Record G1 against the exact approved requirement/scope/acceptance baseline, not against mutable plan or evidence fields. For a reduced task, record explicit initial request as approval only if PD-007 conditions hold; never infer missing material choices. Validate approval before product edits in the framework path. Material specification change invalidates the affected approval until G2 is resolved; unrelated work may continue.

Reuse runtime.py delivery checks, engine.py transitions, approvals.py and flowpolicy.py as appropriate through small deterministic interfaces callable from the native workflow. Read actual revision and CI facts from trusted local Git/GitHub sources, not model assertions. Check state and evidence at stage boundaries. Keep missing, failed or stale mandatory evidence and open critical findings blocking; no self-approved exception. Use existing verified approval mechanisms or an equally trustworthy native human-controlled mechanism, with exact scope and revision. Never claim prompt-based checks prevent arbitrary harness activity. Do not enable an operation when required safeguards are unavailable.

Default limits: mediation 2, review fixes 2, CI fixes 2, optional polish 1, infrastructure rerun 1 per failed CI run; configurable within PD-010. Persist counters across sessions and revisions of the same run. At exhaustion preserve checkpoint and concrete blocker, not a new review cycle. Verify full/delta review baseline, findings, rule IDs and justified SHOULD deviations. Keep G3 and merge outside automated workflows.

### 2.4 Native permissions and testing

Map role capabilities to supported harness controls, distinguish enforced permissions from behavioral rules, and document exact limitations. No blanket unrestricted tools, bypass flags or production credentials. Spec/review paths must not modify product code. Scope Developer and Infra work, use separate test resources and verify authorization for destructive or paid operations. If native capabilities cannot enforce a needed boundary, block the affected operation or use an appropriate existing isolated environment. Docker remains optional. Protect paths and user files in all management operations.

### 2.5 Distribution

Preserve init, migrate, check, doctor, upgrade, rollback and adapter add. Update managed asset inventory, content digests and ownership rules for generated workflow entry points, templates and helpers. Ensure installed wheel and pinned release contain or resolve every required asset. Maintain explicit upgrade, two independent project versions, verified cache/offline rollback and no-write preview. Use authorized HTTPS test origin and immutable pin; do not publish a test tag or release without required authorization. Starter kit consumes the interface without copying framework logic.

## 3. Work packages

### WP1 — Native adapter and role contracts

Goal: native entry points and safe role profiles. Dependencies: approved baseline. Historical references: E03–E08, E13/E14.
Primary files: adapters/render.py, core/agents/, core/policies/roles.json, core/workflows/compositions.json, core/manifest.json, adapter tests.
Approach: inventory native capabilities, define canonical seven entry points, render them deterministically; align role profiles and conditional routing with PD-003; preserve legacy names; establish interface to state and gate helpers. Write-capable workflows remain blocked until WP2/WP3 approval and safety gates are connected.
Requirements: REQ-001–003, 007–008, 018–019, 022, 037, 045, 047.
Exit: structural tests prove eight roles, seven entry points, deterministic output and role mapping; native read-only smoke and capability evidence where available; no unsafe activation. AC-01 and AC-06 contributions, not full acceptance.

### WP2 — SDD and specification lifecycle

Goal: approved specification before code. Depends on WP1 entry/role contract. Historical references: E04–E07.
Primary files: core/skills/specify-change/, mediate-decisions/, register-rules/, plan-slices/, core/templates/ (proposed), core/schemas/, core/workflows/.
Approach: implement full/reduced templates and reusable EARS/Gherkin guidance; validate IDs and traceability; record separate spec status and execution state; implement approval record and G1 gate; integrate independent specialist assessments, questioning and bounded mediation; feature consumes approved specs, task uses reduced spec, bugfix establishes diagnosis and verification criteria. Spec-only path never writes product code. Connect native workflow checks as WP3 becomes available.
Requirements: REQ-004–006, 008–013, 046, 048; contributes to 041–042.
Exit: fixtures show valid full/reduced specs, invalid references rejected, lifecycle/approval transitions, withheld and stale approval refusal, no product edits from specification path; native demonstration of independent assessments when safe. AC-02/03/04 contributions.

### WP3 — Quality, workflow integration and continuity

Goal: operational native delivery with deterministic gates. Depends on WP1 and WP2 contracts.
Primary files: core/scripts/runtime.py, engine.py, flowpolicy.py, approvals.py, usage.py, core/schemas/, core/workflows/, core/skills/implement-slice/, review-change/, verify-acceptance/, checkpoint-run/, tests/v2/.
Approach: reuse or extract minimal gate/state functions; wire native stages to actual checks; complete scoped implementation, bugfix, review and requested PR-feedback flows; enforce G1/G2, trusted revision-bound CI, persistent configurable counters, review snapshot/delta, MUST/SHOULD/MAY, test failure triage and resume; preserve no-merge boundary. Add project model mapping and available usage reporting without inventing metrics. Document old runtime dependency dispositions and preserve or replace applicable safeguards. Activate native write paths only when their prerequisites pass.
Requirements: REQ-012–022, 035–046, 048–050.
Exit: positive/negative integration tests for missing/stale evidence, critical findings, human approval, unavailable safeguards, retry exhaustion, actual CI provenance, read-only review, requested feedback, resume and delivery. Native disposable runs demonstrate behavior before claiming supported operation. AC-03–07/12 contributions.

### WP4 — Distribution and starter integration

Goal: install and migrate with pinned versions. Depends on WP1 asset contract and WP2 templates; can work independently of WP3 implementation, but final native onboarding requires WP3.
Primary files: cli/ai_dev.py, cli/project.py, cli/distribution.py, packaging, managed manifests, tests/v2/, companion ai-starter-kit branch.
Approach: update renderer inventory, package and install from a clean environment; validate authorized immutable HTTPS acquisition, tamper rejection, offline rollback, coexistence and explicit upgrade; update starter AGENTS.md and onboarding to the hybrid model; add project-facing spec conventions and starter artifacts without duplicating framework logic. Preserve legacy B1 layouts and user customization; reconcile project rules that conflict with PD-007 through documented authority, not silent override. Coordinate compatible pins and record both SHAs.
Requirements: REQ-023–032, 037, 047.
Exit: deterministic migration/distribution suite, actual authorized HTTPS evidence, native disposable new-project and legacy-project runs, no unmanaged overwrite. AC-08–10. If external origin authorization is missing, record one precise blocker and finish independent work.

### WP5 — Compatibility and acceptance

Goal: close the approved baseline, not the historical platform backlog. Depends on WP1–WP4 outcomes.
Primary files: specs/legacy-reconciliation.md, evals/, scripts/parity.py, tests/, docs/v2/ evidence records, final acceptance evidence.
Approach: confirm all 180 preliminary dispositions against actual source and approved REQ/AC; preserve useful optional extensions where inexpensive, obtain explicit owner disposition before removing user-facing behavior; do not demand internal mechanism parity. Preserve licenses and protected legacy surfaces. Execute all twelve acceptance groups with required deterministic, native, actual HTTPS and human evidence as applicable. Split broad Gherkin groups into smaller test cases without changing their approved meaning. Run final Linux/Windows CI and independent review on compatible SHAs. Provide reproducible maintainer acceptance instructions.
Requirements: REQ-032–037, 043–045, 047 and final verification of all REQ-001–050.
Exit: evidence for all AC-01–12 except final human action until owner performs it; no open mandatory/critical finding, complete legacy dispositions, final report and explicit remaining owner action. Do not merge or publish a final release.

## 4. Dependency and sequencing

WP1 -> WP2 -> WP3 -> WP5.
WP1 + WP2 -> WP4 -> WP5; final WP4 native checks require WP3.
WP1/2 interfaces may be designed together; WP3 gate/state tests may start once WP2 approval/state contract is stable. Legacy reconciliation can start in any package, finish in WP5. Use small commits and existing branch; no force-push, no merge. Do not make a package wait for unrelated human decisions. Never mark a package accepted merely because its unit tests pass.

## 5. Test strategy and traceability

- Unit: renderer determinism, schema/ID validation, lifecycle/approval binding, counters, permission/config interpretation, path safety, distribution integrity.
- Integration: invoke actual workflow-facing gate interfaces, use disposable Git repositories and fixtures; assert positive and negative results. Simulation is explicitly labelled.
- Native: real Claude Code sessions using generated artifacts, independent roles, all seven workflow entry points, safe edits and denied operations, approval and resume, PR preparation. Record harness version and configured permissions. No additional paid service assumed.
- Distribution: wheel installation, real authorized HTTPS immutable source, offline cache, upgrades and rollback.
- Regression: legacy guard, existing legacy tests, Linux/Windows CI, representative v1/v2 comparisons and applicable optional extensions.
- Evidence: each record carries REQ/AC, exact tested revision(s), environment, procedure, expected/actual result, status, artifact and limitations. Use separate evidence for a simulated versus native run. Skipped tests are not passed. Map each requirement to at least one concrete check in tasks.md/evidence. Re-run affected evidence after relevant changes; no blanket restart of accepted work.

## 6. Risk and decision handling

| Risk | Mitigation |
|---|---|
| Native tool permissions differ by version | Verify actual client capabilities; disclose limits; block unsupported operations |
| Gate code exists but native workflow bypasses it | Test native entry paths and deterministic gate calls, not just direct unit calls |
| Refactoring removes security or legacy behavior | Call-graph inventory, regression tests, retain protections until safe replacement/non-use |
| Generated assets drift or package omits files | Deterministic render and managed inventory tests; clean install |
| Old parity/backlog becomes a second spec | Map to approved REQ/AC; classify internal details and optional work separately |
| CI or native access unavailable | Record precise missing evidence; continue independent work, no false acceptance |
| Repeated reviewer/implementer cycles | Apply PD-010 limits; cite concrete mandatory failures; optional work deferred |

Only escalate material scope/security/compatibility changes, eligible exceptions, new cost/access, protected legacy modifications or release/merge. Consolidate foreseeable owner decisions; do not request approval of ordinary reversible design choices. The technical plan is not an additional human gate.

## 7. Next artifact and stop condition

Produce tasks.md as a finite, dependency-ordered checklist with stable task IDs, package, requirement/acceptance references, affected files, concrete verification and completion evidence. Keep implementation paused until maintainer explicitly requests the handoff. After implementation, report against approved acceptance scenarios and stop when delivery.md definition of done is satisfied. No new epic or gate based solely on reviewer preference.

This plan is based on preliminary source inspection, not an independently executed test suite or full dependency audit. Exact native integration mechanism, file names for new helpers/templates and state storage layout are reversible technical choices to validate during implementation; no new product decision is implied.
