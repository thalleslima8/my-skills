# Decisions

The specification is not approved. Implementation has not started and is not authorized.

## Maintainer decisions, 2026-12-18

- M-01: Keep REQ-009 (issue 3) as SHOULD. Implement it later in a separate commit.
- M-02: Keep REQ-008 as MUST with priority P1, for all affected roles and workflows.
- M-03: Keep AC-002 as a regression test.
- M-04: Record the difference between simulated hook evidence and native validation with the installed framework.
- M-05: 2.0.1 is the intended version. Do not change version metadata yet.

## Proposed decisions, pending review

- D-01: Keep F-01 to F-05 together because they affect the same lifecycle. The intended version is in M-05.
- D-02: Fail closed on missing evidence. Permit explicit, justified no-findings results. Do not use length thresholds.
- D-03: Bind evidence to the run, request, specification ID and baseline digest. Compare them only until drafting starts.
- D-04: Permit `SubagentHandback` for subagents only. It returns text to the caller and is not a general tool grant.
- D-05: The failure of the issue 3 slice does not block the MUST fixes. See M-01.
- D-06: Extend the F-04 fix to all roles and workflows, because all of them use the same report path.
- D-07: Do not ask users to leave auto mode as the fix. Until the fix ships, default permission mode is a possible workaround. It is not verified with the framework installed.
