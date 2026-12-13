# Product requirements

Status: consolidated draft for final G1 approval. PD-001–016 are individually approved; this synthesis is not yet a work order. MUST/SHOULD/MAY follow PD-009.

## Goal

A reusable, harness-independent AI-assisted software engineering framework that preserves the useful v1 process while separating roles, procedures, orchestration and tooling. The first supported native harness is Claude Code. The companion starter kit is a consumer template, not a second framework.

## Approved product decisions

### PD-001 — Hybrid framework (approved by maintainer, 2026-12-13)

my-skills owns canonical roles, skills, workflows, deterministic quality gates, checkpoints, artifact validation, installation and versioning. The harness owns model execution, agent sessions, native tools and execution permissions. A custom broker, sandbox or agent execution platform is not a product requirement. Existing runtime components may be reused when they serve the approved product requirements.

The framework must disclose harness limitations, distinguish process checks from security enforcement, and refuse to claim guarantees it cannot demonstrate. Do not silently weaken existing safety controls or enable unsafe execution. Required safety outcomes are defined by PD-011.

This decision supersedes the draft assumption that a custom controlled runtime is mandatory. Conflicting draft architecture, acceptance and historical delivery criteria require reconciliation before implementation resumes; subsequent approved PD decisions apply.

### PD-002 — Seven specialized workflows (approved 2026-12-13)

| Workflow | Purpose |
|---|---|
| Specification | Refine requirements, mediate disagreements and produce an approved spec without implementing product code. |
| Feature | Plan and implement an approved feature spec. |
| Task | Deliver a limited-scope change using a reduced spec and proportionate process. |
| Bugfix | Investigate, reproduce, correct and verify a defect. |
| Review | Independently review code without modifying product code. |
| PR feedback | Explicitly requested analysis and resolution of pull request comments. |
| Resume | Continue a suspended workflow from its checkpoint. |

The proposed command names (/spec, /feature, /task, /bugfix, /review, /pr-feedback, /resume) remain provisional; adapters expose equivalent native entry points. Preserve the v1 /flow path for existing users. Resume restores the original workflow, not a new set of role requirements.

### PD-003 — Proportionate role participation (approved 2026-12-13)

M = mandatory participation; C = conditional on complexity, scope or risk; — = not involved by default.

| Role | Spec | Feature | Task | Bugfix | Review | PR feedback |
|---|---|---|---|---|---|---|
| Orchestrator | M | M | M | M | M | M |
| Analyst | M | C | — | C | — | C |
| Architect | M | M | C | C | — | C |
| Developer | — | M | M | M | — | M |
| Tester | — | M | C | M | — | C |
| Infra | — | C | C | C | C | C |
| Security | C | C | C | C | C | C |
| Reviewer | — | M | M | M | M | M |

The Orchestrator selects conditional specialists based on actual need and risk. Conditional participation does not waive required testing or safety checks. An independent Reviewer must not review its own implementation.

### PD-004 — Separate specification and implementation cycles (approved 2026-12-13)

Specification: understand the need, refine requirements, mediate conflicts, define acceptance and obtain human approval of the spec. Implementation: plan, implement scoped slices, test, independently review against the approved spec and deliver a PR. A reduced spec is sufficient for simple tasks; its minimum content and approval mechanics follow PD-005 and PD-007. A material spec change requires human approval. Reversible implementation decisions remain delegated. Optional improvements do not become release blockers merely because a reviewer suggests them.

### PD-005 — EARS requirements and Gherkin acceptance (approved 2026-12-13)

Use EARS for functional requirements and applicable non-functional requirements: ubiquitous, event-driven, state-driven, unwanted behavior, optional feature and combinations where needed. Use Gherkin Given/When/Then scenarios for acceptance, including positive, negative and boundary cases where relevant. Gherkin is a writing convention, not a mandatory BDD library or executable test framework. Stable REQ and AC identifiers link requirements, scenarios, implementation, tests and evidence. Scenarios must not silently introduce new product requirements.

Full specification directory: specs/<id>-<name>/ containing spec.md (metadata, context, objectives, in/out scope, functional and non-functional requirements, business rules, acceptance, dependencies, constraints, open questions and approval), decisions.md, plan.md, tasks.md and evidence.md. A reduced spec may consolidate these in one spec.md with objective, scope, requirements, acceptance, concise plan, checklist, evidence and decisions when needed. Use a reusable specification skill rather than duplicating EARS/Gherkin guidance in agent prompts. Validate identifiers and traceability deterministically where practical; agents assess semantics, atomicity, ambiguity, conflicts and testability. No EARS compiler is required. Apply the same conventions to the my-skills v2 specifications during reconciliation.

### PD-006 — Specification lifecycle (approved 2026-12-13)

Draft -> Refining -> Approved -> Implementing -> Validating -> Completed. Blocked/interrupted execution is recorded separately from specification status. New material requirements after approval require change control; they are not automatically added to the baseline.

### PD-007 — Human approvals and technical autonomy (approved 2026-12-13)

G1 Specification: human approval of scope, requirements and acceptance. For a simple task, an explicit initial request can serve as reduced-spec approval only when objective and acceptance are unambiguous and no material decision is inferred. Record the basis of approval.
G2 Exception: human approval for material scope changes, material risks, or eligible exceptions to mandatory rules; never self-approve or bypass non-waivable safeguards.
G3 Merge: final delivery acceptance and explicit merge authorization. No automatic merge. Technical planning, implementation, testing and review corrections within approved scope are delegated and need no individual approval.

### PD-008 — Rule hierarchy and progressive disclosure (approved 2026-12-13)

Apply framework policies (process, quality, authority), project rules (AGENTS.md, standards, ADRs, architecture, conventions and glossary), approved feature specification, then technical plan and implementation. Lower layers cannot silently override higher-layer mandatory rules. Surface conflicts and obtain authorized resolution where needed. Load only relevant instructions and reusable skills for the active role and stage; preserve necessary safety constraints and acceptance context.

### PD-009 — Quality rule levels (approved 2026-12-13)

MUST blocks delivery when unmet; SHOULD permits a documented justified deviation; MAY is optional and delegated. Review findings identify the violated requirement or rule, severity and evidence. Optional suggestions do not block delivery. Eligible MUST exceptions require G2; non-waivable safeguards cannot be bypassed.

### PD-010 — Bounded correction cycles (approved 2026-12-13)

Configurable defaults: two Analyst/Architect mediation rounds, two code-review correction rounds, two CI failure correction rounds, one optional polish round and one CI rerun per infrastructure failure. A remaining mandatory blocker at exhaustion requires a recorded blocker, preserved checkpoint and human intervention. Limits never waive mandatory requirements. Preserve counters across resume; optional improvements may be deferred. Existing incompatible historical retry rules must be reconciled against this decision.

### PD-011 — Harness-native safety (approved 2026-12-13)

Use native harness permissions and security mechanisms, project/task edit scopes, separated test environments and data, and credential protection. Require explicit authorization for destructive operations, new costs and production deployment. Docker, a custom broker and a custom sandbox are not mandatory dependencies. Infra prepares isolated environments when needed. Distinguish behavioral instructions and deterministic process checks from actually enforced security boundaries. Do not claim unsupported guarantees or proceed with operations for which required safeguards are unavailable. Reconcile old runtime-specific acceptance criteria with these approved outcomes, without silently waiving safety.

### PD-012 — Context and usage (approved 2026-12-13)

Use progressive disclosure, role-specific context, initial full review and subsequent delta review, durable checkpoints, conditional specialist selection, configurable project-level model selection and usage reporting when supplied by the harness. Unknown usage is not zero; do not fabricate telemetry. No provider-specific model or new paid service is required.

### PD-013 — Management CLI (approved 2026-12-13)

The CLI manages installation, initialization, migration, checks, diagnostics, upgrades, rollback and adapter addition. Command names are provisional. Workflows start in the harness; a custom model launcher is not mandatory.

### PD-014 — Per-project versions (approved 2026-12-13)

Projects independently pin framework versions. Updates are explicit and preserve user files and customizations. Keep integrity verification, ownership and rollback.

### PD-015 — Repository separation (approved 2026-12-13)

my-skills owns agents, skills, workflows, policies, schemas, scripts, adapters, templates, evals and CLI. ai-starter-kit owns the consumer template, project instructions, standards, architecture, ADRs, glossary, specs, project configuration, README and onboarding. Do not duplicate framework logic. Existing projects need not use the starter kit.

### PD-016 — Functional compatibility (approved 2026-12-13)

Preserve useful behavior required by the approved v2 spec, consolidate duplicated procedures, permit equivalent replacements and do not require internal implementation parity. Preserve the existing v1 path. Reconcile the 180 legacy obligations against the approved spec as regression evidence, not independent requirements. Explicitly identify removed/deferred user-facing behavior for maintainer approval; technical implementation details can be classified as superseded with rationale. Do not silently remove safety constraints.

## User journeys

- J1: As a maintainer of an existing Claude Code project, I can adopt v2 without losing project code, tests, epics, decisions, ADRs, glossary, instructions, MCP configuration or customizations; I can preview and undo framework-owned changes. Existing v1 sessions remain resumable through v1, not converted by inference.
- J2: As a developer creating a project, I can use ai-starter-kit and initialize a pinned framework version, configure project commands and execute a real development workflow.
- J3: As a developer changing harness, I can generate another adapter without rewriting canonical roles, project specs or state. Native Copilot execution is deferred under DA-008; generated profiles are not proof of compatibility.
- J4: As a maintainer, I can operate specification, feature, bug-fix, direct task, code-review, explicitly requested PR-feedback and resume workflows, inspect evidence, intervene when necessary and resume interrupted work.
- J5: As a maintainer, I can install, check, diagnose, upgrade and roll back a pinned version independently for each project.

## EARS requirements

All requirements below are MUST unless marked otherwise. P-xx is the original draft traceability group, not a separate requirement. The consolidated wording is subject to final G1 approval.

| ID | Origin | Requirement |
|---|---|---|
| REQ-001 | P-01 | The framework shall define exactly eight permanent roles according to PD-003. |
| REQ-002 | P-02 | The framework shall maintain canonical harness-independent role, skill, workflow and policy definitions. |
| REQ-003 | P-02 | When an adapter is generated, the framework shall derive its assets from canonical definitions. |
| REQ-004 | P-03 | When specification starts, the framework shall obtain independent Analyst and Architect assessments before exposing either assessment to the other. |
| REQ-005 | P-03 | When assessments conflict, the framework shall use bounded mediation, reusable questioning procedures (including grill-me) and traceable decisions. |
| REQ-006 | P-03 | When planning begins, the framework shall identify applicable rules, acceptance criteria, dependencies and scoped implementation slices. |
| REQ-007 | P-04 | The framework shall expose the seven workflows defined by PD-002 through supported harness entry points. |
| REQ-008 | P-04 | When a workflow starts, the Orchestrator shall select roles according to PD-003 and load relevant context only. |
| REQ-009 | P-04 | When specification runs, the framework shall produce a full or reduced specification following PD-005 without modifying product code. |
| REQ-010 | P-04 | When a specification is prepared, the framework shall express functional and applicable non-functional requirements in EARS and acceptance scenarios in Gherkin with stable traceability identifiers. |
| REQ-011 | P-04 | When specification status changes, the framework shall record the lifecycle state defined by PD-006 separately from interruption or blocker status. |
| REQ-012 | P-05 | If G1 approval is absent, then the framework shall block implementation, except when the explicit reduced-spec approval rule in PD-007 is satisfied. |
| REQ-013 | P-05 | If a material scope change or eligible mandatory-rule exception is proposed, then the framework shall require recorded human G2 approval before affected work proceeds. |
| REQ-014 | P-05 | If mandatory acceptance evidence is absent, failed or stale, or a critical finding remains open, then the framework shall block delivery unless an eligible exception has been explicitly approved under G2. |
| REQ-015 | P-05 | When a SHOULD rule is not satisfied, the framework shall record the justified deviation. |
| REQ-016 | P-05 | When a reviewer reports a finding, the reviewer shall identify the applicable requirement or rule, severity and evidence. |
| REQ-017 | P-05 | The framework shall treat MAY rules and optional improvement suggestions as non-blocking. |
| REQ-018 | P-06 | When an operation requires permissions or isolation, the framework shall use available harness and environment safeguards appropriate to that operation. |
| REQ-019 | P-06 | If a required safeguard is unavailable, then the framework shall block the affected operation and disclose the limitation. |
| REQ-020 | P-06 | When tests need mutable resources or data, the framework shall use resources separated from production. |
| REQ-021 | P-06 | The framework shall protect credentials from disclosure in prompts, artifacts and evidence. |
| REQ-022 | P-06 | If an operation is destructive, creates new costs or deploys to production, then the framework shall require explicit authorization; production deployment is outside v2 delivery scope. |
| REQ-023 | P-07 | The management CLI shall provide initialization, migration, integrity checks, diagnostics, upgrade, rollback and adapter addition. |
| REQ-024 | P-07 | When migration or upgrade is previewed, the CLI shall provide a no-write plan. |
| REQ-025 | P-07 | If a managed-file operation conflicts with unmanaged or unexpectedly edited content, then the CLI shall refuse destructive overwrite. |
| REQ-026 | P-08 | When a project resolves a version, the CLI shall record an immutable pin and verified integrity digest from an authorized origin. |
| REQ-027 | P-08 | The framework shall support independently pinned versions in different projects. |
| REQ-028 | P-08 | When a cached version is available and verified, the CLI shall support offline use and rollback. |
| REQ-029 | P-08 | When a new framework version becomes available, the CLI shall leave existing project pins unchanged until explicit upgrade. |
| REQ-030 | P-09 | When a new project uses ai-starter-kit, the template shall provide project artifacts and onboarding without duplicating framework logic. |
| REQ-031 | P-09 | When an existing project adopts v2, the framework shall support migration without requiring ai-starter-kit and preserve project code, tests, specs, decisions, instructions and customizations. |
| REQ-032 | P-10 | While a project uses v1, the framework shall preserve its existing plugin identifiers, commands and saved-run continuation path, subject to approved legacy maintenance. |
| REQ-033 | P-10 | When reconciling legacy obligations, the team shall classify each against approved v2 behavior, equivalent replacements, internal details or explicit deferred/removed user-facing behavior. |
| REQ-034 | P-11 | The framework shall provide controlled technical writing guidance (ASD-STE100 target). |
| REQ-035 | P-11 | Where model selection is available, the framework shall support project-level model configuration without requiring a specific paid provider. |
| REQ-036 | P-11 | Where usage metrics are available, the framework shall report them and distinguish unknown values from zero; the legacy report remains available. |
| REQ-037 | P-12 | When a supported workflow executes in Claude Code, the framework shall use native agent execution and validate its workflow gates. |
| REQ-038 | P-04 | When implementation is reviewed, an independent Reviewer shall establish a full-review baseline and review subsequent changes by delta. |
| REQ-039 | P-13 | When work is interrupted, the framework shall persist a checkpoint, revision, counters and outstanding work. |
| REQ-040 | P-13 | When a workflow resumes, the framework shall restore its checkpoint without requiring previous chat history. |
| REQ-041 | P-13 | When mediation, review correction, CI correction, optional polish or infrastructure rerun occurs, the framework shall enforce configured limits with PD-010 defaults. |
| REQ-042 | P-13 | If a mandatory blocker remains at the configured limit, then the framework shall record it, preserve the checkpoint and request human intervention. |
| REQ-043 | P-13 | When CI or acceptance evidence is recorded, the framework shall bind it to the tested revision and distinguish simulated from actual results. |
| REQ-044 | P-13 | When implementation is ready for delivery, the framework shall prepare a PR with requirements, tests and evidence. |
| REQ-045 | P-13 | If G3 acceptance or explicit merge authorization is absent, then the framework shall not merge the PR. |
| REQ-046 | P-06 | When project rules, specification or technical plan conflict, the framework shall apply the hierarchy in PD-008 and obtain authorized resolution where needed. |
| REQ-047 | P-12 | Where an adapter has not been validated natively, the framework shall disclose its unverified status and shall not claim native support. |
| REQ-048 | P-04 | When a bug is reported, the bugfix workflow shall investigate, reproduce where possible, correct and verify the defect. |
| REQ-049 | P-04 | When a standalone review is requested, the review workflow shall report findings without modifying product code. |
| REQ-050 | P-04 | When PR feedback is explicitly requested, the workflow shall triage comments against project rules before making scoped corrections. |

## Release boundary

Claude Code native operation, deterministic Linux/Windows CI, appropriate test isolation, compatible starter integration and reproducible evidence. Copilot native execution is deferred (DA-008). No custom broker, runtime, sandbox or Docker requirement; no Codex, production deployment, automatic merge, new paid service, mandatory signed tags or universal harness certification. Keep existing safety controls until reconciled and replaced where appropriate. No release authorization is implied.
