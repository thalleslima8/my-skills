# Workflows

The canonical definition is [`core/workflows/entries.json`](../core/workflows/entries.json). This page
summarizes release 2.0.1.

## How to type a command

- Type the command at the start of an empty prompt, select it, then add the arguments.
- A command inside pasted text, or after blank lines, does not run. A hint tells you.
- The model cannot start these commands. You start them.
- One run is active in a project at a time.

The main session is the orchestrator. It reads `ai-dev flow status`, does what `next` says, and calls
`ai-dev flow next`. A refusal lists what is missing.

## Phases

```mermaid
flowchart TB
  subgraph spec["/v2-spec"]
    direction LR
    s1[assess] --> s2[mediate] --> s3[draft] --> s4[approval]
  end
  subgraph feature["/v2-feature"]
    direction LR
    f1[plan] --> f2[implement] --> f3[verify] --> f4[review] --> f5[deliver]
  end
  subgraph task["/v2-task"]
    direction LR
    t1[specify] --> t2[implement] --> t3[verify] --> t4[review] --> t5[deliver]
  end
  subgraph bugfix["/v2-bugfix"]
    direction LR
    b1[diagnose] --> b2[specify] --> b3[implement] --> b4[verify] --> b5[review] --> b6[deliver]
  end
  subgraph rev["/v2-review"]
    direction LR
    r1[review]
  end
  subgraph prf["/v2-pr-feedback"]
    direction LR
    p1[triage] --> p2[implement] --> p3[verify] --> p4[review] --> p5[deliver]
  end
  spec ~~~ feature ~~~ task ~~~ bugfix ~~~ rev ~~~ prf
```

`/v2-resume` has no phases of its own. It restores the phases of the stopped run.

## Create and approve a specification

```text
/v2-spec Users can export their orders as CSV
```

1. The run creates `specs/<id>-<name>/`.
2. The analyst and the architect assess the request in separate contexts.
3. The run compares both assessments. You answer the questions that only you can decide.
4. The run writes requirements, acceptance criteria and scope paths.
5. The run shows the line to approve. Read the specification. Then type the line:

```text
/v2-approve 001-order-export <digest>
```

The run shows the real digest. You can also print it with `ai-dev spec digest 001-order-export`.
An approval is refused while the specification has errors or open questions.

## Implement a feature

```text
/v2-feature 001-order-export
```

The command refuses a specification without a current approval. The run plans slices, implements them,
runs `ai-dev flow verify`, reviews, commits, pushes a `flow/<date>` branch and opens a draft pull request.
You review and merge it.

A change outside the scope paths blocks delivery. To widen the scope, change the specification and approve
it again.

## Do a small task

```text
/v2-task Add an exclamation mark to the greeting in src/greet.py
```

The run writes a reduced specification and asks for `/v2-approve`.

The request itself is the approval only when all of these are true:

- It has an `Acceptance:` section.
- It repeats the text of each requirement, and the `Acceptance:` section repeats each criterion.
  Case and spaces are ignored.
- It names each scope path as a literal file.
- The reduced specification has no error and no open question.

## Fix a bug

```text
/v2-bugfix The export fails with an empty order list
```

The run first records a diagnosis: reproduced or not, with evidence. It then writes a reduced
specification with a criterion that fails before the fix. You approve it. The developer adds a regression
test.

## Review a change

```text
/v2-review
/v2-review main
```

Without an argument, the review reads the changes since the current commit. With a commit or branch, it
reads the changes since the common ancestor. The review changes no product code.

## Process pull request feedback

```text
/v2-pr-feedback 001-order-export
```

The specification must have a current approval. The run reads the comments and classifies each one:
change, reply only, or contradicts a standard. A comment that contradicts a MUST rule stops the run until
you record an exception or decide against the comment. The run replies to comments. It does not resolve
threads and does not merge.

The run acts only when you type the command. It does not poll the pull request.

## Stop and resume

```text
/v2-stop
/v2-resume
```

`/v2-stop` suspends the run and keeps the checkpoint and counters. `/v2-resume` works in a new session.
Switch to the branch of the run first. `/v2-stop abort` ends the run. In a terminal you can also use
`ai-dev flow abort`.

To see the state at any time:

```bash
ai-dev flow status
ai-dev flow diff
ai-dev flow usage
```

`usage` reports tokens only when the transcripts give them. Unknown is not zero.

## Delivery and CI

`ai-dev flow ci` reads the GitHub Actions result for the committed revision.

| Situation | Result |
|---|---|
| The project has no CI workflow for the branch | Local tests are the only validation |
| No run exists for the commit | Not a success. Push the branch or open the draft pull request |
| A run is in progress | Wait |
| An infrastructure failure | One re-run with `ai-dev flow rerun` |
| A real failure | A correction round with `ai-dev flow fix ci` |

See [Governance](governance.md) for the limits, and [End-to-end feature](examples/end-to-end-feature.md)
for a complete run.
