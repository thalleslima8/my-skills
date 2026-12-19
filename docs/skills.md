# Skills

A skill is a procedure in a `SKILL.md` file. A role opens it when a step needs it. This page describes the
skills of release 2.0.1 and, at the end, the v1 skills.

## Kinds of v2 skill

| Kind | Source | Installed as | Installed when |
|---|---|---|---|
| Core skill | `core/skills/` | `.claude/skills/v2-<name>/` | Always |
| Extension | `core/extensions/` | `.claude/skills/v2-<name>/` | The project selects it. `grill-me` is always installed |
| Entry skill | Generated from `core/workflows/entries.json` | `.claude/skills/v2-<command>/` | Always, with the Claude Code adapter |

Entry skills are the `/v2-*` commands. Only you can start them. See [Workflows](workflows.md).

## Core skills

"Roles" are the profiles that list the skill. "Phases" are the workflow phases that name it for the
orchestrator.

| Skill | Responsibility | Roles | Phases |
|---|---|---|---|
| `specify-change` | Write testable functional requirements and challenge the proposal | Analyst | — |
| `ears-gherkin` | Write EARS requirements and Gherkin acceptance with stable IDs | Analyst | draft, specify |
| `controlled-writing` | Write clear technical artifacts. Release 2.0.1 asks for English; the unreleased core follows the project's language | Analyst, Architect, Infra, Security, Reviewer | draft |
| `mediate-decisions` | Resolve disputed requirements in independent specialist rounds | Orchestrator | assess, mediate |
| `register-rules` | Collect the project rules and obligations before planning | Orchestrator, Architect | assess, plan, triage |
| `plan-slices` | Prepare bounded implementation slices | Architect | plan |
| `implement-slice` | Implement one slice and keep a resumable record | Developer | implement |
| `verify-acceptance` | Verify criteria with isolated test resources | Tester | diagnose, verify |
| `review-change` | Review independently, full or delta, and classify findings | Reviewer | review, triage |
| `defensive-assessment` | Review a change for defensive security issues | Security | — |
| `prepare-test-infra` | Prepare disposable test dependencies and CI support | Infra | — |
| `checkpoint-run` | Record the minimum state to resume a run | Orchestrator, Developer | deliver |
| `measure-usage` | Record token metrics without transcripts | Orchestrator | — |

The roles are described in [Agents](agents.md).

## Extensions

Select extensions in the [configuration](configuration.md#extensions), then run `ai-dev upgrade`. No role
profile lists an extension, so a role uses one only when the harness or a person selects it.

| Extension | Responsibility | Note |
|---|---|---|
| `grill-me` | Interview in rounds of numbered questions | Always installed. The `mediate` phase names it |
| `domain-modeling` | Glossary and ADRs | |
| `design-an-interface` | Compare several frontend interface designs | |
| `loop-me` | Specifications for recurring workflows | Only you start it |
| `local-api-client` | Exploratory HTTP client for the local API | Its script cannot run during a run |
| `ef-migrations` | Check EF Core migrations | Set its script as `build` or `test`. A person generates migrations |
| `humanizer` | Rewrite text that sounds generated | |
| `controlled-writing-flags` | Writing checks, including pt-BR | |

`grill-me`, `domain-modeling`, `design-an-interface`, `controlled-writing-flags` and `local-api-client`
were taken from v1, and their text names some v1 commands such as `/flow`. With v2 only, those commands do
not exist.

## Progressive disclosure

The framework gives a role the least text that the step needs:

1. A role profile has a mission, inputs, outputs and a list of skill paths. It tells the role to read a
   procedure only when needed.
2. `ai-dev flow status` returns the skills of the **current phase** to the orchestrator.
3. An extension can keep detail in `references/` files that a step opens.
4. The orchestrator gives each role a brief: task, paths, rule IDs and expected result.

This is a context strategy, not a control. All installed skill files are in the project, the harness can
list their descriptions, and no hook checks which skill a role read.

## v1 skills

The v1 plugins have separate skills. They have no connection to the v2 hooks or run state.

| Plugin | Skill | Responsibility | Used by |
|---|---|---|---|
| `workflow` | `flow-execution` | Implement epics up to one pull request | `/flow` |
| `workflow` | `code-review` | Review against project standards and the specification | Any session, `/flow`, `/spike` |
| `workflow` | `conventional-commit` | Commit message format | Sessions that finish a change |
| `workflow` | `test-failure-triage` | Classify a failed existing test | `/spike`, `spike` agent |
| `workflow` | `design-an-interface` | Compare frontend interface designs | `/spike`, `/flow` |
| `workflow` | `domain-modeling` | Glossary and ADRs | `/grill-me`, `/analyst`, `/architect`, `/flow` |
| `workflow` | `grill-me` | Interview in rounds | You, `/flow` |
| `workflow` | `loop-me` | Specifications for recurring workflows | You |
| `workflow` | `ste-writing` | Simplified Technical English and pt-BR | All commands and agents |
| `workflow` | `api` | Exploratory HTTP client | You |
| `workflow` | `migrate-legacy-claude` | Move local commands to the plugin | You |
| `dotnet` | `ef-migrations` | Apply each EF Core migration locally | .NET sessions |
| `writing` | `humanizer` | Rewrite generated-sounding text | You |

Details are in the [v1 documentation](legacy/README.md).
