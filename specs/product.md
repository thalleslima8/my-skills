# Product requirements

Status: draft baseline. MUST denotes a release requirement; SHOULD denotes a desirable property, not an automatic blocker. IDs are stable.

## Goal

A reusable, harness-independent AI-assisted software engineering framework that preserves the useful v1 process while separating roles, procedures, orchestration and tooling. The first supported native harness is Claude Code. The companion starter kit is a consumer template, not a second framework.

## Approved product decisions

### PD-001 — Hybrid framework (approved by maintainer, 2026-12-13)

my-skills owns canonical roles, skills, workflows, deterministic quality gates, checkpoints, artifact validation, installation and versioning. The harness owns model execution, agent sessions, native tools and execution permissions. A custom broker, sandbox or agent execution platform is not a product requirement. Existing runtime components may be reused when they serve the approved product requirements.

The framework must disclose harness limitations, distinguish process checks from security enforcement, and refuse to claim guarantees it cannot demonstrate. Do not silently weaken existing safety controls or enable unsafe execution. The exact required permission and isolation outcomes will be refined separately.

This decision supersedes the draft assumption that a custom controlled runtime is mandatory. Conflicting draft architecture, acceptance and historical delivery criteria require reconciliation before implementation resumes; no other scope change is approved here.

## User journeys

- J1: As a maintainer of an existing Claude Code project, I can adopt v2 without losing project code, tests, epics, decisions, ADRs, glossary, instructions, MCP configuration or customizations; I can preview and undo framework-owned changes. Existing v1 sessions remain resumable through v1, not converted by inference.
- J2: As a developer creating a project, I can use ai-starter-kit and initialize a pinned framework version, configure project commands and execute a real development workflow.
- J3: As a developer changing harness, I can generate another adapter without rewriting canonical roles, project specs or state. Native Copilot execution is deferred under DA-008; generated profiles are not proof of compatibility.
- J4: As a maintainer, I can operate feature, bug-fix, direct task, code-review and explicitly requested PR-feedback workflows, inspect evidence, intervene when necessary and resume interrupted work.
- J5: As a maintainer, I can install, check, diagnose, upgrade and roll back a pinned version independently for each project.

## Functional requirements

| ID | Requirement |
|---|---|
| P-01 | The framework MUST expose exactly eight permanent roles: Orchestrator, Analyst, Architect, Developer, Tester, Infra, Security, Reviewer. Planning is an Architect competency, not a ninth role. |
| P-02 | The core MUST be canonical and harness-independent; reusable procedures MUST not be duplicated manually across adapters. |
| P-03 | The framework MUST support independent analysis and architecture, bounded mediation/counterargument, grill-me, traceable DA-### decisions, rule register, acceptance criteria, dependency-aware planning and scoped slices before implementation. |
| P-04 | Workflows MUST support the five compositions in J4, scoped context, independent full/delta reviews, test triage, checkpoint and resume without requiring old chat history. |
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
