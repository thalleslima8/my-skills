# Initiative backlog

Status: Open. Improvements that do not block the close of an epic. An item here never stops an epic. Security risks that can block a release are tracked as gates of C5 in the [progress page](README.md#residual-risks-of-c7-spec-002).

Process rule from 2026-12-21: each epic has one independent review, one consolidated batch of corrections and one targeted final verification. Non-blocking improvements are recorded here.

| ID | Epic | Improvement | Origin |
|---|---|---|---|
| BL-009-1 | C6-A | `_blocked_gates` can name a gate that no exception unblocks. The text `none: no gate waits on an exception now` is exact only when no gate waits | review of spec 009 |
| BL-009-2 | C6-A | `_criterion_lines` raises a non-`Refused` error if the spec file is deleted while `spec_id` is set | review of spec 009 |
| BL-009-3 | C6-A | A triage item without a rule prints `rule None` | review of spec 009 |
| BL-009-4 | C6-A | One test computes its baseline in a fragile way (`test_spec_approvals_do_not_drop_each_other`) | review of spec 009 |
| BL-009-5 | C6-A | A two-process test of the approvals lock | residual risk RR-009-1 |
| BL-002-1 | C7 | An optional port and container advisory, written by a human in a protected file. It enforces nothing | DEC-002-03 |
| BL-002-2 | C7 | Add `Skill` to the foreign denials if a harness version fires the expansion event for a Skill call | NH-4 |
| BL-002-3 | C7 | A larger read-only subset of `ai-dev flow` for a foreign session, with a reason for each command | plan |
| BL-002-4 | C7 | Recovery of a stale lock after a crash | plan |
| BL-002-5 | C7 | The scan refuses `docker exec c git reset` although the command runs in a container. Narrow it only with evidence | review of spec 002 |
| BL-002-6 | C7 | Put `.git/config` in the fingerprint when a stable list of its legitimate writers exists | review of spec 002 |
| BL-002-7 | C7 | A launched role after a takeover: a clearer message to the new owner about pending launches | spec 002 plan |
| BL-002-8 | C7 | A test of `gh` and `git` wrappers on PowerShell and `cmd` syntax beyond `-Command` and `/c` | review of spec 002 |
| BL-004-1 | C1 | A review `outcome` of findings still satisfies the gate and serves as a delta base; decide whether a protected finding outside the closure stays blocking | review of spec 004 |
| BL-004-2 | C1 | `Kind` is outside the baseline digest: a reduced specification approved at a digest that has every full section can change to full with no new review. Store the kind in the approval record | review of spec 004 |
| BL-004-3 | C1 | The closure of a changed criterion does not add the other requirements of its section; decide one reading and test it | review of spec 004 |
| BL-004-4 | C1 | A review record is written before the rest of `_record` and `save`; an error after it leaves a record for an unrecorded ticket (low impact) | review of spec 004 |
| BL-004-5 | C1 | `docs/workflows.md` phase diagram still shows draft to approval (outside the scope paths of spec 004) | review of spec 004 |
| BL-004-6 | C1 | A rule change in the middle of a run is not detected; `reassess` computes the digests again. Decide whether to read the files again at each launch | review of spec 004 |
| BL-004-7 | C1 | A two-process test of the ledger write | spec 004 plan |
| BL-005-1 | C3 | State in the plan how the single `/v2-resume reconcile` composes the C7 control-set reconcile with the C3 baseline reconcile | verification of spec 005 |
| BL-005-2 | C3 | Write the state-transition table of the decision events, and where a waiver is stored (not in the approvals store) | verification of spec 005 |
| BL-005-3 | C3 | A failed prompt capture is silent (`|| true`); make it visible in `status` and state the lock-timeout behavior inside a hook | verification of spec 005 |
| BL-005-4 | C3 | Confirm that the harness gives `session_id` and `prompt_id` for the capture (NH-2) and add a compatibility fixture for 2.0.1 with the sidecars | verification of spec 005 |
| BL-005-5 | C3 | `status` shows gaps, `pinned_late` and the capability state; state that adoption cannot see the sidecars | verification of spec 005 |
| BL-005-6 | C3 | Mark the work after a decision receipt as unverified evidence (AC-021) | review of spec 005 |
| BL-005-7 | C3 | Test the irrelevant queued decision and the sequential follow-up where the adapter has no checkpoint (AC-022) | review of spec 005 |
| BL-005-8 | C3 | Add a two-process archive test with crash injection (AC-009); heal a missing archive step in `resume` and `status` | review of spec 005 |
| BL-005-9 | C3 | Mark `delivered` at `SubagentStart`, cap captured decisions per run, handle a silent re-pin after a deleted baseline, HMAC the decision digest or document its limit, document the frozen first relaunch | review of spec 005 |
