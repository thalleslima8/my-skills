# Product requirements

Status: draft baseline. MUST denotes a release requirement; SHOULD denotes a desirable property, not an automatic blocker. IDs are stable.

## Goal

A reusable, harness-independent AI-assisted software engineering framework that preserves the useful v1 process while separating roles, procedures, orchestration and tooling. The first supported native harness is Claude Code. The companion starter kit is a consumer template, not a second framework.

## Approved product decisions

### PD-001 — Hybrid framework (approved by maintainer, 2026-12-13)

my-skills owns canonical roles, skills, workflows, deterministic quality gates, checkpoints, artifact validation, installation and versioning. The harness owns model execution, agent sessions, native tools and execution permissions. A custom broker, sandbox or agent execution platform is not a product requirement. Existing runtime components may be reused when they serve the approved product requirements.

The framework must disclose harness limitations, distinguish process checks from security enforcement, and refuse to claim guarantees it cannot demonstrate. Do not silently weaken existing safety controls or enable unsafe execution. The exact required permission and isolation outcomes will be refined separately.

This decision supersedes the draft assumption that a custom controlled runtime is mandatory. Conflicting draft architecture, acceptance and historical delivery criteria require reconciliation before implementation resumes; no other scope change is approved here.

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

Specification: understand the need, refine requirements, mediate conflicts, define acceptance and obtain human approval of the spec. Implementation: plan, implement scoped slices, test, independently review against the approved spec and deliver a PR. A reduced spec is sufficient for simple tasks; its exact minimum content and approval mechanics are to be refined. A material spec change requires human approval. Reversible implementation decisions remain delegated. Optional improvements do not become release blockers merely because a reviewer suggests them.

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

## User journeys

- J1: As a maintainer of an existing Claude Code project, I can adopt v2 without losing project code, tests, epics, decisions, ADRs, glossary, instructions, MCP configuration or customizations; I can preview and undo framework-owned changes. Existing v1 sessions remain resumable through v1, not converted by inference.
- J2: As a developer creating a project, I can use ai-starter-kit and initialize a pinned framework version, configure project commands and execute a real development workflow.
- J3: As a developer changing harness, I can generate another adapter without rewriting canonical roles, project specs or state. Native Copilot execution is deferred under DA-008; generated profiles are not proof of compatibility.
- J4: As a maintainer, I can operate specification, feature, bug-fix, direct task, code-review, explicitly requested PR-feedback and resume workflows, inspect evidence, intervene when necessary and resume interrupted work.
- J5: As a maintainer, I can install, check, diagnose, upgrade and roll back a pinned version independently for each project.

## Functional requirements

| ID | Requirement |
|---|---|
| P-01 | The framework MUST expose exactly eight permanent roles: Orchestrator, Analyst, Architect, Developer, Tester, Infra, Security, Reviewer. Planning is an Architect competency, not a ninth role. |
| P-02 | The core MUST be canonical and harness-independent; reusable procedures MUST not be duplicated manually across adapters. |
| P-03 | The framework MUST support independent analysis and architecture, bounded mediation/counterargument, grill-me, traceable DA-### decisions, rule register, acceptance criteria, dependency-aware planning and scoped slices before implementation. |
| P-04 | Workflows MUST support the seven workflows in PD-002, scoped context, independent full/delta reviews, test triage, checkpoint and resume without requiring old chat history. |
| P-05 | A failed or absent MUST criterion, stale evidence or open critical finding MUST block delivery. Only authenticated human approval of the specific exception may waive an eligible MUST; consensus cannot. |
| P-06 | The framework MUST define role and stage boundaries, validate workflow gates deterministically and use available harness permission and isolation mechanisms. Unsupported security guarantees MUST be disclosed; operations requiring unavailable safeguards MUST be blocked. Exact security acceptance criteria remain under refinement. |
| P-07 | CLI MUST support init, migrate, check, doctor, upgrade, rollback and adapter add, with no-write previews for migration and upgrade, conflict refusal and preservation of unmanaged files. |
| P-08 | Each project MUST resolve an immutable version and integrity digest; acquisition MUST verify authorized origin and pin; cached use and rollback MUST work offline. Different projects MUST coexist at different versions. |
| P-09 | Starter kit MUST support J1 and J2 with compatible pinned revisions and no duplicated framework logic. |
| P-10 | v1 plugin identifiers, commands, installs and saved runs MUST remain usable on the opt-in migration path; approved narrow maintenance is allowed under the existing lock procedure. Legacy obligations MUST be traced to equivalent behavior or an explicitly approved disposition, not necessarily copied verbatim. |
| P-11 | Technical prose MUST follow the existing controlled-writing convention (ASD-STE100 target); usage reporting MUST distinguish unknown from zero and preserve legacy report availability. |
| P-12 | Claude Code MUST execute real end-to-end workflows using native agent execution and framework workflow checks; simulation alone cannot satisfy native acceptance. |
| P-13 | Delivery MUST produce evidence tied to the exact revision, bounded correction/review/CI loops, clear blockers and a draft PR; no automatic merge. |

## Release boundary

Required: Claude Code native operation, Windows/Linux deterministic CI, appropriate test isolation with disclosed harness and platform limits, starter integration, compatibility and reproducible evidence. No Codex, paid subscription or new service requirement, production deployment, automatic merge, native Copilot claim, universal harness certification, or general-purpose sandbox/platform product. Signed tags are optional under DA-012; do not introduce them as a mandatory new feature. Technical enhancements that do not satisfy an existing requirement belong in a future backlog. Preserve security constraints rather than weakening them to fit the deadline.
