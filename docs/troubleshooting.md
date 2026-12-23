# Troubleshooting

Start with these commands:

```bash
ai-dev doctor
ai-dev check
ai-dev flow status
```

`doctor` reports tools on `PATH`, an interrupted write and changed hooks. It finds `claude` or `copilot` by
name only. That is not a validation. `check` verifies the pin, the cache and the managed files.

## Installation

| Message | Action |
|---|---|
| `source is not in the allow list` | Add the URL to `~/.ai-dev/sources.json` |
| `no trusted pin; first use needs confirmation at a terminal` | Run `fetch` in a terminal, or write `trust.json`. See [Getting started](getting-started.md#fetch-and-trust-a-release) |
| `version ... is not cached` | Run `ai-dev fetch <version> --source <url>` |
| `already initialized` | Use `upgrade` or `adapter add` |
| `refusing to overwrite unmanaged file` | Move or rename your file, then retry |
| `managed files changed` or `adapter drift` | Restore the generated file from Git. Do not edit generated files |
| `framework hooks ... differ from the pinned release` | Run `ai-dev upgrade` |
| `installation interrupted or busy` | See below |

### Interrupted write

1. Make sure that no other `ai-dev` process runs.
2. Back up the project.
3. Read `.ai-dev/transaction.json`. It holds the earlier content of the listed files.
4. Repair those files with help from the maintainer, then remove the stale journal or `.ai-dev/busy`.

## Commands and hooks

| Symptom | Action |
|---|---|
| `/v2-*` is not in the command list | Run `ai-dev check`. Restart Claude Code in the project root |
| A command runs but `flow status` shows no run | The hooks did not run. Check that `ai-dev` and `bash` are on `PATH` |
| Every tool call is refused | `ai-dev` is not on `PATH` while `.ai-dev-state/session.json` exists, even for a finished run. Restart Claude Code from a shell that finds `ai-dev`, or move that file aside |
| A hint says that a command did not run | Type the command at the start of an empty prompt |

## Workflow

| Message or symptom | Action |
|---|---|
| `run ... is active; continue it with /v2-resume or end it with /v2-stop abort` | Choose one of the two |
| `a run needs a Git revision` | Commit the project |
| `G1: specs/<id> has no approval for its current content` | Run `/v2-spec`, then type the printed `/v2-approve` line |
| `the run belongs to branch ...` | Switch to that branch, then `/v2-resume` |
| `required safeguard missing: declare "testing"` | Set `testing.data` in the configuration, when it is true |
| `commands.test is not defined` | Set `commands.test` |
| `changes outside the approved scope` | Revert the files, or change the specification and approve it again |
| `the default branch is unknown` | Run `git remote set-head origin -a` |
| `the delivery of v2-<role> is not confirmed` | Wait. If no report can arrive, type `/v2-resume`, then launch the role again |
| `a later launch superseded this one` or `did not count` | Launch the role again |
| `no run for this commit` from `flow ci` | Push the branch. A workflow that runs on pull requests needs the draft pull request |
| `the run has no compared assessments` | Run `ai-dev flow reassess` |
| `limit of N reached; human intervention is needed` | Read `flow status`. Decide, then end the run with `/v2-stop abort` and start a new one |
| `the exception is refused: ... malformed`, `nonexistent`, `prohibited` or an acceptance criterion | Read the eligible rules in the message. An exception covers an open noncritical MUST finding, `TEST-B` while a test failure is unclassified, or the rule of a MUST comment in the triage. A critical finding and a criterion are never excepted: correct the product, or give the evidence |
| `/v2-approve exception` was accepted but the gate stays blocked | Run `ai-dev flow status` and read `exceptions`: a record has no effect after the content changed, the finding closed, a new failed `ai-dev flow verify`, or a changed comment. Type a new exception for the current target |
| `criterion AC-... is missing (...)` | Read the cause in the message and give that evidence: a v2-reviewer result on the current content, or a passing `ai-dev flow verify`. A criterion is changed only by a specification amendment with a new approval |
| `this session does not own the active run` | Another session owns the run. Local work that the run does not protect is allowed here. To work on the run, type `/v2-resume` in this session. Typing it also takes the run over from the previous owner |
| `/v2-... is refused here: another session owns run ...` | `/v2-approve`, `/v2-stop` and a workflow start work in the owner session. Type `/v2-resume` here to take the run over |
| `only ai-dev, git and gh run during a run` in the session that owns the run | The owner session keeps the shell limits. Start the application in another session, in a separate worktree, in a terminal outside the harness, or after `/v2-stop` |
| `docker`, `npm` or `func` is refused in every session | The run has no owner file (it started before spec 002, or the harness gave no session identifier). Type `/v2-resume` in the session that should own it. If the refusal stays, the harness does not give a session identifier: use a terminal outside the harness |
| `the control set changed outside the framework: ...` | A program or a person changed a hook file, the approvals store, the checkpoint, the branch or HEAD. Check the listed paths. Restore them, or type `/v2-resume reconcile` in the owner session to accept them. The framework does not accept them by itself |
| `/v2-stop` or another command says `the checkpoint changed outside the framework` | Every write of the run state first checks that `session.json` is the one that the framework wrote. Check the file, then type `/v2-resume reconcile` in the owner session, then repeat the command |
| `the ownership changed while this command ran` | Two sessions typed `/v2-resume` at the same time. One won. Type it again if you still want the run |
| `the final candidate was not reviewed: the analyst has no review of the digest ...` | Run the `spec-review` phase, or the same launches in the `approval` phase: launch `v2-analyst` and `v2-architect` for the digest that `ai-dev flow status` prints. Each report ends with the assessment block. The approval waits for both |
| `the delta review is refused, so a full review is needed: ...` | Read the reason. Report again without the delta block, or fix the missing identifiers named in the message |
| `the brief digest of the launch is not the brief digest of the run` | The checkpoint changed outside the engine. The digests are fixed at the first specialist launch and are not read again from the files. Run `ai-dev flow reassess` or start a new run to compute them again. A rule change in the middle of a run is not detected |
| `unknown phase in the checkpoint: spec-review` after a rollback | Release 2.0.1 does not know this phase. Return the run to a phase before it, or end the run with `/v2-stop abort`. See [Return to 2.0.0](migration.md#return-to-200) |
| `the governing specification changed: pinned ..., now ...` | The specification changed after the run pinned it, also if the new content was approved. Check the change, then type `/v2-resume reconcile` in the owner session |
| `a mandatory human decision is pending (...)` | An answer was recorded while a specialist ran. Launch the role again with the decision in its brief, or type `/v2-approve decision <id> applied`, `waived` or `irrelevant` |
| `a human decision applies to this role. Put it in the brief ...` | Launch the role again and include the printed decision id in its brief |
| `an urgent human decision applies to this role` | The role is frozen at its next tool call. Hand back its report, then launch it again with the decision in the brief |
| `the run is closed: the decision is late` | A decision for a finished run changes nothing. Start the work again, then type the decision again |
| `the archive ... differs from its manifest` or `decisions.json is not valid` | A file in `.ai-dev-state/` changed outside the framework. The framework does not replace it. Restore it from the archive, or stop the run |
| `$: unexpected field` after a rollback | See [Return to 2.0.0](migration.md#return-to-200) |

## Refused tool calls

A refusal is a gate. Read the reason. Do not work around it.

- A shell call must be one command: no `cd`, pipes, chaining or redirection.
- Tests run through `ai-dev flow verify`, not directly.
- MCP tools are not available during a run.
- To run a code generator or a migration, stop the run with `/v2-stop`, run the tool yourself, then type
  `/v2-resume`. Changes must stay inside the scope paths.

## Logs

The output of the last verification is in `.ai-dev-state/verify.log`.
