# Provider adapters

Adapters render provider views from the portable core. Hand-written provider
content is limited to mapping and safety integration, not procedure text.
A generated view is not an enforced runtime boundary. Do not enable
unattended execution where a provider cannot enforce the required limits.

## Shipped profiles

- Claude Code: `.claude/agents/v2-*.md`. Each role receives the tools in
  `CLAUDE_TOOLS` (`adapters/render.py`), with `permissionMode: default`:

  | Role | Tools |
  |---|---|
  | orchestrator | Read, Grep, Glob, Edit, Write, Bash, Agent |
  | developer, infra | Read, Grep, Glob, Edit, Write, Bash |
  | architect | Read, Grep, Glob, Edit, Write |
  | tester, reviewer | Read, Grep, Glob, Bash |
  | analyst, security | Read, Grep, Glob |

  See [Claude Code subagents](https://code.claude.com/docs/en/sub-agents).
- GitHub Copilot: `.github/agents/v2-*.agent.md`. Each role receives only the
  `read` and `search` tools, so these profiles are read-only. See
  [Copilot custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration).
- One shared generated tree of `.claude/skills/v2-*/SKILL.md` avoids duplicate
  procedures when both adapters are installed. See [Agent Skills](https://agentskills.io/specification)
  and [Copilot agent skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills).

## The run-scoped hook (Claude Code)

When the project uses the Claude Code adapter, `ai-dev init`, `ai-dev migrate`,
`ai-dev upgrade` and `ai-dev adapter add claude-code` add a `PreToolUse` hook
(`ai-dev hook pre-tool`, `core/scripts/guard.py`) to `.claude/settings.json`.
While a run is active, the hook narrows the tools above and the harness refuses
the call:

- The shell runs one plain `ai-dev`, `git` or `gh` command from the
  allowlist. Tests run only through `ai-dev flow verify`.
- Writes stay in the current phase. Product files change only by
  `v2-developer` or `v2-infra`, inside the approved scope paths. Protected
  files (`.git`, `.ai-dev`, `.claude` and others) are refused.
- A read, a search or Git and `gh` output that can print a credential file is
  refused.

Limits of the hook:

- Outside an active run it refuses nothing. The roles then have the full tools
  in the table.
- It applies only while the harness loads the project hooks.
- It does not sandbox the project commands that `ai-dev flow verify` runs.
- It finds credential files by name only.

The Copilot profiles can analyze and propose work, not edit, test, sign or
merge. The profile instructions tell each role never to merge
(`adapters/render.py`). During a run, the hook refuses `gh pr merge` and a
commit on the default branch. Outside a run, nothing enforces this: it is only
an instruction in the profile. An external trusted host must connect the broker
to scoped write and isolated test handlers before using unattended
implementation on a provider without such a hook. Do not expand the allowlists
simply to make a demo pass.
