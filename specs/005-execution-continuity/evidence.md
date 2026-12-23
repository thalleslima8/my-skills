# Evidence: spec 005, execution continuity

Revision: branch `feature/c3-execution-continuity` (commit after `7b9cf33`).
Spec baseline digest: `0d6b00c916b7159404532c4226372e773d8cb9d83c6ec1326ac556c435c07e65`.

## Automated results

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests/v2` | 607 tests, OK, 8 skipped |
| `tests/v2/test_continuity.py` | 28 tests, OK |
| `python scripts/legacy_guard.py check` | legacy surface matches the lock (41 files) |
| `plugins/workflow/skills/api/tests` | 147 tests, OK, 9 skipped |

An earlier full run failed (53 failures, 38 errors). Cause: the ledger schema overwrote
the existing `core/schemas/evidence.json`. Fixed in `7b9cf33` (DEC-005-13).

## Acceptance mapping

| Requirement | Coverage |
| --- | --- |
| REQ-008, REQ-009 (baseline pin, drift) | `PinTest`, NH-4 |
| REQ-010, REQ-015 (evidence ledger, stale) | `EvidenceTest`, `ClassifyTest` |
| REQ-019, REQ-020 (archive, lineage, adoption) | `ArchiveTest`, `LineageTest`, `AdoptionTest`, NH-2 |
| REQ-021 to REQ-024 (human decisions) | `RegisterTest`, `DecisionFlow`, NH-1 |

## Native harness evidence

Real Claude Code 2.1.352, headless, Windows, disposable project built from the
working tree.

- NH-4 (drift): spec changed and approved outside the run. Typed `/v2-resume` was
  refused with "the governing specification changed: pinned 16df010ff42b, now
  763b422ebe74". Typed `/v2-resume reconcile` was accepted. `baseline.json` records
  old and new digests and changed criterion `AC-001`. PASS.
- NH-2 (archive and lineage): `/v2-stop abort`, then `/v2-spec`. One lineage entry
  (reason `aborted`, gap false). The archive holds MANIFEST.json, baseline.json,
  owner.json, session.json. The successor run is active. PASS.
- NH-1 (decisions): a prompt sent during a background analyst run was captured
  (received, bound, mandatory). Typed `/v2-approve decision <id> urgent` worked.
  Launch without the id was denied. Launch with the id was delivered. Report with
  `decision_ack` was acknowledged. An earlier ticket was rejected with "a mandatory
  decision applies to this role and is not acknowledged". PASS.
- Freeze: an architect Write was denied while an urgent decision was unacknowledged,
  and the file was not created. PASS.

## Limitations

- Sidecars are unsigned (RR-002-1, RR-004-1 still apply).
- One harness version, headless, Windows only.
- Concurrency test uses threads only. No two-process archive test.
- The analyst role has no Write tool, so the freeze was shown on the architect.
- No mid-run delivery or interrupt exists in hooks. A decision is enforced at the next tool call.
- A failure of prompt capture is shown through `systemMessage` only.
- `tests/packaging/smoke.py` and GitHub CI were not run.
