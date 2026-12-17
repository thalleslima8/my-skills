# Delivery and decision protocol

Status: Approved (G1), 2026-12-13; no implementation authorization.

## One reconciliation

After G1 approval, compare the existing branch against REQ-001–050 and AC-01–12. Produce one traceability table: requirement, scenario, existing epic/legacy IDs, evidence, status, gap and next action. Distinguish code, deterministic test, native test, owner action and out-of-scope work. Keep historical E01–E18 and DA records for provenance; they are not a competing product baseline. Preserve prior approvals where consistent. Reconcile all 180 legacy rows under PD-016: required behavior, equivalent replacement, internal detail superseded with rationale, or proposed user-facing removal/deferral requiring approval. Do not invent evidence.

Prioritize useful existing code and native harness integration. Do not continue custom launcher/broker/platform work simply to close historical epics. Retain or adapt useful deterministic validation and state components. Explicitly assess existing security controls before removing or replacing them. Consolidate genuine material scope conflicts once; continue independent work.

## Authority and review

G1 approves specification; G2 approves material changes, risks or eligible mandatory exceptions; G3 accepts final delivery and explicitly authorizes merge. No automatic merge. Initial simple-task requests may approve reduced specs only under PD-007. Technical planning and reversible implementation choices are delegated. Findings cite requirement/rule, severity and concrete evidence; optional improvements go to future backlog. MUST blocks, SHOULD deviation is justified, MAY is optional. Apply configured retry limits (PD-010); preserve checkpoint and escalate a mandatory blocker at exhaustion. Do not reopen accepted work without invalidated evidence or a reproducible mandatory failure.

## Definition of done

All mandatory scenarios pass with required evidence or eligible explicitly approved exceptions; legacy reconciliation is complete with approved user-facing scope changes; final compatible SHAs, applicable Linux/Windows CI and independent review are recorded; owner receives reproducible acceptance instructions and explicitly accepts. Release and merge authorization remain separate. Stop development and review when done; no new release gate from reviewer preference.

## Current status

The 16 product decisions and consolidated wording and scenario mapping are approved at G1. See gap-analysis.md for the preliminary source audit. No code audit, test execution, implementation change, release or merge has been performed by this specification update. Known historical gaps must be reclassified rather than assumed fixed or automatically retained.
