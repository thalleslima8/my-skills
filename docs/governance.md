# Governance

This page summarizes approvals, gates, limits and evidence in release 2.0.1. The approved rules are in
[specs/product.md](../specs/product.md).

## Human decisions

| Gate | Decision | How |
|---|---|---|
| G1 | Approve scope, requirements and acceptance | Type `/v2-approve <spec-id> <digest>`, or see [the task shortcut](#approval-without-v2-approve) |
| G2 | Approve a changed scope, or an exception to a MUST rule | Approve the new digest, or type `/v2-approve exception <rule> <reason>` |
| G3 | Accept and merge | You merge the pull request. No workflow merges |

A change to an existing test rule also needs your decision: `/v2-approve exception TEST-B <previous and new rule>`.

A critical finding has no exception. Where an exception applies depends on the check:

| Check | The exception is bound to |
|---|---|
| Delivery gate, open MUST finding | The run and the current content. A later change cancels it |
| `flow classify B` (`TEST-B`) | The run only. One exception permits later class B classifications in that run |
| Pull request triage, comment against a MUST rule | The run and the rule |

A role chooses the failure class (`new`, `A`, `B` or `C`). Only class `B` asks for your exception. Read the
classification notes in the run before you accept the pull request.

### Approval without `/v2-approve`

In `/v2-task`, the request that you type can be the approval. This occurs when it repeats each requirement
and acceptance criterion of the reduced specification, has an `Acceptance:` section and names each scope
path as a literal file. The record has the basis `initial-request`. See [Workflows](workflows.md#do-a-small-task).

## Approval records and human identity

An approval **record** and an authenticated **human identity** are different things.

| | What release 2.0.1 does | What it does not do |
|---|---|---|
| Source | Records an event that the harness reports for a typed command | It cannot prove that a person caused the event |
| Content | Stores the specification ID or rule, a digest, the session ID and the time | It stores no name, account or other identity |
| Integrity | The `id` of a record is a hash of its content | It is not a signature. A process with your user rights can write a record |
| Scope | Binds a specification approval to the approved text | It does not bind it to a person or a run |

A passing G1 or G2 gate shows that a matching record exists. It does not show who approved. Some messages,
skill texts and internal field names use the words "authenticated", "maintainer" and "signature". In the
native workflows these mean the record above.

`core/scripts/approvals.py` can verify SSH signatures. It belongs to the earlier host runtime, and the
native workflows do not use it.

If you need proof of identity, use the controls of your Git host: branch protection, required reviews by
named accounts and signed commits.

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
- There is a product change.
- Each mandatory role of the workflow ran.
- No reviewer or security result is left that did not count.
- No test failure is unclassified.

The scope check reads the changes that Git reports. It does not see files that Git ignores, and it excludes
`specs/`.

The hook refuses `gh pr create` before this gate passes, and requires `--draft`. It does not require that the
body is `.ai-dev-state/pr-body.md`.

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
review or CI limit, the run records a blocker and waits for you. No command removes a blocker: end the run
with `/v2-stop abort` and start a new one.

The mediation count is the number of times that the orchestrator ran `ai-dev flow round mediation`. The run
cannot observe the rounds themselves.

## Evidence

- The CLI takes test results from the exit codes of the commands that it runs.
- The CLI takes CI results from GitHub through `gh`. When the project has no workflow for the branch,
  `flow ci` returns `continue` and local tests are the only validation.
- A review result comes from the reviewer report, bound to the content that the reviewer read.
- The pull request body comes from recorded facts.

The body does not list an approved MUST exception (limitation U-1). Read the approval records, and state
the exception in the pull request yourself.

## Release governance

A maintainer authorizes each release, tag and merge. The history of these decisions is in
[specs/decisions.md](../specs/decisions.md).
