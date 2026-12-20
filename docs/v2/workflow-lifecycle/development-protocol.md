# Development protocol — temporary initiative process

This file is a working agreement for implementing the fixes, not a runtime feature spec. It does not alter the my-skills paradigm, change hook policies or override repository/maintainer rules.

1. Discovery: reproduce the 20 cases where feasible in disposable fixtures; distinguish source-confirmed behavior, field reports and hypotheses. Identify affected contracts and prior decisions. Do not implement before the relevant specification is approved.
2. Master scope: consolidate the decision questions by dependency. Ask the maintainer only for business scope, irreversible/high-risk contracts, security policy, genuine conflicts and approvals. Delegate reversible in-scope technical choices to authorized roles; record the rationale.
3. Epic specification: independent Analyst and Architect assessments of a common immutable neutral briefing; consolidate findings and present required human decisions in one batch where possible. Apply blocking corrections together. Validate the exact candidate using full or justified delta revalidation. Nonblocking improvements are routed to planning/backlog, not repeated edits.
4. Convergence: one planned targeted validation round and at most one additional correction/validation round is the proposed working budget, not permission to ignore a blocker. Escalate if exhausted, preserve findings and seek explicit bounded continuation, scope split or stop. Do not reopen accepted decisions without concrete new evidence, changed scope or contradiction.
5. Plan only the next ready epic. Architect defines design, interfaces, dependencies, migration and test strategy; narrow scope to required paths. Use dependency-ordered, independently verifiable slices and TDD where practicable. No approval needed for every reversible implementation detail.
6. Execute only approved specs and authorized plans. Keep execution control plane pinned to a stable version, never let an unvalidated candidate grant itself authority. Validate candidate in disposable installed projects. Preserve work and evidence; no manual checkpoint editing to make a gate pass.
7. Independent review: review exact final revision, batch blocking findings, rerun targeted tests after correction and complete mandatory suite. Do not claim simulated validation as native. Record rejected/missing evidence and limitations.
8. Delivery: use separate branch/draft PR per approved increment where practical and keep integrated branch reviewable. No merge, release, deployment or version change without explicit maintainer authorization.

A phase may close only when applicable mandatory evidence and approvals are present. Report only decisions requiring human action and default to safe non-approval when authority is uncertain.
