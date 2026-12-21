# Agents

v2 has eight roles. Their contracts are in `core/agents/`. `ai-dev` renders one profile for each role.

## Roles and Claude Code tools

| Role | Responsibility | Tools in Claude Code | Skills |
|---|---|---|---|
| Orchestrator | Route work and decisions. Change no product code | Read, Grep, Glob, Edit, Write, Bash, Agent | mediate-decisions, register-rules, checkpoint-run, measure-usage |
| Analyst | Specify behavior and assess scope and acceptance | Read, Grep, Glob | specify-change, ears-gherkin, controlled-writing |
| Architect | Design interfaces, decide technical questions, plan | Read, Grep, Glob, Edit, Write | plan-slices, register-rules, controlled-writing |
| Developer | Implement one approved slice | Read, Grep, Glob, Edit, Write, Bash | implement-slice, checkpoint-run |
| Tester | Verify acceptance criteria | Read, Grep, Glob, Bash | verify-acceptance |
| Infra | Prepare development and CI files | Read, Grep, Glob, Edit, Write, Bash | prepare-test-infra, controlled-writing |
| Security | Report defensive security findings | Read, Grep, Glob | defensive-assessment, controlled-writing |
| Reviewer | Review specification and standards | Read, Grep, Glob, Bash | review-change, controlled-writing |

During a run, the hook restricts these tools more. Only the developer and infra roles change product
files. Each shell call is one `ai-dev`, `git` or `gh` command from a list. Outside a run, a role has all the
tools in the table.

The GitHub Copilot profiles have only `read` and `search`. They are not validated.

## Participation

M is mandatory. C is conditional. A dash means that the role is not part of the workflow.

| Role | spec | feature | task | bugfix | review | pr-feedback |
|---|---|---|---|---|---|---|
| Orchestrator | M | M | M | M | M | M |
| Analyst | M | C | — | C | — | C |
| Architect | M | M | C | C | — | C |
| Developer | — | M | M | M | — | M |
| Tester | — | M | C | M | — | C |
| Infra | — | C | C | C | C | C |
| Security | C | C | C | C | C | C |
| Reviewer | — | M | M | M | M | M |

`resume` uses the roles of the restored run.

Before it launches a conditional role, the orchestrator records the need with
`ai-dev flow select <role> <reason>`. The hook refuses a launch without that record.

## Role reports

A role result counts only after the harness shows that the report reached its caller. The permission mode
matters:

| Claude Code mode | The report |
|---|---|
| `auto` | The `SubagentHandback` call, confirmed by the launch result or the session transcript |
| `default`, `acceptEdits`, `dontAsk`, `plan` | The final message of the role |
| Another mode | Does not count |

`ai-dev flow status` names results that are pending or did not count. The transcript format is not a stable
interface of Claude Code. After a harness update, a background report can stay pending.

## Models

[Skills](skills.md) describes each skill in the table above.

Set a model for each role in [Configuration](configuration.md). A role without a setting uses the model of
the session. The orchestrator is your session, so it uses the model that you select.

## v1 agents

v1 has four agents: `architect`, `analyst`, `planner` and `spike`. `arquiteto` is a deprecated alias of `architect`. See
[v1 documentation](legacy/README.md).
