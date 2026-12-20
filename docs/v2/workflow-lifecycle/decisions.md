# Consolidated maintainer decisions

Status: All decision entries below are proposals pending maintainer review. No decision is implied by branch creation. Resolve each in a single consolidated review where possible and record authority, rationale, affected specs and date. Decisions can be deferred if not a prerequisite.

- PD-C01: Approve one initiative with seven epics rather than one monolithic epic (C6 added for EDGE-19 and C7 for EDGE-20; prior identifiers retained).
- PD-C02: Approve replacement/addendum to D-03/M-06: final specification approval requires exact-target independent review; define treatment of previously approved baselines and reduced direct tasks.
- PD-C03: Choose amendment subworkflow vs successor-based model; recommended single logical run with child context and explicit successor adoption for terminal cases.
- PD-C04: Choose convergence budget and escalation authority; keep existing mediation budget; default proposed one planned delta validation + one extra correction/validation.
- PD-C05: Define full-review thresholds and evidence reuse proof; default conservative full review when uncertain.
- PD-C06: Approve decision responsibility and severity rules without weakening current MUST, critical or security protections.
- PD-C07: Decide versioned session/archive migration, retention, compatibility/rollback and privacy.
- PD-C08: Decide external command/interface shape after discovery; avoid a new command unless required.
- PD-C09: Confirm candidate v2.1.0 release line, branch strategy and rollout gates.
- PD-C10: Approve the in-flight decision coordination contract and safe-checkpoint semantics after reproducing EDGE-18; decide adapter capabilities and fallback, completion race handling and escalation for urgent decisions. Do not broaden SendMessage permissions without separate security review and explicit authorization.
- PD-C11: Approve target-aware exception registration/feedback as a defect correction, including preservation of existing exception consumers. Decide the typed interface and how existing ineffective approval records are surfaced without retroactively granting effect.
- PD-C12: Decide whether development closure with pending acceptance is supported; define closure vs draft PR vs merge/publication gates, eligible/non-waivable categories, authority, scope, expiry and carry-forward of obligations; default deny publication without applicable evidence. Approve the C6 design only after policy and enforcement validation.
- PD-C13: Approve trusted execution-context applicability instead of a project-wide policy switch; define ordinary/auxiliary context authority, shared-resource conflict rules, explicit context switches, local operation profiles, harness capability checks, and safe fallback. Preserve deny-by-default for managed execution and fail closed where isolation is not enforceable.
