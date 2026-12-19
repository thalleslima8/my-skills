# Architecture

This page describes the v2 implementation of release 2.0.1. The approved design is
[specs/architecture.md](../specs/architecture.md).

## Principles

Each principle has a mechanism and a limit. The limit is part of the design. Do not rely on more than the
mechanism gives.

| Principle | Mechanism | Limit |
|---|---|---|
| **The core is canonical and harness-independent** | Procedures, roles, workflows and schemas are in `core/`. `adapters/` renders provider files | Only the Claude Code adapter has hooks and is validated |
| **Code checks facts, agents judge meaning** | Gates read Git, exit codes, hook events and typed approvals, not model statements. A review result comes from the reviewer report | A passing gate does not prove that the judgment was good. The mediation count and the failure class come from the run |
| **The specification is the contract** | Product writes need an approval bound to a digest of the approved sections, and stay inside the scope paths | Files that Git ignores are outside the scope check |
| **A person decides and merges** | Approval comes from a typed command. No workflow merges | An approval record [does not identify a person](governance.md#approval-records-and-human-identity) |
| **Independent judgment** | Analyst and Architect assess in separate contexts. The reviewer has no edit tools. A review is stale after a change | Separate context, not a separate person or model |
| **Missing evidence is not a pass** | A gate stays closed when a result is absent, stale or not delivered | CI without a workflow gives `continue`: local tests are then the only evidence |
| **Bounded autonomy** | Correction counters have limits and do not reset on resume. A limit records a blocker | A new run has new counters |
| **State is on disk** | The run state, approvals and specification files survive the chat session | The run state is local to one checkout |
| **Progressive disclosure** | Roles get short profiles and open [skills](skills.md) for the step | Reading a skill is an instruction. No hook checks it |
| **Explicit ownership** | The CLI records a digest for each managed file and refuses to overwrite other files | It assumes a trusted workspace with no other writer |
| **Versions are pinned and verified** | Each project pins a release by commit and content digest | Releases are not signed |
| **Refuse by default during a run** | Unknown tools and commands are refused | It applies only while a run is active and the hooks load. It is [not a security boundary](security.md) |

The approved requirements behind these principles are in [specs/product.md](../specs/product.md).

## Components

```mermaid
flowchart TB
  core["core/ (canonical definitions)"] --> render["adapters/render.py"]
  render --> agents[".claude/agents/v2-*.md"]
  render --> skills[".claude/skills/v2-*/"]
  render --> hookcfg[".claude/settings.json hooks"]
  render --> copilot[".github/agents/v2-*.agent.md"]
  agents --> harness["Claude Code"]
  skills --> harness
  hookcfg --> harness
  harness -->|hook events| cli["ai-dev hook"]
  harness -->|shell| flow["ai-dev flow / spec"]
  cli --> scripts["core/scripts from the verified cache"]
  flow --> scripts
  scripts --> state[".ai-dev-state/"]
  scripts --> approvals["~/.ai-dev/approvals/"]
```

| Component | Location | Responsibility |
|---|---|---|
| Core | `core/` | The canonical, harness-independent definitions |
| Agents | `core/agents/*.json` | Mission, inputs, outputs and skills of each role |
| Skills | `core/skills/`, `core/extensions/` | Procedures that a role opens when it needs them |
| Workflows | `core/workflows/entries.json` | The seven entry points, their phases and roles |
| Policies | `core/policies/` | Role capabilities and model tiers |
| Schemas | `core/schemas/` | Contracts for configuration, lockfile and records |
| Templates | `core/templates/` | Full and reduced specification folders |
| Scripts | `core/scripts/` | Gates, state, specification checks and the hook guard |
| CLI | `cli/` | Versions, installation and the entry to the scripts |
| Harness adapters | `adapters/` | Render provider files and read provider hook data |
| Hooks | `.claude/settings.json` in the project | Call `ai-dev` on harness events |

Adapters depend on the core. The core does not depend on an adapter.

### Parts that are not in the native path

`core/scripts/engine.py`, `reference_host.py`, `simulator.py`, `runner.py`, `approvals.py`, `epics.py`,
the other files in `core/workflows/` and `prototypes/e13/` belong to an earlier host-driven runtime. The
`/v2-*` workflows do not use that engine. It stays in the tree with its tests. `ai-dev run` reaches it in
simulation only.

`core/policies/roles.json` gives the capability text of each profile. The native hook does not read it. The
hook has its own rules in `core/scripts/guard.py`. `core/policies/models.json` describes model tiers. The
native path takes models only from your configuration.

## Project-owned and framework-owned files

| Owner | Files |
|---|---|
| Framework (tracked by digest) | `.claude/agents/v2-*`, `.claude/skills/v2-*`, `.github/agents/v2-*` |
| Shared | `.claude/settings.json`: the CLI owns only the hook entries that start with `ai-dev hook` |
| Project | `AGENTS.md`, `CLAUDE.md`, `.ai-dev/config.json`, `specs/`, your code |
| CLI | `.ai-dev/lock.json`, `.ai-dev/rollback.json` |

The CLI refuses to overwrite a file that it does not manage, or a managed file that you edited.

## Hooks

| Event | Effect |
|---|---|
| `UserPromptExpansion` | A typed `/v2-*` command starts, stops or resumes a run, or records an approval |
| `UserPromptSubmit` | A hint when a pasted `/v2-*` command did not expand |
| `PreToolUse` | Permits or refuses each tool call during a run |
| `PostToolUse`, `SubagentStart`, `SubagentStop` | Record role launches and confirm role reports |

## Persistent state and approval records

| Data | Location | Content |
|---|---|---|
| Run state | `.ai-dev-state/session.json` | Phase, roles, counters, findings, verification result |
| Verification log | `.ai-dev-state/verify.log` | Output of the project commands |
| Pull request body | `.ai-dev-state/pr-body.md` | Written by `flow deliver` from recorded facts |
| Approvals | `~/.ai-dev/approvals/` | One file for each project folder, outside the project |
| Release cache and pins | `~/.ai-dev/cache/`, `trust.json` | Verified release content |

Git ignores `.ai-dev-state/`. The run state is local to one checkout. A new session reads it, so resume
does not need the chat history. Approval records are bound to the folder path. A moved or copied project
needs new approvals.

## Specification-driven development

A specification folder has requirements in EARS sentences, acceptance criteria in Gherkin steps and a list
of scope paths. `ai-dev spec check` verifies the structure: identifiers, links, coverage and form. An agent
judges the meaning.

The approval is bound to a digest of the context, objectives, scope, scope paths, requirements, business
rules, acceptance and constraints. A change to one of these sections cancels the approval. The status, the
plan, the checklist and the evidence can change.

The status moves through `Draft`, `Refining`, `Approved`, `Implementing`, `Validating` and `Completed`.

## Progressive disclosure and context management

- A role profile is short. It lists skill files, and the role reads a skill only when it needs it. See
  [Skills](skills.md#progressive-disclosure).
- Entry skills name only the skills of the current phase.
- Optional extensions are installed only when the project selects them. `grill-me` is always installed.
- Each role starts in its own context with a brief: task, paths, rule IDs and expected result.
- State is on disk, not in the chat.

The content of a brief is a behavioral instruction. The hook enforces one case: the brief of one first
assessor must not contain the report of the other.

## Independent review

The reviewer is a separate role with no edit tools. The review result comes from its own report, which the
hooks record after the harness confirms the delivery. A review is valid only for the content that it read.
A later change makes it stale.

Independence means a separate context. It does not mean a separate person or a different model.

## Deterministic enforcement and behavioral instructions

| Enforced by code | Behavioral instruction only |
|---|---|
| Phase order through `flow next` | Order of work inside a phase |
| Write paths for each role and phase | Test-first work and code quality |
| Scope paths of the specification | The rule register and its completeness |
| Shell command list during a run | Meaning of requirements and review judgment |
| Typed approval bound to a digest | Controlled writing |
| Test commands run by the CLI | "Never merge" outside a run |
| Correction limits | Isolation of your test data |

The hooks are not an operating-system security boundary. See [Security](security.md).
