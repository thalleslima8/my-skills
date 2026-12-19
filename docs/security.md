# Security

**The hooks are not an operating-system security boundary.** They refuse tool calls of the harness. They do
not isolate processes, the network or the file system.

This page describes release 2.0.1 with Claude Code.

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
