# My-Skills

My-Skills is a portable, specification-driven framework for software development with AI agents.
It gives an AI harness specialized agent roles, structured workflows, human approvals and
deterministic controls.

The current release of the framework is [v2.0.1](https://github.com/thalleslima8/my-skills/releases/tag/v2.0.1).
The only natively validated harness is Claude Code. The v1 plugin marketplace
[stays supported](#legacy-v1-compatibility).

## What is My-Skills?

My-Skills has two parts:

- **A process definition.** Eight agent roles, seven workflows, reusable skills, policies, schemas and
  specification templates. The canonical source is [`core/`](core/README.md).
- **A command-line tool, `ai-dev`.** It installs that process into your project from a pinned release,
  keeps the state of each run and checks the gates.

In daily work, you type a command in Claude Code, for example `/v2-task`. The harness runs the agents.
Project hooks call `ai-dev`, which refuses actions that the current phase does not permit. You approve the
specification, and you merge the pull request.

## Why My-Skills?

An AI agent is probabilistic. The same request can give a different result, and an instruction in a prompt
can be ignored. Some rules of a development process must not depend on that.

My-Skills separates the two kinds of work:

| Probabilistic (agents) | Deterministic (code) |
|---|---|
| Refine a request | Check the structure of a specification |
| Plan and write code | Refuse a write outside the approved paths |
| Judge tests and review findings | Run the project test commands and keep the exit codes |
| Write a pull request | Refuse delivery while a mandatory criterion has no passing result |

The deterministic side checks facts that it can observe: files, Git, commands, hook events and typed
approvals. It cannot check that an agent judged well. A passing gate is not a proof of correct software.

## Evolution from v1 to v2

v1 is a marketplace of Claude Code plugins. Its commands, agents and skills are instructions. v2 moves the
process into a harness-independent core and adds code that checks it.

| Topic | v1 (plugins) | v2 (framework) |
|---|---|---|
| Distribution | Claude Code plugin marketplace | `ai-dev` installs files from a pinned, verified release |
| Version per project | Not pinned | Pinned in `.ai-dev/lock.json`, with upgrade and rollback |
| Entry points | `/analyst`, `/arquiteto`, `/flow`, `/spike`, `/qa`, `/infra` | `/v2-spec`, `/v2-feature`, `/v2-task` and four more |
| Roles | 4 agents | 8 role profiles |
| Unit of work | Epics. `/flow` can run many epics in one pull request | One specification for each run |
| Project rules | `CLAUDE.md` and `docs/standards/` | `AGENTS.md`, `CLAUDE.md`, `docs/standards/` and ADRs |
| Controls | Instructions | Instructions and project hooks with gates |
| Run state | Epic checklists, branch and `.flow/` | `.ai-dev-state/` and approval records |

v2 does not replace v1 and does not convert an active v1 run. See [Migration](docs/migration.md).

## Core principles

1. **The specification comes first.** A change of product code needs an approved specification.
2. **A person approves and merges.** The framework has no command that merges. An approval record does not
   [identify the person](docs/governance.md#approval-records-and-human-identity).
3. **Review is independent.** The reviewer role runs in its own context and does not fix.
4. **Missing evidence is not a pass.** A gate stays closed when a result is absent or stale.
5. **Context is loaded when it is needed.** A role reads a skill only for the step that uses it.
6. **The project owns its rules and commands.** The framework does not know your stack.
7. **Limits are stated.** A control that does not exist is not claimed.

## Architecture

```mermaid
flowchart LR
  subgraph release["my-skills release (Git tag)"]
    core["core/: agents, skills, workflows,<br/>policies, schemas, scripts, templates"]
    adapters["adapters/: renderer"]
  end
  cli["ai-dev CLI"]
  cache["User home ~/.ai-dev<br/>verified cache, pins, approvals"]
  subgraph project["Your project"]
    files["Generated agents and skills (.claude/)<br/>Hooks in .claude/settings.json"]
    owned["Project-owned: AGENTS.md,<br/>.ai-dev/config.json, specs/"]
    state["Run state (.ai-dev-state/)"]
  end
  harness["AI harness (Claude Code)"]
  user(["You"])

  release -->|ai-dev fetch| cli
  cli --> cache
  cli -->|init, upgrade| files
  user -->|types /v2-* commands| harness
  harness -->|reads| files
  harness -->|hook events| cli
  cli --> state
  cli --> owned
```

Read [Architecture](docs/architecture.md) for each component.

## The role of the `ai-dev` CLI

`ai-dev` **does not run AI agents.** The harness runs them. The CLI does this work:

| Area | Commands |
|---|---|
| Installation and versions | `fetch`, `init`, `migrate`, `adapter add`, `check`, `upgrade`, `rollback`, `doctor` |
| Workflow state and gates | `flow status`, `flow next`, `flow verify`, `flow deliver`, `flow ci` and others |
| Specification checks | `spec new`, `spec check`, `spec digest` |
| Hook enforcement and approval records | `hook` (the harness calls it) |
| Project commands | `command` prints the configured argument list. `flow verify` runs the tests |

`ai-dev` uses the network in `fetch`, `upgrade --to`, `flow ci` and `flow rerun`. The last two use the
GitHub CLI `gh`. `ai-dev run` is a launcher for simulation only. Do not use it for real work.
The full reference is [cli/README.md](cli/README.md).

## Agent roles and responsibilities

| Role | Responsibility |
|---|---|
| Orchestrator | Orders the work and starts the other roles. It is your main session |
| Analyst | Specifies behavior, scope and acceptance |
| Architect | Designs interfaces, decides technical questions and plans slices |
| Developer | Implements one approved slice |
| Tester | Verifies the acceptance criteria |
| Infra | Prepares development and CI files. It does not deploy |
| Security | Reports defensive security findings |
| Reviewer | Reviews against the specification and the project rules |

Tools and participation for each role are in [Agents](docs/agents.md).

## Available workflows

Type each command at the start of an empty prompt in Claude Code.

| Command | Argument | Result |
|---|---|---|
| `/v2-spec` | The request | An approved specification. No product change |
| `/v2-feature` | An approved specification ID | Plan, implementation, verification, review, draft pull request |
| `/v2-task` | The task | A small change with a reduced specification |
| `/v2-bugfix` | The defect report | Diagnosis, specification, fix with a regression test, review |
| `/v2-review` | Optional base commit or branch | A review. No product change |
| `/v2-pr-feedback` | The specification ID of the pull request | Triage and resolution of comments |
| `/v2-resume` | None | The stopped run continues from its checkpoint |

Two more commands control a run:

- `/v2-approve <spec-id> <digest>` or `/v2-approve exception <rule> <reason>` records your approval.
- `/v2-stop` suspends a run. `/v2-stop abort` ends it.

```mermaid
flowchart LR
  spec["/v2-spec"] --> approve{{"You: /v2-approve"}}
  approve --> plan["Plan"] --> impl["Implement"] --> verify["Verify"] --> review["Review"] --> deliver["Deliver:<br/>draft pull request, CI"]
  review -->|blocking finding| impl
  deliver -->|CI failure| impl
  deliver --> merge{{"You: merge"}}
```

The diagram shows `/v2-spec` followed by `/v2-feature`. The fix loops have limits.
Read [Workflows](docs/workflows.md) for all phases.

## Prerequisites and quick start

You need:

- Git and Python 3.10 or newer.
- Claude Code.
- A `bash` shell on `PATH`. On Windows, use Git Bash.
- `ai-dev` on `PATH` of the shell that starts Claude Code.
- The GitHub CLI `gh`, signed in, for pull requests and CI results.

**1. Install the CLI** in a virtual environment:

```bash
python -m venv ~/.venvs/ai-dev
source ~/.venvs/ai-dev/bin/activate        # Git Bash on Windows: ~/.venvs/ai-dev/Scripts/activate
pip install "git+https://github.com/thalleslima8/my-skills@v2.0.1"
```

**2. Permit the release source** in `~/.ai-dev/sources.json`:

```json
{"sources": ["https://github.com/thalleslima8/my-skills"]}
```

**3. Fetch the release.** Run this in an interactive terminal:

```bash
ai-dev fetch 2.0.1 --source https://github.com/thalleslima8/my-skills
```

The command shows a commit and a content digest. Compare them with these values, then type the full commit:

| Release | Commit | Content SHA-256 |
|---|---|---|
| 2.0.1 | `e2f23a6de22dcd133db0ffe60458daa290b74951` | `d23ca5fd4cee6d96e4ba8f09cee90a9f68ffa816a0a90fbcb2bfe7f6f5e71e83` |

**4. Initialize your project.** The project must be a Git repository with at least one commit.

```bash
cd /path/to/project
ai-dev init --version 2.0.1 --source https://github.com/thalleslima8/my-skills --dry-run
ai-dev init --version 2.0.1 --source https://github.com/thalleslima8/my-skills
```

**5. Configure the test command** in `.ai-dev/config.json`. Change these two keys and keep the others:

```json
"commands": {"build": null, "lint": null, "start": null,
             "test": {"argv": ["python", "-m", "unittest", "discover", "-s", "tests"]}},
"testing": {"data": "synthetic"}
```

Set `testing.data` to `synthetic` or `disposable` only when the tests cannot reach production data.

**6. Apply, check and commit:**

```bash
ai-dev upgrade
ai-dev check
ai-dev doctor
git status --short
git add AGENTS.md .ai-dev/config.json .ai-dev/lock.json .claude/settings.json .claude/agents/v2-* .claude/skills/v2-*
git commit -m "chore: add my-skills v2"
```

**7. Start Claude Code** in the project from the same shell, and type a command.

Stage named files only. `.ai-dev/rollback.json` stays local. [Getting started](docs/getting-started.md)
explains each step.

## Practical usage examples

A small task:

```text
/v2-task Add an exclamation mark to the greeting in src/greet.py
```

The run writes a reduced specification. It then shows a `/v2-approve` line. You read the specification and
type that line. The run implements, verifies, reviews and commits.

A feature:

```text
/v2-spec Users can export their orders as CSV
/v2-approve 001-order-export <digest that the run shows>
/v2-feature 001-order-export
```

A review of your branch against `main`:

```text
/v2-review main
```

More examples, with bug fixes, pull request comments and resume, are in [Workflows](docs/workflows.md).
[End-to-end feature](docs/examples/end-to-end-feature.md) follows one feature from request to merge.

## Project configuration

| File | Owner | Purpose |
|---|---|---|
| `AGENTS.md` | You | Project conventions for the agents. `init` creates a short one if it is absent |
| `.ai-dev/config.json` | You | Release, adapters, commands, models, limits, extensions |
| `.ai-dev/lock.json` | CLI | Exact commit, content digest and managed files |
| `specs/<id>/` | You and the run | Specifications, decisions, plans and evidence |

Some keys in the configuration are accepted but have no effect in v2.0.1.
See [Configuration](docs/configuration.md).

## Supported AI harnesses

| Harness | Generated files | Hooks and workflows | Validation status |
|---|---|---|---|
| Claude Code | 8 roles, skills, `/v2-*` commands | Yes | **Natively validated** with limitations. Windows only. Linux has CI evidence only |
| GitHub Copilot | 8 read-only profiles and shared skills | No | **Not validated** (deferred) |
| Other harnesses | None | No | Not supported |

The native acceptance ran on the 2.0.0 release candidate. Version 2.0.1 has a smaller set of native checks.
The evidence is in [specs/evidence.md](specs/evidence.md) and
[specification 001](specs/001-spec-review-integrity/evidence.md).

## Version management

- Each project pins one exact version. A project never upgrades by itself.
- A release is a Git tag `v<version>`. The lockfile records the commit and the content digest.
- `ai-dev upgrade --to <version>` changes the pin. `ai-dev rollback` reverses the last change that the CLI made.
- Two projects can use two versions at the same time.
- The v1 plugins have separate version numbers (`workflow` 0.12.0).

See [Getting started](docs/getting-started.md#upgrade-and-roll-back) and the [CHANGELOG](CHANGELOG.md).

## Security model and limitations

During an active run, project hooks refuse actions: writes outside the phase and scope, shell commands
outside a short list, reads of credential files by name, and tools that the list does not know.

**The hooks are not an operating-system security boundary.** Note these limits:

- Outside an active run, the hooks refuse nothing. The exception is a run state file in a project where
  `ai-dev` cannot run: then every tool call is refused.
- `ai-dev flow verify` runs your project commands with your user rights.
- Approval records are not signed. A process with your user rights can create one, which includes the
  project commands that `flow verify` runs.
- Credential files are detected by name only.
- Not every policy has deterministic enforcement. Many rules are instructions only.

Read [Security](docs/security.md) before you use v2 on a project with sensitive data.

## Legacy v1 compatibility

The v1 plugins stay supported and unchanged:

```text
/plugin marketplace add thalleslima8/my-skills
/plugin install workflow@my-skills
```

The full documentation of commands, agents, skills, installation and licenses is in
[v1 plugin marketplace](docs/legacy/README.md).

## My-Skills and ai-starter-kit

| My-Skills | [ai-starter-kit](https://github.com/thalleslima8/ai-starter-kit) |
|---|---|
| The reusable engineering process and its enforcement | Project templates, conventions and onboarding |
| Roles, workflows, skills, gates, CLI | `CLAUDE.md` template, `docs/standards/`, project settings |
| Versioned and released | Copied into a new project, which then owns the files |

A consumer project pins and upgrades My-Skills independently of the template. The starter kit is optional.
Its default branch currently sets up the v1 plugin. Its v2 onboarding is in a
[draft pull request](https://github.com/thalleslima8/ai-starter-kit/pull/1) that is not merged.

## Documentation index

| Document | Content |
|---|---|
| [Getting started](docs/getting-started.md) | Install, initialize, upgrade, roll back |
| [Architecture](docs/architecture.md) | Components, state and context management |
| [Workflows](docs/workflows.md) | The seven workflows with examples |
| [End-to-end feature](docs/examples/end-to-end-feature.md) | One feature from specification to delivery |
| [Agents](docs/agents.md) | The eight roles |
| [Skills](docs/skills.md) | Skills, extensions and progressive disclosure |
| [Glossary](docs/glossary.md) | Framework terms |
| [Governance](docs/governance.md) | Approvals, gates, limits and evidence |
| [Configuration](docs/configuration.md) | `config.json`, project rules, extensions |
| [Migration](docs/migration.md) | From v1 to v2, and from 2.0.0 |
| [Security](docs/security.md) | Enforcement and limitations |
| [Troubleshooting](docs/troubleshooting.md) | Messages and recovery |
| [CLI reference](cli/README.md) | All `ai-dev` commands |
| [Full index](docs/README.md) | Specifications, decisions, evidence and history |

## Contributing

Read [CONTRIBUTING](docs/CONTRIBUTING.md). Repository content is in English. Do not edit generated provider
files. A person authorizes each merge.
