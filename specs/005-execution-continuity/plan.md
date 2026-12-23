# Plan

Spec: 005-execution-continuity, approved at baseline digest 0d6b00c916b7159404532c4226372e773d8cb9d83c6ec1326ac556c435c07e65 (maintainer approval of the exact digest, PD-C07 and PD-C10 included; recorded in the chat of 2026-12-23, because `/v2-approve` is not installed in this session). This plan adds nothing to the approved scope paths. Technical details are reversible and are recorded as DEC-005-08 to DEC-005-12.

## Design

- `core/scripts/continuity.py` (new): sidecar read and write, the pin, the archive and lineage, the evidence ledger and the classification. `core/scripts/decisions.py` (new): the register. Both are free of the run lock; `workflow.py` holds it when it calls a writer. `core/schemas/{baseline,lineage,archive,evidence,decisions}.json` (new).
- Pin: written at the approval of a specification in a run that is not a `spec` run, and at `start` for an approved one. `require_clean` checks it first, so every gate that calls it meets it, with no owner file. A run without a pin is pinned when it is next used, with `pinned_late`. `/v2-resume reconcile` records both digests and marks the dependent evidence stale. The reconcile of C7 and this one are one call (BL-005-1).
- Archive: `archive()` runs in `start` before the successor checkpoint. The key is the run id and the digest of the checkpoint. Order: temporary folder with a manifest, rename, lineage entry, successor. The run id of a new run now carries a random part, so two starts in one second do not clash.
- Evidence: one record for each criterion that a review passed, derived from the run state (no second writer), with the digest of the criterion and of each path. `carry()` gives valid, stale or unknown.
- Adoption: `/v2-resume adopt <archive>` in the owner session. It reads the archive, classifies the changed paths since the original base, sets `base_revision` and the lineage `adopted` list. It writes no product file and promotes no evidence.
- Register: `UserPromptSubmit` of the owner session records a prompt while a role has an open ticket (the `prompt` hook handler). States: received, bound, delivered, acknowledged, applied, superseded, rejected, undeliverable, late, waived. Illegal moves are refused and recorded. A waiver and an `applied` before acknowledgement need the typed command, which extends `/v2-approve` (`decision <id> <class|waived|applied>`).
- Enforcement: `guard.pre_tool` freezes a role with an unacknowledged urgent decision at its next tool call (reads and the handback stay allowed). A launch brief of a role that has a deliverable decision is denied until it carries the id, then the engine marks `delivered`. A report that names the id and the digest in a `decision_ack` block is acknowledged; the report is accepted and the decision is applied. A report with an unacknowledged mandatory decision is refused. `missing()` lists pending decisions and stale evidence.
- Compatibility: `session.json` is unchanged. A run with no sidecars works as before, with a gap in `status`. Release 2.0.1 ignores the files.

## Slices

1. S1 sidecars, schemas, pin and drift gate (AC-008). 2. S2 archive and lineage with crash tests (AC-009). 3. S3 evidence and adoption (AC-010, AC-015). 4. S4 register, capture and gates (AC-019 to AC-024). 5. S5 documentation. 6. S6 native-harness evidence NH-1 to NH-4.
