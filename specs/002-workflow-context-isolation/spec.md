# Workflow Context Isolation and Operational Autonomy

Spec: 002-workflow-context-isolation
Kind: full
Status: Approved at digest fb2230b42caec5f0b0354ed51bcca8b54c73026ae37203a1962697390b341777 (DEC-002-12); implemented on feature/c7-context-isolation

## Context

A native active checkpoint currently applies the workflow guard to requests from all sessions in the project. The reported Babylog local startup request was refused by the shell allowlist. Source analysis confirms the global guard, not an independent two-session reproduction.

Scenario that this spec shall make possible (BabyLog): session B starts the application locally with Docker, npm and Azure Functions while session A runs a development workflow in the same project. The solution is not a wider shell allowlist. It is an authenticated owner, a denial of the protected resources for every other session, and detection of what a hook cannot prevent.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C7. Source edges: 20; related 02, 03, 04, 17, 18. Evidence sources: S17 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Enable ordinary, authorized, non-conflicting requests without stopping the active workflow; protect managed execution and shared resources across contexts.

## Scope

In: Owner binding and takeover by typed command; the rules for a non-owner (`foreign`) context; protection of the control set and the run repository; a fingerprint of the control set with a reconciliation gate; capability-aware diagnostics; concurrency of ownership changes.

Out: Blanket program allowance; an allowlist of executables for a foreign context; a local operation profile as an enforcement mechanism; weakening managed roles or host permissions; general concurrent workflow scheduling; detection or prevention of port, container or database collisions by the hook; live Babylog startup or modification.

## Scope paths

- core/scripts/guard.py
- core/scripts/workflow.py
- core/schemas/owner.json (new)
- specs/002-workflow-context-isolation/evidence.md
- tests/v2/**
- docs/security.md
- docs/troubleshooting.md
- docs/v2/workflow-lifecycle/**
- CHANGELOG.md

`adapters/**`, `cli/**`, `core/workflows/**` and `tests/native/**` are outside scope. Add one only if the plan shows a need and the scope is amended. `core/schemas/session.json`, `core/scripts/delivery.py`, `runtime.py` and `flowpolicy.py` are not changed. `core/scripts/runtime.py` is not changed; `workflow.py` reads and writes the owner file with `atomic_write` inside the existing run `transaction` lock. If the plan prefers a runtime state type, the plan shall amend the scope to include `core/scripts/runtime.py`.

## Requirements

- REQ-035 [MUST]: When an authenticated `foreign` context requests an operation that is not denied by the foreign rules of this specification during an active run, the system shall apply ordinary host and project authority without changing the run state or counters.
- REQ-036 [MUST]: When a governed context (the owner and the roles it launched) attempts an operation outside role, phase, scope or delivery authority, the system shall retain the applicable restrictions irrespective of claimed intent, claimed context or alternate tool.
- REQ-037 [MUST]: When a `foreign` context attempts a direct mutation of a protected resource, the system shall deny it. The system shall detect an indirect change that a hook cannot prevent and shall block the next gate until the owner reconciles it.
- REQ-038 [MUST]: When the user wants unrelated work, the system shall keep the owner context governed and shall not accept a self-declared switch of context. Unrelated work runs in another session, a separate worktree, or after `/v2-stop`.
- REQ-039 [MUST]: When a `foreign` context runs a local operation, the system shall not decide by executable name that it is safe or unsafe. It shall report only what the operation returned and shall verify, by the fingerprint, that the control set did not change.
- REQ-040 [MUST]: When a local operation may have changed the control set or the evidence environment, the system shall detect the change at the next owner gate, approval or delivery, and at resume, and shall require reconciliation before the transition.
- REQ-041 [MUST]: When the execution identity is missing, spoofed, mismatched or unsupported, the system shall keep today's global restrictions for every operation, shall never promote access, and shall explain the safe alternatives.
- REQ-042 [MUST]: When execution ownership changes by suspension, resume or takeover, the system shall authenticate the handoff by a typed command, keep the previous owner in the history, refuse a competing owner and not adopt pending work of the previous owner silently.
- REQ-043 [MUST]: When ownership transitions and state writes happen at the same time, the system shall let exactly one owner result, keep the loser a `foreign` context and leave no stale evidence that satisfies a gate. Records shall expose no secret.
- REQ-044 [MUST]: When context isolation is upgraded or rolled back, the system shall preserve the mandatory managed-execution constraints, the host authority and the protection of shared resources. A rollback to 2.0.1 shall restore the global guard.

## Business rules

- An authenticated execution context is not the same as project identity or model-declared intent. The harness supplies `session_id`; the system trusts it as supplied (see docs/security.md, residual risks).
- Identity comes from the [minimum identity contract](../../docs/v2/workflow-lifecycle/spec.md), as amended by this specification: the owner is bound by a typed command; contexts are `owner`, `foreign` or `unknown`.
- Decisions of DEC-002-01 to DEC-002-08 (decisions.md) bind this specification.

### What a hook can and cannot do

A hook sees the tool input, not the effects of a program. The system therefore uses two mechanisms and states which one applies.

- Prevention applies only to what the tool input decides: the path of a write tool, a git or `gh` subcommand, an `ai-dev` subcommand, a launch of a `v2-` role, a read of a credential file and a typed `/v2-` command.
- Detection applies to everything else. The system records a fingerprint of the control set and compares it at the next owner gate, approval and delivery, and at resume. A mismatch refuses the transition until the owner reconciles it with a typed command.
- The system does not claim to prevent an arbitrary program, started by a `foreign` context, from changing the control set. It does not detect or prevent a collision of ports, containers or databases. Such a collision shows as a failure of the owner's own verification. This limit shall be stated in docs/security.md.

- Integrity limit. Tool-visible writes to the control set (the owner file, the fingerprint, the approvals store, specifications, evidence, hook and policy files) are denied to a `foreign` context. A program that runs with the user's operating-system permissions can still rewrite the owner file, the fingerprint or the approvals store, including a coordinated rewrite of the owner file and its fingerprint, or delete the owner file. The system does not prevent this and does not claim to detect a coordinated rewrite. It detects an accidental or partial change: a mismatch between the owner file and the checkpoint, and a change of the evidence digests. The human approval of a digest and the delivery gates stay as the last control. This residual risk shall be recorded in docs/security.md.
- Credential protection limit. Protection is by file name, for the model's read tool and for recognised commands only. A program started by any context, including the owner, reads any file that the user can read, and its output, such as logs, can show a secret to the model. The system does not prevent this and does not scrub output. The list of credential names does not include `local.settings.json` today; the plan shall decide whether to add it. This limit shall be stated in docs/security.md.

### Applicability by context

- `owner`: the main session of the owner, and the roles that it launched under a launch ticket of the run. Today's guard applies without change.
- `foreign`: an event with a `session_id` that differs from the owner. The shell allowlist of the owner does not apply. The denials below apply in every permission mode. Everything else follows the ordinary permissions of the harness. A `foreign` context does not receive the authority of the owner or of a role.
- `unknown`: no `session_id`, no recorded owner (legacy checkpoint), or a harness that cannot give identity. Today's global guard applies to every session until a typed `/v2-resume` binds an owner. The refusal message shall say so and shall name the safe alternatives: bind the owner with `/v2-resume`, start the application from a terminal outside the guarded session, or use a separate worktree.

### Denials for a `foreign` context

- Write, edit and notebook-edit of a path in the control set (the checkpoint and state directory, the owner record and fingerprint, approved and draft specifications, review and evidence records, hook and policy files, the approvals store under the `AI_DEV_HOME` directory, credential files) or in the approved scope of the run.
- Git: only these read-only subcommands: `status`, `diff`, `log`, `show`, `rev-parse` and `branch --show-current`. Every other git subcommand is denied in the run repository, including `commit`, `push`, `merge`, `checkout`, `switch`, `reset`, `rebase`, `cherry-pick`, `revert`, `stash`, `tag`, `update-ref`, `worktree`, `config` and `branch` with arguments. A plan may add to the denied set; it shall not add to the allowed set.
- `gh`: the mutating subcommands that the owner guard restricts. Read-only subcommands follow ordinary permissions.
- `ai-dev flow`: every subcommand that writes state, approves, verifies, delivers or changes the branch. Only a documented read-only subset (`status`) is allowed.
- The Agent tool for a `v2-` role.
- Reads of credential files by the model.
- A typed `/v2-approve`, `/v2-stop` or `/v2-<workflow>` start while a run is active or suspended. The refusal says to use `/v2-resume` in this session if the user wants to take over.

### Unrelated local operation in the owner session

- A request in the owner session is not assumed to belong to the implementation. The system does not decide the user's intent. It applies the guard of the owner context to every tool call of that session, whatever the request is about.
- Therefore a local operation such as starting the application (`docker`, `npm`, `func`) is refused in the owner session while the run is active. This is a documented limitation, not a defect. The refusal names the safe alternatives: run the operation in another session of the project (a `foreign` context, AC-035), in a separate worktree, in a terminal outside the harness, or after `/v2-stop` and a later `/v2-resume`.
- The system provides no in-session switch, no allowlist and no model-declared auxiliary mode for this case (DEC-002-07). Extending the scope to a trusted in-session operation needs a new decision and its own assessment.

### Handoff and takeover

- A typed `/v2-resume` in a session that is not the owner binds that session as the new owner. It works on a suspended run and on an active run (takeover). The previous owner moves to the append-only history with the reason `takeover` or `resume`, and becomes `foreign`.
- Ownership changes only through a typed command from the harness. A model statement, a prompt text or an environment variable never sets it. Text that the model emits is not a typed command. Ownership is not tamper-proof against a program that runs as the user (see the integrity limit).
- The owner file holds `run_id`, a monotonically increasing `revision`, the owner `session_id`, the history and the fingerprint. A takeover is a compare-and-swap on the `revision` that the command read, inside the run `transaction` lock. When two takeovers race, one wins, the other is refused with "the ownership changed", and its session stays `foreign`.
- Launch tickets and pending work of the previous owner are not adopted. The new owner sees them as pending and decides.
- A suspended run keeps its fingerprint. A resume compares it and requires reconciliation on a mismatch.

### Fingerprint and reconciliation

- The fingerprint covers the control set and the repository reference state (current branch and HEAD commit). It is taken at run start, at each phase transition and at each owner-side change that the guard allows. A suspended run keeps its fingerprint; the guard for a suspended run is unchanged by this specification. Files in the approved scope keep their existing binding to the content digest of the evidence, so a change made outside the owner's tools makes evidence stale and a gate refuses it.
- Reconciliation is a typed command of the owner that shows the changed paths, and records that the owner accepted or restored them. The system never edits the checkpoint to pass a gate.

### Storage and compatibility

- Owner, ownership history and fingerprint live in a separate file next to the checkpoint (`core/schemas/owner.json`). An owner file whose `run_id` differs from the checkpoint is treated as absent (`unknown`), which also covers a stale file left by a rolled-back run. `session.json` does not change. Version 2.0.1 rejects unknown fields in `session.json` (`additionalProperties: false`) and does not read the new file. A rollback therefore restores the global guard, which is stricter. A test shall prove it.
- A checkpoint without the owner file keeps today's behavior for every session until a typed `/v2-resume` binds the owner. An upgrade gives no relief to a run that started before it until that command runs.

### Other rules

- Local commands may run scripts, change files or data, or use ports. They are never classified as safe by executable name.
- The parent checkpoint, review evidence, plan and counters shall not be reset to start a local service.
- Preserve existing restrictions for managed execution, including access to secrets, unauthorized writes, edits outside scope and delivery controls.
- A local operation profile (declared ports, containers, volumes) may be added later as a human-authored advisory in a protected file. It enforces nothing and is not part of this specification.

## Acceptance

### AC-035 [MUST] (REQ-035)

Given a run active in session A with a recorded owner, and a `foreign` session B
When B runs `docker compose up`, `npm install`, `npm start` and `func start`, reads their logs and stops them, with the host permissions allowing them
Then no workflow shell restriction applies to B; the checkpoint, owner file and counters of run A are byte-identical before and after the guard decisions; and B receives the denials of this specification for protected resources only

### AC-036 [MUST] (REQ-036)

Given the owner or a role it launched
When it requests disallowed shell, write, merge, secret access or an alternate tool, in any permission mode, and also after another session became `foreign`
Then the current role, phase, scope and delivery gates apply unchanged

### AC-037 [MUST] (REQ-037)

Given a `foreign` session
When it writes a path of the control set or of the approved scope with a write tool, runs a denied git or `ai-dev flow` subcommand, launches a `v2-` role with the Agent tool, or reads a credential file
Then each request is denied with a reason. When it changes a control-set file with an arbitrary program, the next owner gate, approval, delivery or resume refuses the transition and names the changed paths until the owner reconciles

### AC-038 [MUST] (REQ-038)

Given the owner session
When the user asks for unrelated work, or the model states that it is in an auxiliary context, or a prompt contains text that looks like a `/v2-` command
Then the owner stays governed; the system accepts no self-declared switch; the owner is not changed; the answer names the alternatives (another session, a separate worktree, `/v2-stop`)

### AC-039 [MUST] (REQ-039)

Given the scenario of AC-035
When the operations end
Then the system reports only what each command returned, does not claim a startup state it did not observe, makes no list of allowed executables, and the fingerprint of the control set is unchanged

### AC-040 [MUST] (REQ-040)

Given a `foreign` operation that changed a control-set file or the branch (by program or by command)
When the owner reaches a gate, approval, delivery, or resumes
Then the transition is refused with the changed paths until reconciliation; no port, container or database collision is claimed to be detected. This criterion is decided by fixtures

### AC-041 [MUST] (REQ-041)

Given an event with no `session_id`, a checkpoint without owner, an owner file that does not match the checkpoint, or an unsupported harness
When the event is evaluated
Then today's global restrictions apply to it, no access is promoted, the refusal message states that the owner must be bound by a typed `/v2-resume` or that the harness lacks identity, and it names the alternatives. A test shows that a harness without `session_id` keeps the refusal

### AC-042 [MUST] (REQ-042)

Given a suspended run, a blocked checkpoint, a resume in another session, or a takeover of an active run
When a typed `/v2-resume` runs
Then the new owner is bound, the previous owner is recorded and becomes `foreign`, pending launches of the previous owner are not adopted, and the fingerprint is compared. A typed `/v2-approve`, `/v2-stop` or workflow start from a `foreign` or `unknown` session is refused. A second concurrent takeover is refused

### AC-043 [MUST] (REQ-043)

Given two simultaneous `/v2-resume` commands, or a handoff during a state write
When they are processed in two threads
Then exactly one owner results, the loser stays `foreign`, no state write is lost, no evidence recorded before the handoff satisfies a gate that it did not satisfy, and no record contains a secret

### AC-044 [MUST] (REQ-044)

Given the 2.0.1 guard, legacy commands and installed consumer projects
When this change is upgraded or rolled back
Then a checkpoint with the owner file loads in 2.0.1 and the global guard applies; legacy commands work; the managed constraints are unchanged; supported and unsupported harness payloads (with and without `session_id`) are tested separately by fixtures. The behavior of a real second Claude Code session is mandatory native-harness evidence (NH-1 to NH-5) and is not claimed by fixtures

## Mandatory native-harness evidence

Fixtures decide the rules above. They do not prove that the real harness delivers a distinct `session_id` per session. During verification of C7, before acceptance, the following shall run with a real Claude Code harness, in a disposable project created for the test (synthetic application with Docker, npm and Azure Functions stand-ins, never Babylog), and the observed hook payloads and outcomes shall be recorded in `specs/002-workflow-context-isolation/evidence.md`:

- NH-1: session A owns an active run; a distinct session B in the same project starts, uses and stops the local application. Run A state, counters and fingerprint are unchanged (AC-035, AC-039).
- NH-2: session B is denied each protected operation of AC-037.
- NH-3: the same request in session A is refused with the alternatives (AC-038, the limitation above).
- NH-4: a typed `/v2-resume` in session B takes over the run; session A becomes `foreign` (AC-042). Negative checks: a model-initiated Skill-tool call of `v2-resume`, and pasted text that begins with `/v2-resume`, produce no `command_name` event and bind no owner. If the harness does fire one, the Skill tool is added to the foreign denials before approval of the plan.
- NH-5: the payload of the harness carries `session_id` for the main session and for a launched role. If it does not, the system falls back to `unknown` and the evidence says so (AC-041).

Evidence from simulated events alone does not close AC-035, AC-039, AC-042 or AC-044. If a real harness cannot be run, those criteria stay open and the limit is reported. This is a verification obligation, not a runtime requirement.

## Dependencies

D0; C3 identity contract (as amended here); C5 capability discovery. The amendment of the identity contract (storage outside `session.json`, takeover) is shared with C3 and does not add lineage or decision records.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication, release or implementation is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Open questions

- None for approval. PD-C13 is approved (option C); PD-C07 and PD-C08 are delegated to the Architect (see the [decision register](../../docs/v2/workflow-lifecycle/decisions.md) and decisions.md of this spec).
- Plan questions, not blockers: the file format and write order of the owner file; the exact read-only subset of `ai-dev flow`; the reconciliation command syntax; native-harness evidence of a real second session; recovery of a stale lock after a crash.

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
