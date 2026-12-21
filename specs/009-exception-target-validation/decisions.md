# Decisions

Status: PD-C11 approved by the maintainer on 2026-12-21 (option A). See the [initiative decision register](../../docs/v2/workflow-lifecycle/decisions.md). This file is not a specification approval.

- DEC-009-01 (PD-C11): validate the target of an exception command before recording it. Keep the three existing consumers. No criterion exception. Typed interface: the existing command, no new command.
- DEC-009-02 (Architect, reversible): the target types are `must-finding`, `test-b` and `triage-must`. Eligibility is evaluated at the time of the command from the checkpoint. Records that no longer have an effect are shown in `status`, not deleted.
