# Security

**The hooks are not an operating-system security boundary.** They refuse tool calls of the harness. They do
not isolate processes, the network or the file system.

This page describes release 2.0.1 with Claude Code, and the execution context of spec 002 (unreleased).

## When the hooks enforce

The restrictions apply while a run is **active** and Claude Code loads the project hooks. With no run, or
with a suspended, completed or aborted run, they refuse no tool call.

One exception applies. While the file `.ai-dev-state/session.json` exists, a tool call is refused if
`ai-dev` is not on `PATH`, or if the pinned release cannot load. This also occurs after a run ends. See
[Troubleshooting](troubleshooting.md#commands-and-hooks).

## What the hooks refuse during a run

- Writes outside the project.
- Product writes outside a phase that changes the product, outside the scope paths of the specification, or
  by a role other than developer or infra.
- Product writes while the specification has no current approval, while the run has a blocker, or while a
  failed verification has no classification.
- Writes to `.git`, `.ai-dev`, `.ai-dev-state`, `.claude`, `.vscode`, `.devcontainer`, `.mcp.json` and
  credential files.
- Shell calls other than one plain `ai-dev`, `git` or `gh` command from a list.
- A commit or a push when the branch that the run recorded is the default branch.
- A pull request before `ai-dev flow deliver` passes, or one that is not a draft.
- A launch of an agent that is not a role of the workflow.
- Tools that the guard does not know, which include MCP tools.
- Tools that change something while the session is in `bypassPermissions` mode. This mode is not supported.

`AGENTS.md`, `CLAUDE.md`, `.github/` and `docs/standards/` are not protected paths. A developer or infra
role can change them when the approved scope paths include them.

## What stays permitted during a run

| Permitted | Consequence |
|---|---|
| `Read` and `Glob` outside the project, except files with a credential name | A role can read other files that your user can read |
| `WebFetch` and `WebSearch`, for each caller that has the tool | The network is not blocked. The generated role profiles do not list these tools |
| `Skill` and the task tools | The guard does not restrict which skill opens |
| `git add -A` and `git add .` in the delivery phase | An untracked file that Git does not ignore, for example `.env`, can be staged |

Stage named files, and list credential files in `.gitignore`.

### Default branch

The guard compares the branch that the run **recorded**, not the current checkout. If the checkout changes
to another branch after the run records its own branch, the guard does not see it. `ai-dev flow deliver`
checks the current branch. If `origin/HEAD` is not set, the framework uses `main` or `master` when one of
them exists. Set it with `git remote set-head origin -a`, and protect the default branch on the server.

## Execution context and its limits

Since the change of spec 002, the hooks apply to the **execution context** of a tool event, not to every session
of the project. The harness gives the session identifier. A model statement never sets it.

| Context | How it is known | What applies |
|---|---|---|
| owner | The session that typed the command that started the run, or that took it over with `/v2-resume` | Every restriction above, unchanged. A role that this session launched has its role limits |
| foreign | Another session of the same project, while the run has an owner | Ordinary permissions of the harness for local work, and the denials below |
| unknown | No owner file, a damaged or other-run owner file, or an event without a session identifier | Every restriction above, for every session. Nothing is promoted |

A run that started before this change has no owner file, so every session is `unknown` until someone types
`/v2-resume` in the session that should own it. The owner file is `.ai-dev-state/owner.json`. `session.json` does
not change. To go back to the global guard, delete `owner.json` or install 2.0.1: version 2.0.1 does not read it.

**Local work in another session.** A second session can start the application (`docker`, `npm`, `func`), read
its logs and stop it while the run is active. The hook does not classify a program by its name and has no list of
allowed programs for this case.

**Local work in the owner session.** The owner session keeps the shell limits of the run. The system does not guess
that a request in that session is unrelated to the work, so `docker`, `npm` and `func` are refused there. Use
another session of the project, a separate worktree, a terminal outside the harness, or `/v2-stop` and a later
`/v2-resume`.

A foreign session is refused:

- A write tool on the control set (`.ai-dev-state`, `.ai-dev`, `.claude`, `.mcp.json`, `.git`, credential files,
  the approvals store), on `specs/`, or inside the approved scope paths of the run.
- Any `git` subcommand other than `status`, `diff`, `log`, `show`, `rev-parse` and `branch --show-current`, and any
  option of these that can write or run a program (`--output`, `--ext-diff`, `--textconv`, `-c`, `-C`, `--git-dir`).
  An option that is not on the list is refused.
- `gh` commands that change a repository or a pull request, `gh api` with a method other than `GET` or with a
  field or input option in any spelling, and `gh auth status` with a token option.
- `ai-dev` commands other than `flow status`, `check`, `--version` and `--help`.
- A `GIT_` or `GH_` variable in front of `git` or `gh`.
- The same commands inside `sh -c`, `bash -lc`, `eval`, a quoted payload or a wrapper (`env`, `timeout`, `sudo`,
  `xargs`, `setsid` and others): the scan looks for these programs at any position of a command line. It reads
  text. It finds nothing that a script, an alias or a program that the user installed starts by itself.
- The launch of a `v2-` role, and any call by a `v2-` role of a previous owner.
- A read of a credential file by a read tool, by `git show` and by a program that prints files (`cat`, `type`,
  `grep` and others on the list).
- A typed `/v2-approve`, `/v2-stop` or workflow start. Type `/v2-resume` in the session to take the run over.

### Prevention and detection

The hook sees the tool input. It does not see what a program does. The system uses two different mechanisms. **Do
not read detection as prevention.**

- **Prevented** (the harness refuses the call): the items in the list above.
- **Detected, not prevented:** a program that changes the control set. The framework records a fingerprint of the
  checkpoint, the hook and policy files, the approvals store, the approved sections of the specification, the
  branch and HEAD. A gate (`next`, `verify`, `deliver`, `branch`, an approval and `/v2-resume`) refuses while the
  files differ from what the framework last wrote, and names the changed paths. `ai-dev flow status` shows them as
  `drift`. A writer updates only the part that it wrote. Only `/v2-resume reconcile`, typed by the owner, accepts
  the present state, and the owner file records it.
- **Neither prevented nor detected:**
  - A program that runs with the operating-system permissions of the user can rewrite the owner file, the
    fingerprint and the approvals store together, or delete the owner file. The system does not claim to detect
    this. The human approval of a digest and the delivery gates remain the last control.
  - A program of any context, including the owner, reads any file that the user can read, for example `.env` or
    `local.settings.json`. Its output, such as logs, can show a secret to the model. The protection of credentials
    is by file name, for the read tools and the recognized commands only. `local.settings.json` is not on the
    name list. The system does not clean program output.
  - A collision of ports, containers or databases between two sessions. It shows as a failure of the verification
    of the owner.
  - The time between the decision of the hook and the execution of the call.
  - The session identifier is the one that the harness gives. Nothing here defends against a harness that gives a
    wrong one.
  - A suspended run has no hook restriction, as before. Its fingerprint is checked at `/v2-resume`.
  - `git` or `gh` that a script (`npm run`, a Makefile) starts inside a foreign command.
  - A change of `.git/config` and of `.claude/settings.local.json`. The fingerprint covers `.git/hooks` and the
    hook and policy files, not these two (the harness and Git write them in normal use).
- **Takeover.** `/v2-resume` typed in another session takes the run over, also while it is active. The previous
  owner stays in the history and becomes a foreign context. Its roles are refused at once. Its open launches are
  listed in the history and are not adopted. A Skill-tool call of the model does not fire the event of a typed
  command, so a model cannot take over a run (native probe, `specs/002-workflow-context-isolation/evidence.md`).

## Project commands run without the guard

`ai-dev flow verify` runs your configured commands with your user rights. The hooks do not see what a
command does. The developer role writes the code and the tests that these commands run. Such code can:

- read and write files, inside and outside the project;
- write approval records, the run state and the hook configuration;
- run `git` and `gh`;
- use the network.

`flow verify` removes environment variables whose **names** look like credentials. A variable such as
`DATABASE_URL` passes. It also redacts recognized secrets from the log. It does not isolate the command.

Run v2 in an environment where this is acceptable: a disposable container or account, test data and test
credentials. `testing.data` in the configuration is your declaration. The framework does not check it.

## Credential files

The hooks identify a credential file by its **name** only, for example `.env`, `*.pem` or `secrets.json`.
During a run they refuse reads, searches and Git or `gh` output that can print such a file. The exact list
of refused forms is in the [CLI reference](../cli/README.md#native-workflows).

Not covered:

- Tool calls outside a run.
- Credentials in a file with another name.
- Output of the project commands that `flow verify` runs.
- CI logs and text that a person wrote in a pull request comment.
- Git objects that no branch, tag or reflog reaches.

Keep credentials out of the project. You can add `permissions.deny` rules in `.claude/settings.json`, which
also apply outside a run:

```json
"permissions": {"deny": ["Read(./.env)", "Read(./.env.*)", "Read(./**/secrets.json)"]}
```

Check in your Claude Code version that each pattern refuses Read, Grep and Glob.

## Review of the final candidate

A full specification needs a review of the exact candidate before its approval is recorded (spec 004). The
approval of a digest is refused unless the review ledger holds one record of the Analyst and one of the
Architect for that baseline digest. Both come from distinct agents of one run and carry the same brief and
policy digests. The check sits in the code that records the approval, so the typed `/v2-approve`, a direct
call and `ai-dev flow next` all meet it.

What this gives and what it does not give:

- It binds digests and identifiers. It shows that two launched agents delivered a report for the exact
  digest through the harness record. It does not show that a model reviewed well.
- The ledger is written by the engine and is not signed. A record carries the digest of its own content, so
  a change made outside the engine can be seen. It is **detected, not prevented**: a process with your user
  rights can rewrite the file, as it can the approvals store.
- A report of a previous owner after a `/v2-resume` takeover is not recorded.
- A reduced specification and a reduced direct task keep their rules. An approval of a specification before
  this change stays valid. It is not shown as reviewed, and its first amendment needs a full review.
- A small change after a full review can use a delta review. The engine computes the identifiers that the
  report shall cover, and it requires a full review when any doubt remains.

## Execution continuity and human decisions

Spec 005 adds files in `.ai-dev-state/`: `baseline.json` (the pinned governing specification), `lineage.json` and
`archive/<key>/` (terminal runs), `evidence.json` and `decisions.json` (the register of human decisions). The
state of a run in `session.json` does not change.

- **Not signed.** The engine writes them. A program that runs as your user can rewrite them, as it can the
  approvals store and the review ledger. This is the limit of RR-002-1 and RR-004-1, and C5 decides it.
- **Pinned baseline.** A change of the governing specification blocks the gates, with or without an owner file,
  also when the new content was approved. `/v2-resume reconcile` accepts it and records both digests.
- **Archive.** A terminal run is archived once, by the run id and the digest of its checkpoint, before a new run
  starts. Nothing is deleted automatically. The archive keeps no prompt or transcript.
- **Decisions.** While a specialist runs, a prompt of the owner session is recorded as a decision: the digest and
  an excerpt of 1000 characters at most, after the redaction of secrets. A prompt may bind or restrict a decision
  (urgent, deferrable). A waiver of a mandatory decision needs a typed `/v2-approve decision <id> waived`.
- **What is enforced.** An urgent decision denies the tool calls of the affected role at its next call. Delivery
  happens at a launch brief, a handback or a stop gate. A report is not accepted while a mandatory decision that
  applies to the role is not acknowledged.
- **What is not enforced.** A running tool call is not cancelled, a subagent that makes no tool call is not
  reached, and `SendMessage` stays denied. `ai-dev flow status` lists these capabilities.

## Approval records

`/v2-approve` is recorded when the harness reports a command that you typed. The record is **not signed and
not authenticated**. It does not identify a person:

- `ai-dev hook command` accepts the event data that it receives. During a run the guard refuses that
  command to the model. Outside a run, nothing refuses it.
- A process with your user rights can also write the approvals folder directly. This includes a project
  command that `flow verify` runs.

Read [Approval records and human identity](governance.md#approval-records-and-human-identity). Branch
protection and your own review of the pull request are the real merge controls. `ai-dev` does not configure
branch protection.

## Release integrity

- Only a source in your `sources.json` is used.
- A pin holds the commit and the digest of the release content. The CLI verifies the cache before it runs
  code from it.
- The first use asks for confirmation in a terminal. A terminal does not prove that a person answered.
- Releases are not signed. A pin shows that content did not change. It does not show that the content is
  safe.

## Instructions are not controls

Role and skill texts tell agents to never merge, to use synthetic data and to protect credentials. A text
alone enforces nothing. The enforced rules are in `core/scripts/`: the hook guard, the phase gates and the
delivery gate. This page and [Governance](governance.md) summarize them. The hooks do not read the files in
`core/policies/`, and not every policy there has deterministic enforcement.

## Known limitations of v2

| ID | Limitation |
|---|---|
| U-1 | `flow deliver` and the pull request body do not display an approved MUST exception |
| U-2 | The delivery gate for a critical finding did not run in a native session |
| U-3 | CI retry was tested with simulated failures only |
| U-4 | A Glob call listed external paths. A hook call from a subdirectory did not run natively |
| U-5 | Linux has CI evidence only |

The GitHub Copilot adapter has no hooks and is not validated.

## Report a problem

Open an issue on GitHub. Do not put credentials, transcripts or customer data in it.
