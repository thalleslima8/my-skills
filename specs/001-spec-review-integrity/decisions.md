# Decisions

The specification is not approved. Implementation has not started and is not authorized.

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
- D-09: Correlate with a launch ticket, with one unbound ticket for each role, confirmed by the launch result.
- D-10: Treat F-06 as part of this specification, because parallel roles would lose the new records.
- D-11: Reject a report that the launch result marks as withheld or flagged.
- D-12: Decided. See M-10.

## Maintainer decision, 2026-12-18, after the option C evidence

- M-10 (D-12): Prefer option D (confirm delivery from the harness record). Use option A, set explicitly by the user, only if D is not viable or not safe. Implementation of the whole specification is authorized; technical decisions are delegated. No version change, merge, tag or release.

Outcome: option C was not viable under the VS Code entry point. Option D is adopted. Option A is not applied.
