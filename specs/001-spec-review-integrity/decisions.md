# Decisions

Two different approvals apply to this work:

| Approval | State |
|---|---|
| Independent technical review of the implementation, and maintainer merge authorization | Given for 6aa4b21. Merged by PR #5. |
| Formal workflow approval of the specification (`/v2-approve`) | Not given. The specification stays `Draft`. |

The first one does not replace the second one. The D-23 change for version 2.0.1 has no independent review yet.

## Maintainer decisions, 2026-12-18

- M-01: Keep REQ-009 (issue 3) as SHOULD. Implement it later in a separate commit.
- M-02: Keep REQ-008 as MUST with priority P1, for all affected roles and workflows.
- M-03: Keep AC-002 as a regression test.
- M-04: Record the difference between simulated hook evidence and native validation with the installed framework.
- M-05: 2.0.1 is the intended version. Do not change version metadata yet.

## Independent review of 39a24a0, 2026-12-18: CONDITIONAL GO

- M-06 (R1, P1): Capture reviewed inputs at launch and validate them at delivery and gates.
- M-07 (R2, P1): Authorize the handback by role, agent identity, run, phase and correlation with the invocation. Document any limit and propose an alternative before coding.
- M-08 (R3, P1): Accept the replacement policy with preservation, failed attempt records, idempotence, history, mediation invalidation and protected findings.
- M-09: Keep the reassess recovery, correction counters and approvals.

## Proposed decisions, pending review

- D-01: Keep F-01 to F-05 together because they affect the same lifecycle. The intended version is in M-05.
- D-02: Fail closed on missing evidence. Permit explicit, justified no-findings results. Do not use length thresholds.
- D-03: Replaced by M-06. Assessment inputs stop being compared when drafting starts.
- D-04: Permit `SubagentHandback` only for a bound, open ticket (M-07). It is not a general tool grant.
- D-05: The failure of the issue 3 slice does not block the MUST fixes. See M-01.
- D-06: Extend the F-04 fix to all roles and workflows, because all of them use the same report path.
- D-07: Do not ask users to leave auto mode as the fix. Until the fix ships, default permission mode is a possible workaround. It is not verified with the framework installed.
- D-08: Select the report source by permission mode. Fail closed on a mode without a recorded delivery path.
- D-09: Correlate with a launch ticket, confirmed by the launch result. The limit of one unbound ticket for each role is replaced by D-14.
- D-10: Treat F-06 as part of this specification, because parallel roles would lose the new records.
- D-11: Reject a report that the launch result marks as withheld or flagged.
- D-12: Decided. See M-10.

## Maintainer decision, 2026-12-18, after the option C evidence

- M-10 (D-12): Prefer option D (confirm delivery from the harness record). Use option A, set explicitly by the user, only if D is not viable or not safe. Implementation of the whole specification is authorized; technical decisions are delegated. No version change, merge, tag or release.

Outcome: option C was not viable under the VS Code entry point. Option D is adopted. Option A is not applied.

## Implementation decisions, 2026-12-18 (delegated by M-10)

- D-13: Lock the run state with an operating system file lock (`session.flock`) around each read, change and write. The lock ends with its process, so no stale lock rule is necessary. A wait is bounded to 30 seconds. A failed write leaves no record, so the gate stays blocked.
- D-14: Bind at `SubagentStart` by launch order and let the launch result correct the binding. This does not refuse a second launch of a role in one prompt, so the guard adds no new restriction on launches.
- D-15: Replaced by D-22.
- D-16: Replaced by D-21.
- D-17: Permit `reassess` in every phase of a specification run, not only in mediate. A 2.0.0 run can already be in draft or approval (found in native validation).
- D-18: Do not permit the handback for a subagent that this run did not launch, such as one started before the run.
- D-19: A record without ticket data, such as one written by 2.0.0, does not satisfy a gate.

## Final independent review of 78755c6: three blockers

The review reproduced R4 (delivered content not compared), R5 (a reviewer result that did not count, or a pending parallel launch, left the gate open) and R6 (a reused finding ID replaced and closed a protected finding). The maintainer authorized the fixes.

- D-20 (R4): Compare the delivered text with the evaluated text in the adapter. The core receives a `matches` test. Permit only inserted backslashes, as probes showed.
- D-21 (R5): Every reviewer and security invocation that no later prompt superseded must be accepted, or be replaced by one launched after its rejection. Every pending invocation of any role blocks. Cost: after a report that can never arrive, the role cannot be relaunched in the same prompt; `/v2-resume` is necessary.
- D-22 (R6): A finding is its ID, rule and location, for every role.

## Final independent review of 6aa4b21, 2026-12-18: GO for merge

- M-11: The maintainer reported that the independent final review of 6aa4b21ff815a50ee6503beaf4072a47433806ee gave GO, and authorized the merge of PR #5. The review report is not in this repository.
- R4, R5 and R6 are resolved in that revision (D-20 to D-22, AC-029 to AC-031).
- PR #5 was merged by squash on 2026-12-18 as 5e0d3e3f3e4969fe720572db8d8b9978e69ef0db. The tree of that commit equals the tree of 6aa4b21.
- PR #6 (backlog) was merged as a3390c7.

## Release 2.0.1 preparation, 2026-12-18

- M-12: The maintainer authorized the parallel review fix, these records and the preparation of version 2.0.1, which changes the version metadata (ends the M-05 hold). No merge of the new pull request, no tag and no release.
- D-23 (AC-032): Reviews are parallel when one is launched before the result of the other is recorded. A rule by prompt was rejected: it would keep a `missing` result until the next prompt and refuse a closure by a reviewer launched in sequence. The same rule covers criteria and findings. Limit: a launch that the engine sees after the other result was recorded counts as sequential.
