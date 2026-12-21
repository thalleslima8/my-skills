# Decisions

Status: PD-C11 approved by the maintainer on 2026-12-21 (option A). See the [initiative decision register](../../docs/v2/workflow-lifecycle/decisions.md). This file is not a specification approval.

- DEC-009-01 (PD-C11): validate the target of an exception command before recording it. Keep the three existing consumers. No criterion exception. Typed interface: the existing command, no new command.
- DEC-009-02 (Architect, reversible): the target types are `must-finding`, `test-b` and `triage-must`. Eligibility is evaluated at the time of the command from the checkpoint. Records that no longer have an effect are shown in `status`, not deleted.
- DEC-009-03 (assessment of 7fecea8, Analyst and Architect, 2 blocking, 7 optional, all applied in one batch): a refusal writes nothing; "ambiguous" became "malformed" with a fixed resolution order, and an eligible target always wins; records store target types and per-type context, and legacy records keep their present effect; the check and the write share one lock; reasons for no effect are listed per type; AC-033 states are listed.
- DEC-009-04 (delta validation of 5b10ad3, Analyst and Architect): all prior findings closed. Closing edits: `ambiguous` removed from AC-025, `status` scope stated as the active run, and a failure instance identifier added for the `test-b` context (additive, no schema change).
