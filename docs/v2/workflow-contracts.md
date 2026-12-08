# Workflow contracts

Eight permanent roles. No ninth role. A workflow is an ordered graph in
`core/workflows/*.json`. A composition (`compositions.json`) orders workflows
for one request. The host owns state, gates, retries and tools.

## Implemented and tested (simulator)

| Request | Composition | Stops when | Evidence the host needs | Test |
|---|---|---|---|---|
| New feature | mediate, plan, implement-slice, review-full, delivery | A stage is blocked or handed off, a gate finds an open MUST, critical or unresolved SHOULD, or round 3 is needed | One report per stage at the current revision, rule register, isolated test evidence, gate facts | `test_compositions.CompositionTest.test_feature_runs_every_workflow_in_order_with_independent_opinions` |
| Bug fix | plan, implement-slice, review-full, delivery | Same as above | Reproduction in the plan stage, then as above | `test_other_compositions_complete` |
| Code review | review-full | The full gate is blocked | Security and change reviews, gate facts | `test_review_gate_blocks_then_one_fix_round_reaches_delivery` |
| PR feedback | implement-slice, review-delta, delivery | Delta gate blocked, or CI fails after delivery (one CI round returns to delta review and delivery). The run does not start when a pending comment has no triage entry, when an item applies a flagged thread, or when a comment that contradicts a standard has no `/flow confirm {rule ID}` reply from the user below the last flag, or when the flags of its thread disagree on the rule ID or the level. | Pending feedback list (`flowpolicy.pending_feedback`), the triaged fix request, new revision, gate facts. A confirmed MUST contradiction stays a MUST exception at every gate; a confirmed SHOULD contradiction is a deviation at the final gate | `test_ci_failure_runs_delta_review_and_the_delivery_gate_again`, `test_policy_wiring.BeginRunTest.test_a_comment_against_a_standard_is_not_applied_before_confirmation` |
| Direct task | plan, implement-slice, review-full, delivery | The `specify` stage gives no valid acceptance criteria (the run cannot leave `plan`), a gate receives other criteria than the run recorded, or as for a new feature | A task text (`begin_task_run`), acceptance criteria that validate as `requirements` from `specify`, then the same gate facts as a new feature | `test_compositions.CompositionTest.test_a_task_run_needs_criteria_first_and_the_feature_gate`, `test_compositions.CompositionTest.test_a_task_run_keeps_its_criteria_through_resume_and_fix_rounds` |

A direct task uses the roles of its workflows: the analyst writes the criteria, the
architect plans the slices, the developer and the tester implement, the reviewer
and security review, and the orchestrator gates. A run with epics is never a task run.
The stored criteria stay with the run through resume, advance and fix rounds.

Shared limits: two review rounds and two CI rounds for a run. The third stops
the run with a stored blocker. A late MUST finding blocks. Only an authentic,
one-use approval releases a MUST exception.

## Contracts without a graph yet

These legacy behaviors have no v2 workflow. Each row says what a graph must
prove before it can replace the legacy command. Status: NOT IMPLEMENTED.

| Request | Roles | Entry | Must produce | Must refuse | Validation criteria |
|---|---|---|---|---|---|
| Investigate (no code) | developer, reviewer | A question or a failure | Findings with file and line evidence | Any file write, any fix before a person confirms | A run that tries a write is denied; the report cites evidence for each claim |
| QA run | tester, infra | Epic, test plan | Pass or fail per case with evidence; failures classified (regression, rule change, flaky) | Raw shell, production data, writing to a real database | Isolated runner is verified; a failure without a class blocks the report |
| Infra setup | infra | A request for scripts, container or local tooling | Scripts and a dry-run result in a disposable environment | Product code changes, host installation | Scope check denies product paths |
| Grill session | analyst, architect | A loose idea | Questions in rounds, each with a recommendation; shared summary confirmed by a person | Acting before confirmation | Confirmation is evidence; the stage cannot close without it |
| API exploration | developer | A local endpoint | One call at a time with a recorded response | Remote hosts by default, secrets in files | Legacy `api` tests stay the reference; port needs a scope decision |

## Rules for any new workflow

1. Name only the eight roles and the existing skills.
2. Give each stage evidence names that the host can verify.
3. Add a simulator test for the happy path, a blocked stage and a resume.
4. Add a parity row for each legacy obligation it replaces.
