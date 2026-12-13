# Gap analysis — approved hybrid baseline

G1 approved by maintainer in conversation on 2026-12-13, for specification commit 60e19f6b374ba4f07ce0806c2ff36c8dbe04044b. This report is a preliminary source/evidence audit of that immutable revision; code baseline 610fac2, companion b0c78fb. It is not an implementation order, native execution, or release authorization.

## Conclusion

Preserve core, CLI, distribution, reusable skills and deterministic validation. Adapt native adapters, workflow coordination, state/quality gate integration and safety policies. Add missing SDD artifacts and lifecycle. Stop mandatory work on the custom broker/launcher/container platform; assess dependencies and safety before removal. No requirement is declared fully accepted here.

P = preserve candidate (substantial implementation or historical deterministic evidence); A = adapt or complete integration/evidence; G = material missing capability. These are implementation dispositions, not acceptance pass/fail. Counts: 13 P, 31 A, 6 G. All acceptance groups remain unaccepted (native, real distribution or final evidence not independently run). Source inspection was selective, not an exhaustive line-by-line audit. CI reports are historical, not re-executed.

## Requirement traceability

| Requirement | Acceptance | Disposition | Source | Gap / next action |
|---|---|---|---|---|
| REQ-001 | AC-01 | P | core/agents; adapters/render.py:_roles | Eight identities validated; native behavior pending |
| REQ-002 | AC-01 | P | core/manifest.json; core layers | Canonical structure exists |
| REQ-003 | AC-01 | A | adapters/render.py:render | Generated roles/skills exist; workflow entry points and native capability mapping absent |
| REQ-004 | AC-02 | A | core/workflows/mediate.json | Independent stages declared; actual separate native contexts not demonstrated |
| REQ-005 | AC-02 | A | core/skills/mediate-decisions; core/extensions/grill-me | Four-round default conflicts with two; wire questioning and decision records |
| REQ-006 | AC-02, AC-03 | A | core/workflows/plan.json; core/skills/plan-slices | Planning exists; consume approved spec and align conditional roles |
| REQ-007 | AC-01, AC-03, AC-04 | G | core/workflows/compositions.json; adapters/render.py | Five compositions, seven internal graphs but no seven native entry points; spec and resume not public compositions |
| REQ-008 | AC-01, AC-03, AC-04 | A | core/workflows/plan.json; implement-slice.json; review-full.json | Fixed Analyst/Tester/Security stages conflict with conditional matrix; Infra routing not demonstrated |
| REQ-009 | AC-02, AC-04 | G | core/skills/specify-change/SKILL.md | No standalone full/reduced spec workflow or approved document template contract observed |
| REQ-010 | AC-02 | G | core/skills/specify-change; core/schemas/requirements.json | Only generic requirements and mandatory IDs; add EARS/Gherkin skill, templates and traceability checks |
| REQ-011 | AC-02 | G | core/schemas/run.json; requirements.json | Run state exists; six-state specification lifecycle and independent blocker status not established |
| REQ-012 | AC-02, AC-03, AC-04 | G | core/workflows/plan.json:approve-readiness; engine.py | Readiness record is not demonstrated G1 approval bound to baseline; block native implementation without it |
| REQ-013 | AC-05 | A | core/scripts/approvals.py; runtime.py:delivery_errors | Scoped exception checks exist; integrate actual human G2 and material change gate |
| REQ-014 | AC-05, AC-12 | A | runtime.py:delivery_errors; engine.py:submit | Deterministic missing/stale/critical checks reusable; native evidence and invocation absent; keep non-waivable critical block |
| REQ-015 | AC-05 | A | runtime.py:delivery_errors; review-change | Deviation handling exists; late SHOULD and approval semantics need alignment with PD-009 |
| REQ-016 | AC-05 | A | core/skills/review-change; evidence schema | Rule/location checks exist; ensure severity and requirement IDs in native findings |
| REQ-017 | AC-05 | P | core/skills/review-change; runtime.py | MAY/advisory nonblocking declared; confirm native behavior |
| REQ-018 | AC-06 | A | adapters/render.py:_profile; core/policies/roles.json | All native roles read-only; adapt permissions without blanket unsafe access |
| REQ-019 | AC-06 | A | adapters/render.py; cli/launcher.py; reference_host.py | Old fail-closed broker boundary exists; use actual harness safeguards and report unavailable capabilities |
| REQ-020 | AC-06 | A | core/skills/verify-acceptance; runner.py | Disposable test guidance and Docker evidence exist; integrate project-specific safe tests natively |
| REQ-021 | AC-06 | A | flowpolicy.py:redact_secrets; verify-acceptance; approvals | Redaction and secret rules exist; validate native artifact handling |
| REQ-022 | AC-06 | A | core/policies/roles.json; approval components | Paid approval and production/merge denial exist; native destructive operation control not validated |
| REQ-023 | AC-08, AC-09 | P | cli/ai_dev.py:parser/execute; tests/v2/test_cli.py | Management commands implemented; preserve and update adapter artifacts |
| REQ-024 | AC-08, AC-09 | P | cli/ai_dev.py:preview/plan; tests/v2/test_cli.py | No-write previews tested in fixtures |
| REQ-025 | AC-08, AC-09 | P | cli/ai_dev.py:check_managed/transaction; runtime.py:migration_safe_path | Conflict refusal and path protection exist; retain regression tests |
| REQ-026 | AC-08, AC-10 | A | cli/distribution.py:acquire/fetch; cli/ai_dev.py:build_lock | Pins/digests implemented; real authorized HTTPS evidence missing |
| REQ-027 | AC-08 | P | cli/project.py; cli/distribution.py; distribution tests | Per-project pin and two-version fixture evidence |
| REQ-028 | AC-08 | P | cli/distribution.py:verify_cached; cli/ai_dev.py:rollback_plan | Offline cache and rollback tested with fixtures |
| REQ-029 | AC-08 | P | cli/ai_dev.py:plan; project lock | Explicit upgrade path; verify final integration |
| REQ-030 | AC-10 | A | ai-starter-kit@b0c78fb:AGENTS.md; docs/ai-dev-v2.md | Onboarding exists but references read-only profiles and epics; add SDD artifacts and final compatibility |
| REQ-031 | AC-09, AC-10 | A | cli/ai_dev.py:migrate; B1 legacy skill; starter fixtures | Preservation fixtures exist; test full migration and native workflow against final version |
| REQ-032 | AC-09 | P | plugins/; evals/baseline/legacy-lock.json; legacy_guard.py | Opt-in v1 path and protected maintenance exist; final regressions pending |
| REQ-033 | AC-11 | A | evals/parity/obligations.txt; scripts/parity.py | 180-row inventory exists; reclassify against approved scope, not 180 mandatory native tests |
| REQ-034 | AC-11 | P | core/skills/controlled-writing; core/extensions/controlled-writing-flags | Reusable guidance exists; behavioral evidence pending |
| REQ-035 | AC-11 | A | core/policies/models.json; engine.py:model_for; cli/project.py | Tier policy exists; actual project-level native selection not demonstrated |
| REQ-036 | AC-11 | A | core/scripts/usage.py:aggregate/compare_versions | Unknown metrics handled; native collection/report per session missing |
| REQ-037 | AC-10 | G | adapters/render.py; cli/ai_dev.py:run_workflow | Profiles read-only and native run disabled; native workflow and gates integration absent |
| REQ-038 | AC-03, AC-04 | A | core/workflows/review-full.json/review-delta.json; flowpolicy.py:snapshot_delta | Full/delta definitions exist; snapshot capture not wired, native independence untested |
| REQ-039 | AC-07 | P | runtime.py:state_write; engine.py; run schema | Durable state and counters implemented; native integration pending |
| REQ-040 | AC-07 | A | runtime.py:resume; core/workflows/resume.json | Resume contract exists; native entry point and clean-session evidence absent |
| REQ-041 | AC-07 | A | engine.py:record_fix_round/ci_transition; mediate-decisions; run schema | Review/CI counters exist; hard-coded caps, four-round mediation, polish missing and rerun counter per workflow not failure |
| REQ-042 | AC-07 | A | engine.py:record_fix_round; run schema | Persistent blockers for review/CI exist; extend to approved configurable limits |
| REQ-043 | AC-07, AC-12 | A | runtime.py:delivery_errors; engine.py:ci_transition; reference_host.py | Revision checks exist; CI supplied by caller, need trusted actual CI source in native path |
| REQ-044 | AC-03, AC-12 | A | core/workflows/delivery.json; flowpolicy.py:description_errors | PR checks exist; actual native PR preparation unvalidated |
| REQ-045 | AC-12 | A | core/policies/roles.json; flowpolicy.py | Merge denied in old host; preserve native no-merge boundary and human G3 |
| REQ-046 | AC-05 | A | core/skills/register-rules | Current fallback precedence differs from PD-008; align without overriding legal/security rules |
| REQ-047 | AC-01, AC-12 | P | docs/v2/native-validation.md; DA-008; adapter profiles | Copilot explicitly deferred; preserve truthful labels |
| REQ-048 | AC-04 | A | core/workflows/compositions.json:bug-fix; verify-acceptance | Composition reuses plan/implement/review; dedicated diagnosis/reproduction stage not established |
| REQ-049 | AC-04 | A | core/workflows/compositions.json:code-review; review-change | Read-only review contract exists; native execution and conditional Security pending |
| REQ-050 | AC-04 | A | engine.py:begin_feedback_run; review-change; comment-triage schema | Triage and request checks exist at host level; ensure native entry invokes before edits |

## Work packages (proposed order, not authorized implementation)

1. WP1 — Native adapter and role contract (E03–E08, E13/E14): generate seven harness entry points; map capabilities per role, conditional specialist routing, actual approval/safety constraints. Reuse graphs as internal stages. No custom launcher required. AC-01/06.
2. WP2 — Specification lifecycle (E04–E07): full/reduced templates, EARS/Gherkin skill, lifecycle, G1 record tied to approved spec, independent specialist contexts, two-round default, explicit spec-only path and approved-spec feature/task paths. AC-02/03/04.
3. WP3 — Deterministic gates and state (E07/E12/E14): invoke reusable validators from native workflow boundaries; G2, review snapshots, actual revision-bound CI, configurable counters (including polish and per-failure rerun), resume, PR feedback triage, no-merge rule. AC-05/07/12. Test positive/negative cases. Retain protected path and credential safeguards.
4. WP4 — Distribution and starter (E09/E10/E15/E16): preserve CLI and per-project pins; real authorized HTTPS validation; align starter instructions/templates, remove competing executable command sources, preserve legacy projects and B1. AC-08/09/10. Can progress independently of WP2/3 except final adapter contract.
5. WP5 — Compatibility and acceptance (E11/E12/E17/E18): review legacy dispositions, usage and controlled writing, execute native scenarios and cross-platform CI, record evidence, owner acceptance. AC-11/12 and all remaining ACs. No release/merge without separate authority.

## Retire from mandatory scope, not blindly delete

- cli/launcher.py and prototypes/e13/broker_mcp.py: custom broker-only launch is not a release requirement. DA-029's 64KB limit is not a product limitation if that path is not used. If retained as an optional tool, document its limit and keep disabled unless safe.
- core/scripts/reference_host.py, runner.py, simulator.py, engine.py: assess call graph; retain useful deterministic checks, fixtures, state and optional isolation. Do not remove protections until replacement or safe non-use is evidenced.
- Old E13/E17 bypass certification, mandatory native ai-dev run and broker-specific edit mechanisms: superseded as implementation-specific gates by PD-001/011/013. Actual native permissions and safe test resources remain required.
- No mandatory signed tag, Copilot native support, or 180 separate model executions. Preserve existing distribution integrity and compatibility protections.

## Outstanding scope questions

No new owner decision is required to begin planning from approved baseline. The legacy inventory below flags user-facing behaviors outside explicit requirements for a single consolidated disposition review before removal, not automatic deletion. Real HTTPS test publication or external access requires authorization if not already available. No paid service is assumed. G1 does not approve implementation, release or merge.

## Legacy inventory reconciliation (preliminary)

See [legacy-reconciliation.md](legacy-reconciliation.md). Historical matrix is evidence, not another specification. Each classification must be confirmed with concrete source/evidence during the relevant work package; no historical row is marked verified by this document.

## Evidence limitations

Source: core manifest, generated adapter, workflow JSON, selected skills, runtime/engine/flowpolicy, schemas, management/distribution CLI, historical status and evidence, starter AGENTS.md and PR file inventory. Existing code tests were not re-run; native Claude Code execution not available in this review. The last implementer report at 610fac2 claims green CI and 314 local tests, seven skipped; not final evidence. Final acceptance must use exact compatible revisions. The PR description still reflects the historical plan and should be updated after reconciliation, not treated as current requirements.
