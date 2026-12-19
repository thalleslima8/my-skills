# Configuration

`ai-dev init` creates `.ai-dev/config.json`. The schema is
[`core/schemas/project-config.json`](../core/schemas/project-config.json). Unknown keys are refused.

## Keys

| Key | Effect in 2.0.1 |
|---|---|
| `format` | Always `1` |
| `framework.source`, `framework.version` | The pinned release. Exact version only |
| `adapters` | `claude-code`, `github-copilot`, or both |
| `commands.build`, `lint`, `test` | `flow verify` runs them. `test` is mandatory for a run that changes code |
| `commands.start` | `ai-dev command start` prints it. No workflow runs it |
| `testing.data` | `synthetic` or `disposable`. Without it, `flow verify` refuses |
| `models.<role>` | Model in the Claude Code profile of the role |
| `limits.*` | Correction limits. See [Governance](governance.md#correction-limits) |
| `quality.max_fix_rounds` | Review correction rounds, 0 to 2 |
| `quality.full_review`, `delta_review` | Must be `true` |
| `extensions` | Optional skills to install |
| `stack`, `workflow`, `approvals` | Accepted and validated. **No effect in the native workflows** |

Do not use `approvals.require_human` or `approvals.extra_deny` as a control. No native code reads them.

## Commands

A command is `null` or an object:

```json
{"argv": ["npm", "test"], "cwd": "web", "timeout_seconds": 600}
```

- `argv` is a list. No shell runs it, and a shell as the program is refused.
- `cwd` is relative to the project root.
- `flow verify` removes variables whose names look like credentials from the environment.
- Without `timeout_seconds`, `flow verify` stops a command after 900 seconds. `ai-dev command` prints 600.
  Set the value to avoid the difference.

## Apply a change

```bash
ai-dev upgrade
ai-dev check
```

Commit `config.json`, `lock.json` and the changed generated files. A change of `models` or `extensions`
changes generated files. `check` fails until you run `upgrade`.

## Models

```json
"models": {"developer": "sonnet", "reviewer": "opus"}
```

The value goes into the profile. `ai-dev` does not check that your plan has that model.

## Extensions

```json
"extensions": ["ef-migrations", "local-api-client"]
```

| Name | Purpose |
|---|---|
| `local-api-client` | HTTP client for the local API of the project |
| `humanizer` | Rewrite text that sounds generated |
| `controlled-writing-flags` | Writing checks, including pt-BR |
| `ef-migrations` | Check EF Core migrations in `flow verify` |
| `design-an-interface` | Compare frontend interface designs |
| `domain-modeling` | Glossary and ADRs |
| `loop-me` | Specifications for recurring workflows |

`grill-me` is always installed. During a run, a role cannot execute extension scripts. See
[`core/extensions/`](../core/extensions/README.md).

## Project rules

Put conventions in `AGENTS.md`. The role skills also read `CLAUDE.md`, `.claude/rules/`, `docs/standards/`,
contributing guides, ADRs and the glossary. This reading is an instruction, not an enforced step.

The framework refuses writes to `.git`, `.ai-dev`, `.ai-dev-state`, `.claude`, `.vscode`, `.devcontainer`
and `.mcp.json` during a run. A person changes these files.
