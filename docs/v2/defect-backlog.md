# Defect backlog

Known defects and gaps in release 2.0.1 and in this repository, found during the documentation and
language work. None is fixed by that work. Line numbers are those of the tree after that work.

**Severity:** High lets a documented control be bypassed. Medium weakens a control, breaks a flow or
breaks CI. Low is a cosmetic or consistency problem.

**Evidence:** *run* means reproduced by execution. *read* means found in the code only.

| ID | Severity | Defect | Evidence |
|---|---|---|---|
| D-01 | High | `flow verify` runs project commands without the guard, with the rights of the user. Code that a role wrote can change approval records, run state and hooks, and can run `git` or `gh` | run; `core/scripts/workflow.py:936-971` |
| D-02 | High | Approval records are not authenticated. Outside a run, `ai-dev hook command` records an approval from any JSON | run; `cli/ai_dev.py` (hook command) |
| D-03 | High | Commit protection checks the branch recorded for the run, not the checked-out branch. Without `origin/HEAD`, the default branch is guessed as `main` or `master` | run; `core/scripts/guard.py:364-367`, `workflow.py:104-115` |
| D-04 | Medium | A `/v2-task` request that restates the reduced specification creates an approval without `/v2-approve`. It is intended and documented; a maintainer should confirm the design | run; `core/scripts/workflow.py:255-278` |
| D-05 | Medium | A `TEST-B` exception lasts for the run and is not bound to content. The role chooses the failure class | run; `core/scripts/workflow.py:997` |
| D-06 | Medium | `flow` commands read `config.json` without validation. On Windows, a `.cmd` or `.bat` program runs through `cmd.exe` | run; `cli/project.py:36`, `core/scripts/workflow.py:946-962` |
| D-07 | Medium | `git add -A` can stage an untracked credential file that Git does not ignore | run; `core/scripts/guard.py` |
| D-08 | Medium | The hooks do not require the pull request body to be `pr-body.md`. `gh pr create --title --draft` probably passes the draft check | body: run; draft check: read; `core/scripts/guard.py:385-389` |
| D-09 | Medium | While a run state file exists, every tool call is refused if `ai-dev` is missing or the pinned release cannot load | run; `cli/ai_dev.py:466-470` |
| D-10 | Medium | `/v2-task` and `/v2-bugfix` do not ask for a push before `flow ci`. With no CI workflow, `flow ci` answers `continue` | read; `core/workflows/entries.json`, `core/scripts/workflow.py:1139-1141` |
| D-11 | Medium | The CI job compares the runner image pin with a moving tag, so each upstream rebuild fails CI | run; `.github/workflows/v2-validation.yml` |
| D-12 | Medium | The isolation test `read_host_kcore` fails on Docker Desktop (WSL2), with the old and the new image. It passes on the Ubuntu runner | run; `tests/isolation/probe.py:91` |
| D-13 | Low | `approvals.require_human`, `approvals.extra_deny`, `workflow.*` and `stack` are validated and not used | read; `core/schemas/project-config.json` |
| D-14 | Low | `flow verify` uses a default timeout of 900 s; `ai-dev command` prints 600 | read; `core/scripts/workflow.py:32`, `cli/project.py:70` |
| D-15 | Low | The mediation round count is reported by the model, and no command clears a blocker | run (count), read (blocker); `core/scripts/workflow.py:774-781` |
| D-16 | Low | The environment filter for project commands works by variable name. Scope checks skip ignored files and `specs/`. `.github/` and instruction files are writable when in scope | run (environment), read (rest) |
| D-17 | Low | `models.orchestrator` has no effect | read; `core/scripts/guard.py:595` |
| D-18 | Low | No root `LICENSE` file. `docs/v2/backlog.md` has unchecked epics after 2.0.x. DA-038 names `ai-dev usage`, which the CLI does not have. `core/README.md` names `broker*.py` files that do not exist | read |
| D-19 | Medium | v2 extensions name `/grill-me`; the v2 adapter installs the command as `/v2-grill-me` | read; `adapters/render.py`, `core/extensions/domain-modeling/SKILL.md` |
| D-20 | Low | `migrate-legacy-claude` lists `arquiteto` and not `architect` in one example. A test pins the digest of the file to a historical record | run; `tests/v2/test_legacy_patch_b1.py:207-212` |
| D-21 | Medium | A project agent named `planner` or `spike` takes the unqualified name of the `/flow` execution calls, so a project `spike` agent would write the code. The `architect` and `analyst` calls are qualified | read (architect case: run); `plugins/workflow/skills/flow-execution/SKILL.md` |
| D-22 | Low | The specification check reads English section headings and header fields only, and EARS and Gherkin words in English or Portuguese only | run; `core/scripts/specs.py` |

User-facing limits are described in [Security](../security.md) and [Governance](../governance.md).
