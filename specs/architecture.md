# Design constraints

Status: draft consolidation; existing accepted decisions remain in docs/v2/decisions.md.

Adapters depend on core, never the inverse. Orchestrator selects a workflow; workflow selects role/stage and skills; trusted runtime validates structured handoffs and controls side effects. Agents reason; deterministic scripts enforce checks; schemas define records; policies define authority. Project-specific rules and epics remain in the consumer repository.

| Role | Responsibility / mutation boundary |
|---|---|
| Orchestrator | Route, order, checkpoint and report; metadata only; no self-approval |
| Analyst | Requirements, scope, acceptance; analysis artifacts only |
| Architect | Options, dependencies, architecture, slices; planning artifacts only |
| Developer | Scoped implementation and checks |
| Tester | Independent isolated acceptance/regression tests and evidence |
| Infra | Approved infrastructure paths; no deployment by default |
| Security | Defensive assessment and findings |
| Reviewer | Independent full/delta findings; no product edits |

A-01: Core includes agents, skills/extensions, workflows, policies, schemas, scripts, templates as needed and a versioned manifest. Adapters render deterministic assets. Skills use progressive disclosure and retain provenance/licenses.
A-02: Persist schema-validated state and checkpoints atomically; bind evidence to revision. Resume and bounded retry counters survive process restarts.
A-03: Use .ai-dev/config.json for structured executable argv, explicit undefined commands, and .ai-dev/lock.json for resolved pins. Project configuration cannot relax core policy. Generated assets are views, not competing sources.
A-04: Keep the v1 path intact and v2 opt-in. Migration, upgrade and rollback must respect ownership, integrity, conflicts and backups; never overwrite unmanaged changes.
A-05: Native execution uses the trusted host/broker and scoped isolated runner. Prompt instructions alone are not enforcement. Human approvals are externally authenticated and scoped according to DA-014. No credentials or raw transcripts in evidence.
A-06: Python/JSON, existing runtime and CLI, Docker runner and current adapter approach are the accepted implementation starting point. No redesign unless a traced requirement cannot be satisfied safely. Docker absence blocks only operations requiring it; disclose validated platform boundaries.
A-07: Ordinary reversible internal choices (file layout, data structure, refactoring, safe read/edit implementation) are delegated, recorded only when consequential, and tested. Material change to supported behavior, security or scope is not delegated.
A-08: Existing 64,000-byte broker edit restriction (DA-029) is not accepted. Proposed disposition: implement a bounded digest-bound scoped edit mechanism supporting representative larger source files without broadening authority; otherwise present one explicit product limitation for maintainer decision. No universal arbitrary-size edit guarantee is implied. This is a proposed resolution, not a maintainer approval.
