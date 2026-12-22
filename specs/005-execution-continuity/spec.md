# Execution Continuity and Evidence Provenance

Spec: 005-execution-continuity
Kind: full
Status: Draft

## Context

A single mutable checkpoint can be replaced when terminal; feature resumption checks Git history but has no explicit pinned governing digest. Restarting changes the diff comparison basis. The reported asynchronous decision delivery issue needs reproduction.

Initiative: [docs/v2/workflow-lifecycle/spec.md](../../docs/v2/workflow-lifecycle/spec.md). Epic C3. Source edges: 03, 04, 05, 15, 18. Evidence sources: S1, S3–S5, S10 in [discovery assessment](../../docs/v2/workflow-lifecycle/discovery.md). No independent runtime reproduction or review approval is claimed.

## Objectives

Preserve run identity, prior work, decisions and trustworthy evidence across suspension, restart, drift and asynchronous human decisions.

## Scope

In: A pinned governing baseline with a drift gate that does not need an owner file; durable lineage and a crash-safe archive of terminal checkpoints; evidence provenance with dependency invalidation; read-only classification and explicit adoption of prior work; an append-only register of human decisions with separate states; the completion gate, the freeze and the checkpoints that use the register.

Out: Amendment transitions (C4). Severity, authority and responsibility rules for a decision (C2); this epic only carries the neutral classes urgent, deferrable and irrelevant. Pending acceptance obligations (C6-B); this epic carries references only. Protection or signing of the sidecar files (C5). General multi-run scheduling. A broad messaging permission. Automatic deletion, commit or stash of prior work. Automatic pruning of archives. A change to `session.json`, `owner.json`, the review ledger or the approvals store.

## Scope paths

- core/scripts/workflow.py
- core/scripts/guard.py
- core/scripts/continuity.py (new)
- core/scripts/decisions.py (new)
- core/schemas/baseline.json (new)
- core/schemas/lineage.json (new)
- core/schemas/archive.json (new)
- core/schemas/evidence.json (new)
- core/schemas/decisions.json (new)
- core/skills/checkpoint-run/**
- core/skills/mediate-decisions/**
- adapters/render.py
- adapters/claude_delivery.py
- cli/ai_dev.py
- tests/v2/**
- tests/native/**
- docs/security.md
- docs/troubleshooting.md
- docs/v2/workflow-lifecycle/**
- CHANGELOG.md
- specs/005-execution-continuity/**

`runtime.py`, `specs.py`, `review.py`, `delivery.py`, `flowpolicy.py`, `engine.py` and `core/workflows/**` are not in scope. The new code reads `specs.baseline_digest` and `review.closure` and changes neither. A change of `delivery.py` is allowed only if the plan proves that the ticket model needs one field, and then returns to this specification for an amendment. A plan that needs another path returns to the specification. Generated provider files are not edited; the plan regenerates them through the adapters.

## Requirements

- REQ-008 [MUST]: When a governed operation or a resume meets a governing baseline that differs from the pinned one, the system shall block the affected progress until an authorized reconciliation, with or without an owner file, and also when the changed specification was approved separately.
- REQ-009 [MUST]: When a run becomes terminal or is replaced, the system shall archive its final checkpoint and record its lineage exactly once, before the successor checkpoint is written, or refuse with the archive left intact.
- REQ-010 [MUST]: When prior work is considered for adoption, the system shall classify each changed path as reusable, impacted, pending or unrelated from recorded data only, shall treat missing data as pending, and shall not write a product file or promote evidence.
- REQ-015 [MUST]: When a criterion, a requirement or a dependency of recorded evidence changes, the system shall mark the dependent evidence stale and shall reuse other evidence only when its archive manifest, its dependency digests and its closure are verified.
- REQ-019 [MUST]: When a human decision is attributed to the human by a typed command or by the capture of a prompt of the main session, the system shall record it once in the decision register, with its governing baseline digest, its classification and a bounded excerpt, and shall track receipt, delivery, acknowledgement, application and supersession as separate states.
- REQ-020 [MUST]: When a report or a task is submitted for completion while a mandatory decision that applies to it is pending, the system shall refuse the completion until a typed disposition or an applied decision exists, and shall record a decision that arrives after closure as late without changing the closed run.
- REQ-021 [MUST]: When a decision is urgent, the system shall deny the affected writes of the affected role at its next tool call, shall mark the work after the receipt as unverified evidence, and shall report the interruption of a running tool as unsupported.
- REQ-022 [MUST]: When a decision is deferrable, the system shall deliver the current relevant decision at the next launch brief, handback or stop gate, and shall use a sequential follow-up invocation where the adapter has no checkpoint.
- REQ-024 [MUST]: When a duplicate, stale, superseded, misrouted or undeliverable decision event arrives, the system shall keep the history, refuse an illegal state transition with a recorded reason, and shall not record an acknowledgement or a delivery that no verified event shows.

## Business rules

- Run identity and ownership follow the [minimum identity contract](../../docs/v2/workflow-lifecycle/spec.md) and the owner file of C7. This epic reads them and writes none of their fields. The review ledger of C1 and its closure are read, not changed.
- Persistence. `session.json` is a closed schema and gets no field. New data lives in versioned sidecar files in `.ai-dev-state/`: `baseline.json`, `lineage.json`, `archive/<key>/`, `evidence.json` and `decisions.json`. All of them are written by the engine, under the run lock, with the atomic write that exists. They are not signed. A program that runs as the user can rewrite them; this is the limit of RR-002-1 and RR-004-1, and C5 decides it for all of them. They are local and ignored by Git.
- Privacy. No prompt text or transcript is archived. A decision record holds the digest of the text and an excerpt of at most 1000 characters after the redaction of secrets. Nothing is deleted automatically. Removing an archive is a typed human action that is not part of this epic.
- Pinned baseline. `baseline.json` is written when a run with a specification starts. It holds the specification digest, the approval record id, a digest for each requirement and criterion, the brief and policy digests of the run, the original `base_revision` and the list of reconciliations with the old and the new digest. The drift gate in `require_clean` reads it, so every gate that already calls it is covered. It does not depend on `owner.json`. A run without the file is pinned when it is next used and is marked `pinned_late`; its older evidence is unknown. `/v2-resume reconcile` is the only reconciliation. It records the digests and marks the dependent evidence stale. No second reconcile command is added.
- Lineage and archive. The archive key is the run id with the digest of the final checkpoint. The order is fixed, under the run lock: copy to a temporary folder with a manifest of file digests; rename it; append the lineage entry; write the successor checkpoint last. A repeated archive of one key checks equality and changes nothing. The same key with different content is refused. `start`, `resume` and `status` complete a missing step of an earlier crash. A checkpoint of an earlier release that has no archive is archived on its first replacement; a gap that cannot be filled is recorded as `gap` and never blocks a start.
- Adoption. Classification is read-only. A path is unrelated when it is outside the scope paths. It is reusable when its digest and the digests of the criteria that map to it are unchanged since the archived verification or review. It is impacted when a mapped criterion changed. It is pending when no mapping or no archived record exists. Adoption is a typed command of the owner session. It sets the successor `base_revision` to the original base, so the diff basis does not move to HEAD. It writes no product file and promotes no evidence.
- Evidence. A record holds the producing ticket, the digests of the criteria and paths that it depends on and a status valid, stale or unknown. The meaning of a criterion is its text digest, so a changed text with an unchanged ID is stale. Unknown provenance stays unknown.
- Decision register. `decisions.json` is an append-only event log. An answer is attributed to the human only by a typed command, or by the capture of a prompt of the main session; text of a subagent and a model statement never count. Events: received, bound, delivered, acknowledged, applied, superseded, rejected, undeliverable and late. The record id is the digest of the session, the prompt and the text, so a duplicate does nothing. Transitions only go forward, and an illegal one is refused and recorded. `delivered` is set only by the engine at a launch brief, a handback or a stop gate that carries the id. `acknowledged` is set only from a report block of the bound ticket that names the id and its digest. `applied` needs a later accepted evidence record. A captured prompt may bind or restrict (freeze, hold completion). A waiver, or a disposition of irrelevant for a mandatory decision, needs a typed command, which extends `/v2-approve` and adds no command. The human sets urgent, deferrable or irrelevant; an unset class is mandatory and deferrable.
- Capabilities. The enforceable boundaries today are the next `PreToolUse` call of the affected role, the handback and the stop gate, and the launch brief. The interruption of a running tool, a push of text to a subagent that makes no tool call, and an acknowledgement without the agent are unsupported. A capability that no probe confirmed is unsupported and is shown in `status`. `SendMessage` stays denied and no polling is added. Injection through `PostToolUse` stays off until a native probe passes.
- Order. Receipt, a handback acceptance and the completion gate run under the run lock in that order. The decision register and the archive take no new lock, so the lock order stays the run lock and then the approvals lock.
- Compatibility. A run without the sidecars resumes as today, with the gap shown in `status`. Release 2.0.1 ignores the sidecars. Its `start()` replaces a terminal checkpoint without an archive, and the next release records a gap. The user must finish or stop a run with a pending decision before a rollback, because 2.0.1 does not read the register.

The initiative's approved invariants apply. This draft authorizes no implementation. The resolutions of PD-C07 and PD-C10 below become binding when the maintainer approves this exact digest. A later plan must not silently broaden approved scope.

## Resolutions of PD-C07 and PD-C10 (proposed by the Architect, binding at approval of this digest)

- PD-C07: sidecars, no change of `session.json`; the archive key and order above; keep every archive locally and never delete one automatically; store a bounded excerpt and a digest of an answer and no transcript; resume a run that has no sidecars as a legacy run with a visible gap. Technical details (file layout, schemas, hashes, size caps) are delegated and go to `decisions.md`.
- PD-C10: the register is the single authority; `SendMessage` stays denied and no polling is added; an urgent decision freezes the affected writes at the next tool call, with the stated limit of one tool call in flight; a deferrable decision is delivered at a launch brief, a handback or a stop gate, with the sequential follow-up as the fallback; an irrelevant decision is queued with no invocation; a mandatory decision blocks the acceptance of a report until it is applied or a typed disposition exists; capabilities are recorded for each adapter and unknown means unsupported. The reproduction of EDGE-18 and the native probe of the capabilities are the first slice of the plan and are evidence for the acceptance. They are not a condition of this approval, because the fallback is safe whatever the cause is.

## Acceptance

### AC-008 [MUST] (REQ-008)

Given a run with a pinned baseline, with and without an owner file
When the governing specification changes, even with a new approval, and a phase advances or a mutating operation begins
Then the operation is refused with the old and the new digest, and it is accepted again only after `/v2-resume reconcile`, which records both digests and marks the dependent evidence stale
And a run with no pin is pinned late, and the gap is shown

### AC-009 [MUST] (REQ-009)

Given a terminal run, a crash injected between each step of the archive, and two processes that start a successor at once
When a new run starts
Then the archive and the lineage entry exist exactly once, the successor is written last, a repeat with the same key changes nothing, and the same key with other content is refused with the archive intact
And a terminal checkpoint of an earlier release is archived on its first replacement

### AC-010 [MUST] (REQ-010)

Given prior work with committed and uncommitted paths, inside and outside the scope
When adoption is considered
Then every path is reusable, impacted, pending or unrelated, a missing record gives pending, and no product file or evidence record changes
And the typed adoption sets the original base revision for the successor and nothing else

### AC-015 [MUST] (REQ-015)

Given a criterion whose ID is unchanged and whose text changed, and another criterion that did not change
When evidence is carried forward
Then the dependent evidence is stale, the other evidence is reused only if the archive manifest and every dependency digest verify, and unknown provenance is never reused

### AC-019 [MUST] (REQ-019)

Given a human answer while a specialist runs, by a typed command and by a captured prompt
When it is received
Then one record exists with its governing digest, its class, its digest and a redacted excerpt of at most 1000 characters, and the states received, delivered, acknowledged, applied and superseded are separate
And text from a subagent or a model statement creates no record
And a waiver that came only from a captured prompt is refused

### AC-020 [MUST] (REQ-020)

Given a mandatory decision that applies and is pending
When a handback or the completion gate runs, with a decision that arrives during, just before and after the closure
Then completion is refused until a typed disposition or an applied decision exists, and a decision after the closure is late and changes no closed run

### AC-021 [MUST] (REQ-021)

Given an urgent decision
When the affected role makes its next tool call
Then its writes are denied with the reason, the later work is unverified evidence, and `status` reports that the interruption of a running tool is unsupported
And where the freeze itself cannot be proven, the run is blocked

### AC-022 [MUST] (REQ-022)

Given a deferrable decision and an irrelevant one
When a launch brief, a handback or a stop gate is reached
Then only the relevant current decision is delivered and acknowledged, the irrelevant one is queued with no invocation, and an adapter with no checkpoint uses the sequential follow-up

### AC-024 [MUST] (REQ-024)

Given a duplicate, a stale, a superseded, a misrouted and an undeliverable decision event, and a corrupt register
When each is processed
Then the history is kept, an illegal transition is refused and recorded, no delivery or acknowledgement is invented, and a resume recovers to the last valid state or stops with a clear message

## Dependencies

D0; the identity contract and the owner file of C7 (spec 002); the review ledger, its closure and the brief and policy digests of C1 (spec 004). The record shapes of this epic are the contract that C2 (spec 006) and C4 (spec 007) consume. They change only by a versioned addendum.

See the [roadmap and ownership matrix](../../docs/v2/workflow-lifecycle/README.md). Cross-epic dependencies must be validated against approved contract revisions. Acceptance IDs are unique within this initiative; source AC-01 through AC-44 map directly to these zero-padded IDs.

## Constraints

- Keep the eight roles, canonical core, generated provider assets and compatible legacy surface.
- Use versioned records and migration/rollback evidence where contracts change. Preserve mandatory gates and authenticated approvals.
- Use synthetic fixtures, disposable environments and independent validation; do not alter Babylog.
- No merge, version publication or release is authorized by this draft.
- Follow the [development protocol](../../docs/v2/workflow-lifecycle/development-protocol.md) for this initiative; that protocol is not an implicit runtime feature requirement.

## Mandatory native-harness evidence

Fixtures decide the rules. During the verification of C3, with a real Claude Code harness in a disposable synthetic project, these runs are mandatory and are recorded in `specs/005-execution-continuity/evidence.md`: NH-1 the reproduction of the lost asynchronous decision (EDGE-18) and the probe of the capabilities (a deny at the next `PreToolUse` of a subagent, the handback and stop gates, and the absence of mid-run delivery); NH-2 a typed decision and a captured prompt during a running specialist, with the freeze of an urgent one; NH-3 a terminal run followed by a new run, with the archive and the lineage; NH-4 a resume after a changed specification, with the drift refusal and the reconcile. Simulated events alone do not close AC-019 to AC-022.

## Open questions

- None. PD-C07 and PD-C10 are resolved above and become binding when the maintainer approves this digest.
- None (plan questions, not blockers: the file layout and schemas of the sidecars, the path-to-criterion mapping beyond the conservative default, the form of `status` for lineage and pending decisions, the handling of a Windows directory rename and a lock timeout inside a hook, a two-process test of the archive, and the cap on the size of the register).

## Approval

Not approved. Record authentic human approval of the exact reviewed digest through the applicable approved process. Do not write an approval here.
