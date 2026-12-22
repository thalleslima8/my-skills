# Plan

Spec: 004-final-baseline-review, approved at baseline digest 92c89b9637aaa4ed37d0bf352004e2b5f14af428e6101cbb9eae37d8f6fe7151 (maintainer approval of the exact digest, PD-C02 and PD-C05 included). This plan adds nothing to the approved scope paths. The technical details below are reversible and are recorded as DEC-004-07 to DEC-004-11.

## Facts from the code

- `approve_spec` (typed `/v2-approve` through `guard.py`, and `advance`) calls `_approve_spec`. This is the single enforcement point. `guard.py` is unchanged.
- A report of a specialist is recorded in `_record` only when its ticket is applied by the owner of the run (`_of_current_owner`). A report of a previous owner is not applied, so no review record is written for it.
- `session.json` is a closed schema and is not in scope. The run-level brief and policy digests are therefore kept in the free `inputs` of the tickets and in the free `comparison` object, as the specification says.
- The approvals store is a plain file with a lock next to it. The ledger uses the same lock file and the same order (run lock first, then the approvals lock).

## Design

### Phase

`spec-review` follows `draft` in the `spec` entry (`entries.json`, `writes: specs`). The existing `review` phase and every branch keyed on it are unchanged. `approval` keeps its meaning. A reduced specification passes through `spec-review` with no need.

### Ledger (`review.py`, `review.json`, `workflow._store_review`)

`<approvals-key>.reviews.json`, a list. A record holds `spec_id`, `role`, `digest` (baseline), `run`, `brief`, `policy`, `agent_id`, `outcome`, `kind` (`full` or `delta`), `base`, `origin`, `covered` and `shape`. `shape` holds a digest for each requirement and criterion, and for each other baseline section. It never holds report text. `id` is the digest of the record. The engine validates the record with `review.json` before it writes.

### Evidence rules

- Coverage of a candidate: a valid record of each role for the exact digest, from two distinct agents, with one run, brief and policy digest. A record with a wrong `id` is not evidence.
- `_approve_spec` refuses a full specification that has no coverage, for every basis and caller. `missing()` of `spec-review` and `approval` names the missing role.
- A specialist report is recorded when it is a valid assessment, its ticket carries the run's brief and policy digests, and the reviewed inputs (run, request, specification, baseline digest) are the ones of its launch. The report may end with `{"spec_review": {"mode": "full"}}` (default) or a delta block.
- The review records are written in the `spec-review` phase and in the `approval` phase (DEC-004-07). So a run of an earlier release in `approval`, or an edit after the review, needs no new command.

### Brief and policy digests

The first specialist launch of the run fixes them (`_fixed_basis`; the first ticket, and `comparison` once compared). Brief digest: request digest, the digests of the rule files that exist (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/**`, `docs/standards/**`) and the open questions of the specification. Policy digest: the policy files, the `mediate-decisions` skill files and the framework version. A later launch with other digests is rejected and names the digest that differs. A new run is needed after a policy change (DEC-004-08).

### Delta rule (`review.closure`)

Computed by the engine from the shapes of the base, the origin (the last full review) and the target. Full review is required unless: both roles reviewed the base; only requirements and criteria changed; no identifier was added or removed; no MUST was weakened; at most half of the identifiers differ from the origin; the report names every identifier of the closure. The closure is the changed identifiers, the criteria that name a changed requirement, the requirements that a changed criterion names, and the other requirements of the same section (DEC-004-09).

### Legacy and rollback

Approvals of earlier releases stay valid and are not marked reviewed. A run in `approval` without a record is told to review. 2.0.1 ignores the ledger file and the new keys in `inputs` and `comparison`. A run in `spec-review` fails closed in 2.0.1 with an unknown phase (tested).

## Slices

1. `review.py`, `review.json` and the shape and closure tests (no I/O).
2. Ledger, gate in `_approve_spec`, phase in `entries.json`, recording in `_record`, brief digests, status.
3. Documentation and changelog.
4. Native-harness evidence NH-1 to NH-3 in a disposable project.
