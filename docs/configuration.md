# Configuration

`ai-dev init` creates `.ai-dev/config.json`. The schema is
[`core/schemas/project-config.json`](../core/schemas/project-config.json).

## When the file is validated

`init`, `migrate`, `upgrade` and `check` validate the file against the schema and refuse unknown keys. The
workflow commands (`ai-dev flow`) read the file **without validation**, and they read it at each call. A
change of `commands`, `testing`, `limits` or `quality` takes effect at once, also an invalid one. Run
`ai-dev check` after each edit.

## Keys

| Key | Effect in 2.0.1 |
|---|---|
| `format` | Always `1` |
| `framework.source`, `framework.version` | The pinned release. Exact version only |
| `adapters` | `claude-code`, `github-copilot`, or both |
| `commands.build`, `lint`, `test` | `flow verify` runs them. `test` is mandatory for a run that changes code |
| `commands.start` | `ai-dev command start` prints it. No workflow runs it |
| `testing.data` | `synthetic` or `disposable`. Without it, `flow verify` refuses |
| `models.<role>` | Model in the Claude Code profile of the role. `models.orchestrator` has no effect on your main session |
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

- `argv` is a list. `ai-dev` starts no shell for it, and validation refuses a shell as the program.
- On Windows, a program that is a `.cmd` or `.bat` file, for example `npm`, runs through `cmd.exe`, which
  interprets special characters in the arguments. Keep arguments simple.
- `cwd` is relative to the project root.
- `flow verify` removes variables whose names look like credentials from the environment. It decides by
  name only. See [Security](security.md#project-commands-run-without-the-guard).
- Without `timeout_seconds`, `flow verify` stops a command after 900 seconds. `ai-dev command` prints 600.
  Set the value to avoid the difference.

## Apply a change

```bash
ai-dev upgrade
ai-dev check
git status --short
git add .ai-dev/config.json .ai-dev/lock.json .claude/settings.json .claude/agents/v2-* .claude/skills/v2-*
git commit -m "chore: change my-skills configuration"
```

A change of `models`, `extensions` or `adapters` changes generated files, and `check` fails until you run
`upgrade`. With the Copilot adapter, also stage `.github/agents/v2-*`. If `upgrade` removed a generated
file, `git status` shows it. Stage that path too.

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

`grill-me` is always installed. During a run, a role cannot execute extension scripts. `ef-migrations`
adds no check by itself: you set its script as the `build` or `test` command. See [Skills](skills.md) and
[`core/extensions/`](../core/extensions/README.md).

## Project rules

Put conventions in `AGENTS.md`. The role skills also read `CLAUDE.md`, `.claude/rules/`, `docs/standards/`,
contributing guides, ADRs and the glossary. This reading is an instruction, not an enforced step.

The hooks refuse tool writes to `.git`, `.ai-dev`, `.ai-dev-state`, `.claude`, `.vscode`, `.devcontainer`
and `.mcp.json` during a run. A person changes these files. `AGENTS.md`, `CLAUDE.md` and `.github/` are not
in this list.
