# T-01 inventory

Date: 2026-12-13. Start revision: `69d6f4b` or later specification commit on
`feature/v2-architecture` (code unchanged since `610fac2`). Companion: `b0c78fb`.

## Callers

| Module | Callers outside tests | Native v2 use |
|---|---|---|
| `core/scripts/runtime.py` | CLI, distribution, engine, approvals, host, broker prototype | Kept. State, schema, path safety, delivery checks |
| `core/scripts/flowpolicy.py` | engine, reference host | Kept. Git/GitHub allowlist, CI decision, snapshot delta, redaction |
| `core/scripts/engine.py` | reference host, simulator | Not on the native path. Kept for `ai-dev run --simulate` and fixtures |
| `core/scripts/reference_host.py` | broker prototype | Not on the native path. Optional, disabled for native sessions |
| `core/scripts/simulator.py` | `ai-dev run --simulate` | Fixture only. Never native evidence |
| `core/scripts/runner.py` | host, `tests/isolation` | Optional container isolation. Not mandatory |
| `core/scripts/approvals.py` | tests only | Optional signed approval for external hosts |
| `core/scripts/epics.py` | reference host | Optional. v2 uses `specs/` |
| `cli/launcher.py`, `prototypes/e13/broker_mcp.py` | `ai-dev run`, `doctor` | Not on the native path. Native broker launch stays refused |
| `adapters/render.py` | CLI, packaging | Kept and extended |

## Protected legacy surface

`plugins/`, `.claude-plugin/` and `scripts/usage-report.ps1` are locked by
`evals/baseline/legacy-lock.json`. No change is authorized.

## Baseline

| Check | Result |
|---|---|
| `python -m unittest discover -s tests/v2` (Windows, Python 3.13.15) | 314 run, 7 skipped, OK |
| `python scripts/legacy_guard.py check` | pass, 39 files |
| `python scripts/parity.py check` | 139 partial, 31 equivalent-unverified, 10 missing |
| GitHub Actions on the branch | success |

## Native Claude Code capabilities

Client 2.1.316 on Windows with Git Bash. Probes ran in a disposable project with
`--setting-sources project` and permission mode `acceptEdits`.

| Capability | Observed |
|---|---|
| Hook in skill frontmatter | Fires for the main session only. It does not cover subagent tool calls |
| `PreToolUse` in subagent frontmatter | Did not fire |
| `PreToolUse` in project `.claude/settings.json` | Covers main session and subagents; input has `agent_type`; `deny` holds |
| `SubagentStop` | Gives `agent_type`, `agent_id`, `last_assistant_message`, transcript path |
| `UserPromptExpansion` | Fires for a typed slash command with `command_name` and `command_args` |
| `UserPromptSubmit` | Also fires for machine messages (task notifications). Not proof of a human |
| Hook behaviour under `bypassPermissions` | NOT RUN. The session permission classifier refused the probe |

## Enforced and behavioural controls

| Control | Kind | Limit |
|---|---|---|
| Hook refuses a file tool call | Enforced by the harness | Only while the settings hooks are loaded and `ai-dev` runs |
| Hook refuses a shell command | Enforced for the Bash and PowerShell tools | A permitted project test command runs code with the user's rights |
| Subagent `tools` list | Enforced by the harness | Tool names only |
| Scope check of changed files at each gate | Deterministic check | Detects after the change |
| Role and skill instructions | Behavioural | Not a security boundary |
| Approval record outside the project | Process control | A process with the user's rights can edit it |

No operating-system sandbox is claimed.
