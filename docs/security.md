# Security

**The hooks are not an operating-system security boundary.** They refuse tool calls of the harness. They do
not isolate processes, the network or the file system.

The hook rules apply to release 2.0.1 with Claude Code.

## When the hooks enforce

The restrictions apply while a run is **active** and Claude Code loads the project hooks. With no run, or
with a suspended, completed or aborted run, they refuse no tool call.

## What the hooks refuse during a run

- Writes outside the project, outside the current phase or outside the scope paths.
- Product writes by a role other than developer or infra.
- Writes to `.git`, `.ai-dev`, `.ai-dev-state`, `.claude`, `.vscode`, `.devcontainer`, `.mcp.json` and
  credential files.
- Shell calls other than one plain `ai-dev`, `git` or `gh` command from a list.
- A commit or a push on the default branch.
- A launch of an agent that is not a role of the workflow.
- Tools that the guard does not know, which include MCP tools.
- Tools that change something while the session is in `bypassPermissions` mode. This mode is not supported.

The guard permits `WebFetch` and `WebSearch` in the main session. The network is not blocked.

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

## Project commands

`ai-dev flow verify` runs your commands with your user rights. It removes environment variables whose names
look like credentials. It does not stop a command from reading files or using the network. Use disposable
test data and test credentials.

## Approval records

`/v2-approve` is recorded when the harness reports a command that you typed. The record is **not signed and
not authenticated**:

- `ai-dev hook command` accepts the event data that it receives. During a run the guard refuses that
  command to the model. Outside a run, nothing refuses it.
- A process with your user rights can also write the approvals folder directly.

Treat an approval record as a process record, not as proof of identity. Branch protection and your own
review of the pull request are the real merge controls. `ai-dev` does not configure branch protection.

## Release integrity

- Only a source in your `sources.json` is used.
- A pin holds the commit and the digest of the release content. The CLI verifies the cache before it runs
  code from it.
- The first use asks for confirmation in a terminal. A terminal does not prove that a person answered.
- Releases are not signed. A pin shows that content did not change. It does not show that the content is
  safe.

## Instructions are not controls

Role and skill texts tell agents to never merge, to use synthetic data and to protect credentials. Only the
rules on this page are enforced. Not every policy in `core/policies/` has deterministic enforcement.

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
