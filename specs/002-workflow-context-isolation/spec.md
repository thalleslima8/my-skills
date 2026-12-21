# Workflow Context Isolation and Operational Autonomy

Spec: 002-workflow-context-isolation
Kind: full
Status: Draft

## Context

A native active checkpoint currently applies the workflow guard to requests from all sessions in the project. The reported Babylog local startup request was refused by the shell allowlist. Source analysis confirms the global guard, not an independent two-session reproduction.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C7. Source edges: 20; related 02, 03, 04, 17, 18. Evidence sources: S17 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Enable ordinary, authorized, non-conflicting requests without stopping the active workflow; protect managed execution and shared resources across contexts.

## Scope

In: Trusted run/context membership; explicit authorized auxiliary operations and context switches; resource conflict handling and capability-aware fallback; session handoff and concurrency.

Out: Blanket program allowance; weakening managed roles or host permissions; general concurrent workflow scheduling; live Babylog startup or modification.

## Scope paths

- core/scripts/guard.py
- core/scripts/workflow.py
- core/schemas/session.json
- core/workflows/**
- adapters/**
- cli/**
- tests/v2/**
- tests/native/**
- docs/v2/**
- docs/security.md
- docs/troubleshooting.md

The plan shall justify each path against the approved requirements and shall not broaden them. `core/scripts/delivery.py`, `runtime.py` and `flowpolicy.py` are not changed unless the plan shows a need and the scope is amended.

## Requirements

- REQ-035 [MUST]: When an authenticated independent context requests an authorized non-conflicting operation during an active run, the system shall apply ordinary host and project authority without changing that run state.
- REQ-036 [MUST]: When a governed context attempts an operation outside role, phase, scope or delivery authority, the system shall retain the applicable restrictions irrespective of claimed intent or alternate tool.
- REQ-037 [MUST]: When an independent context attempts to mutate protected workflow resources, the system shall deny or require explicitly governed coordination.
- REQ-038 [MUST]: When the user switches an owning context to independent or auxiliary work, the system shall require an authenticated context transition and preserve the governing checkpoint and evidence.
- REQ-039 [MUST]: When an authorized bounded local operation is requested during a run, the system shall restrict its effects to the approved environment and resources and report the observed outcome.
- REQ-040 [MUST]: When a local operation may conflict with an active workflow or evidence environment, the system shall coordinate, isolate or refuse and require reconciliation for relevant drift.
- REQ-041 [MUST]: When execution identity is missing, spoofed, mismatched or unsupported, the system shall fail closed for protected or potentially conflicting operations and explain safe alternatives.
- REQ-042 [MUST]: When execution ownership changes during suspension, resume or takeover, the system shall authenticate the handoff and prevent competing owners or loss of protected pending work.
- REQ-043 [MUST]: When concurrent governed and auxiliary operations interact, the system shall enforce consistent ownership transitions and prevent conflicting writes and stale evidence.
- REQ-044 [MUST]: When context isolation is upgraded or rolled back, the system shall preserve mandatory managed-execution constraints, host authority and shared-resource protection.

## Business rules

- An authenticated execution context is not the same as project identity or model-declared intent.
- Ordinary host/project authority applies to independent work; shared resource protection still applies.
- Local commands may run scripts, change files/data, or use ports. Do not classify them as safe solely by executable name.
- Identity comes from the [minimum identity contract](../../docs/v2/workflow-lifecycle/spec.md): the owner session is bound by a typed command; contexts are `owner`, `foreign` or `unknown`.
- Protected resources of a run: the checkpoint and state directory, approved and draft specifications, review and evidence records, the run branch and its worktree files in the approved scope, Git operations that change history or publish (commit, push, merge), credential files, and the hook and policy files.
- A foreign context keeps the ordinary permissions of the harness for anything outside the protected resources. A foreign context does not receive the owner's role authority.
- Unknown identity or unsupported enforcement shall not promote access. Coordinate or isolate before allowing conflicting work.
- The parent checkpoint, review evidence, plan and counters shall not be reset to start a local service.
- Preserve existing restrictions for managed execution, including access to secrets, unauthorized writes, edits outside scope and delivery controls.

The initiative's approved invariants apply. This draft neither authorizes implementation nor changes any prior approved contract. During specification refinement, narrow the candidate scope paths to the justified implementation surface before approval. A later plan must not silently broaden approved scope.

## Acceptance

### AC-035 [MUST] (REQ-035)

Given a run active in session A and an authenticated independent session B
When B requests a permitted, non-conflicting local operation
Then apply ordinary host/project authorization, not workflow-wide shell restrictions; leave run A state and counters unchanged

### AC-036 [MUST] (REQ-036)

Given an orchestrator or correlated specialist executing a governed task
When it requests disallowed shell, write, merge, secret access or alternate tool actions
Then preserve current role/phase/scope gates regardless of session changes or claimed unrelated intent

### AC-037 [MUST] (REQ-037)

Given an independent session attempting to write workflow-owned code, approved baseline, state, evidence or branch
When evaluated
Then deny or require explicitly governed coordination; it must not act as a bypass for implementation or delivery

### AC-038 [MUST] (REQ-038)

Given the user requests unrelated work from a workflow-owning session
When switching to an authorized auxiliary/general context
Then preserve checkpoint, authorized scope and evidence; require authentic context binding and deny untrusted self-classification

### AC-039 [MUST] (REQ-039)

Given a bounded, authorized local startup/profile or equivalent controlled operation with an active run
When executed
Then restrict it to its approved environment/resources, detect conflicts and report actual startup state; no blanket docker/npm/func allowance

### AC-040 [MUST] (REQ-040)

Given local service startup, logs, stop, database/port/container collisions or generated file changes
When an operation could affect active work or validation
Then isolate, deny or coordinate explicitly; track relevant drift and revalidate on resume

### AC-041 [MUST] (REQ-041)

Given untrusted, missing, mismatched or spoofed context identity, or an unsupported harness
When protected resources or workflow controls may be affected
Then fail closed and provide capability-aware recovery; no silent permission expansion

### AC-042 [MUST] (REQ-042)

Given suspension, blocked checkpoint, resume in another session or takeover
When context and resource authority change
Then authenticate handoff, preserve history, protect pending work and reject competing run ownership

### AC-043 [MUST] (REQ-043)

Given simultaneous prompts, launches, auxiliary operations and state updates
When processed
Then enforce atomic context/ownership transitions and prevent conflicting writes or stale evidence; record actions and reasons with no secret exposure

### AC-044 [MUST] (REQ-044)

Given existing native guard, legacy commands and installed consumer projects
When upgrading or rolling back context isolation
Then preserve prior mandatory controls for managed execution, host permissions and approved worktree boundaries; test supported and unsupported harnesses separately

## Dependencies

D0; C3 identity contract; C5 capability discovery.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- None for approval. PD-C13 is approved (option C); PD-C07 and PD-C08 are delegated to the Architect for reversible detail (see the [decision register](../../docs/v2/workflow-lifecycle/decisions.md)).
- Plan question, not a blocker: the form of a declared local operation profile for AC-039 (project configuration and who runs it) needs a design in the plan and shall not introduce a general shell allowance.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
