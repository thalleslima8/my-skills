# Governance

This page summarizes approvals, gates, limits and evidence in release 2.0.1. The approved rules are in
[specs/product.md](../specs/product.md).

## Human decisions

| Gate | Decision | How |
|---|---|---|
| G1 | Approve scope, requirements and acceptance | Type `/v2-approve <spec-id> <digest>` |
| G2 | Approve a changed scope, or an exception to a MUST rule | Approve the new digest, or type `/v2-approve exception <rule> <reason>` |
| G3 | Accept and merge | You merge the pull request. No workflow merges |

An exception is bound to the current content of the run. A later change of the content cancels it. A
critical finding has no exception.

A change to an existing test rule also needs your decision: `/v2-approve exception TEST-B <previous and new rule>`.

## Rule levels

| Level | Effect |
|---|---|
| MUST | An open finding blocks delivery, unless you record an exception |
| SHOULD | An open finding blocks, unless the architect accepts a recorded deviation, or the finding is late |
| MAY, advisory | Does not block |

A finding with severity `critical` always blocks.

Rules apply in this order: framework policy, project rules, approved specification, plan.

## Delivery gate

`ai-dev flow deliver` refuses delivery unless all of these are true:

- The approval matches the current specification.
- The test verification passed on the current content.
- The reviewer read the current content.
- Each MUST acceptance criterion has a `pass` with a reference.
- No blocking finding is open.
- Each change is inside the scope paths.
- The run is on its own branch, not on the default branch.
- Each mandatory role of the workflow ran.
- No test failure is unclassified.

`flow verify` runs the configured `build`, `lint` and `test` commands. `test` is mandatory.

## Test failures

After a failed verification, classify it before an edit:

```bash
ai-dev flow classify <new|A|B|C> "<note>"
```

- A: a regression. Correct the code.
- B: an intended rule change. It needs your exception `TEST-B`.
- C: a flaky test or an infrastructure fault. Record it. Do not change assertions to hide it.

## Correction limits

| Counter | Default | Configure with |
|---|---|---|
| Mediation rounds | 2 | `limits.mediation` |
| Review correction rounds | 2 | `quality.max_fix_rounds` or `limits.review_fix` |
| CI correction rounds | 2 | `limits.ci_fix` |
| Optional polish rounds | 1 | `limits.polish` |
| Re-runs of one CI run | 1 | `limits.ci_rerun` |

`limits.review_fix` wins over `quality.max_fix_rounds`. Counters do not reset on resume. At a mediation,
review or CI limit, the run records a blocker and waits for you.

## Evidence

- The CLI takes test results from the exit codes of the commands that it runs.
- The CLI takes CI results from GitHub through `gh`.
- A review result comes from the reviewer report, bound to the content that the reviewer read.
- The pull request body comes from recorded facts.

The body does not list an approved MUST exception (limitation U-1). Read the approval records, and state
the exception in the pull request yourself.

## Release governance

A maintainer authorizes each release, tag and merge. The history of these decisions is in
[specs/decisions.md](../specs/decisions.md).
