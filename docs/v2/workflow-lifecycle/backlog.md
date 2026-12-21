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
