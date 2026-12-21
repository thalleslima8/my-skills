# Plan

Spec: 002-workflow-context-isolation, approved at digest fb2230b42caec5f0b0354ed51bcca8b54c73026ae37203a1962697390b341777 (DEC-002-12). This plan narrows nothing and adds nothing to the approved scope paths. Technical details below are reversible and are recorded as DEC-002-13 to DEC-002-18.

## Facts from the code and the native harness

- `guard.pre_tool` applies to every tool event while `session.json` is active (guard.py:102). `guard.command` runs on the typed command (`UserPromptExpansion`, `command_name`) and passes `session_id` to `workflow.start`, `approve_spec` and `approve_exception`. `suspend` and `resume` take no session (guard.py:650-655).
- All framework writers go through `workflow.save` under `locked` (`@transaction`). `runtime.py` stays unchanged: the owner file is read and written by `workflow.py` with `atomic_write`.
- Native probe (real Claude Code 2.1.352, disposable project, hooks that log stdin): a typed `/v2-resume reconcile` fires `UserPromptExpansion` with `expansion_type: slash_command`, `command_source`, `command_name`, `command_args` and `session_id`. A model-initiated `Skill` call of `v2-resume` fires `PreToolUse` (tool `Skill`) and no `UserPromptExpansion`. So a model cannot bind or take over ownership through the Skill tool. Two `claude -p` processes have distinct `session_id` values.

## Design

### Owner file (`.ai-dev-state/owner.json`, schema `core/schemas/owner.json`)

`{version, run_id, revision, owner{session_id, bound_by, bound_at}, owners[{session_id, bound_by, bound_at, ended_at, ended_by, open_tickets}], fingerprint{checkpoint, files, approvals, spec, branch, head, allowed_commits}, reconciled[{at, by, paths}]}`.
`additionalProperties: false`. `revision` counts ownership changes only. It is read by `read_owner`, which returns `None` for a missing, unreadable, schema-invalid or other-run file, so the context is `unknown` (today's guard).

### Context resolution (`workflow.context_of(root, state, event)`)

`unknown` when there is no valid owner file, or the event has no `session_id`. `owner` when `session_id` equals the owner. Otherwise `foreign`. A run without an owner file keeps today's behavior in every session, including typed `/v2-approve` and `/v2-stop` (DEC-002-13: AC-042 "unknown" means an owner is recorded and the session id is missing or different; a legacy run is not refused more than today).

### Binding and takeover

- `start(..., session_id)` binds the owner when `session_id` is present and the command came as `slash_command` (item 4). `resume(root, *, session_id, observed_revision, reconcile)` binds or takes over. The handler reads `observed_revision` before it takes the lock; inside the lock a different revision refuses with "the ownership changed", so exactly one of two racing takeovers wins (AC-043).
- A takeover appends the previous owner to `owners` with `ended_by` and the call ids of its open tickets. Those tickets stay bound to the old `session_id` and cannot be adopted (delivery.py bind and handback check the session).
- Item 2: an event with `agent_type` that starts with `v2-` from a session that is not the owner is denied in full. A role of a previous owner therefore gets no `foreign` freedom and no role authority after a takeover.

### Fingerprint, drift and reconciliation (item 1)

- Components: `checkpoint` (digest of `session.json` bytes as last written by the framework), `files` (digest of each file that matches `PROTECTED`, except `.git` and `.ai-dev-state`), `approvals` (digest of the approvals store, or `absent`), `spec` (approved baseline digest of the run's spec for entries other than `spec`), `branch`, `head`.
- Every component has exactly one legitimate writer that updates only that component after it verified it: `save` updates `checkpoint`; `approve_spec` and `approve_exception` update `approvals`; `branch` updates `branch` and `head`. A guard-allowed `git commit` of the owner increments `allowed_commits`, and `head` may advance by at most that many commits that descend from the recorded one. No writer re-reads the disk to re-baseline another component. Only `start` and an explicit reconciliation take a full new fingerprint.
- `save` refuses when the checkpoint digest on disk differs from the recorded one (forged or replaced checkpoint). `require_clean` compares all components and refuses with the changed paths. It runs before `advance`, `deliver`, `approve_spec`, `approve_exception`, `verify`, `branch` and `resume`. `status` reports `drift` and the paths.
- Reconciliation is the typed `/v2-resume reconcile` in the owner session. It shows the changed paths when `reconcile` is absent, and with `reconcile` it records `{at, by, paths}` and takes a new fingerprint. No new slash command is added (adapters stay out of scope).

### Foreign rules (`guard.foreign_reason`)

- Write tools: deny a path in `PROTECTED`, `SECRET_FILE`, `specs/`, the approvals store (resolved under `AI_DEV_HOME`) or the approved scope paths of the run.
- Read tools: the existing `read_reason`.
- Bash: the command is split into simple commands at `; & | ( )`, newlines, `$(` and backticks, and `sh -c`, `bash -c` and `eval` payloads are scanned again. Wrappers (`sudo`, `env`, `command`, `exec`, `time`, `nohup`) and a path or `.exe` suffix are removed. For `git`, `gh` and `ai-dev` the rules below apply. For a file-printing program (`cat`, `type`, `head`, `tail`, `less`, `more`, `sed`, `awk`, `grep`, `rg`, `findstr`, `Get-Content`, `od`, `xxd`, `strings`, `base64`) an argument that names a credential file is denied. Every other program follows the ordinary permissions of the harness (no allowlist, no classification by name).
- Item 3 (read-only operations): git global options (`-c`, `-C`, `--git-dir`, `--work-tree`, `--exec-path`, `--namespace`, `--super-prefix`, `--config-env`) are denied; only `--no-pager` and `--no-optional-locks` pass. The allowed subcommands are `status`, `diff`, `log`, `show`, `rev-parse` and `branch --show-current`. Each has an explicit allowlist of options. Any other option is refused, which covers `--output`, `-o` and its abbreviations, `--ext-diff`, `--textconv`, `--open-files-in-pager`, `--exec`, and `status -v`. The existing `patch_reason` is applied for patch output. `gh` runs only an allowlist of read-only subcommands, `gh api` only a GET without `-f`, `-F`, `--field`, `--raw-field`, `--input` or `-X` other than GET. `ai-dev` runs only `flow status`, `check`, `--version` and `--help`.
- `Agent` or `Task` with `subagent_type` that starts with `v2-` is denied. The foreign denials hold in every `permission_mode`.
- Typed commands: when an owner is recorded, `/v2-approve`, `/v2-stop` and a workflow start from a session that is not the owner (or has no session id) are refused with the `/v2-resume` hint.

### Native identity and human origin (item 4)

Identity is only `event["session_id"]`. A typed command counts only when `hook_event_name` is `UserPromptExpansion` and `expansion_type` is `slash_command`. When the harness does not attest the type, the command runs as today but binds no owner and takes no control. NH-4 records the Skill-tool negative. If a harness version fires the expansion event for a Skill call, `Skill` joins the foreign denials and the owner rule rejects `expansion_type` other than `slash_command`.

### Documentation (item 7)

`docs/security.md` gains a section "Execution context and its limits" with the prevention table and the residual risks of the spec (arbitrary programs, coordinated rewrite, credentials and logs, `local.settings.json`, ports and containers, `session_id` trust, TOCTOU, suspended run). Detection is never described as prevention. `docs/troubleshooting.md` gets the refusal messages and `/v2-resume reconcile`. `CHANGELOG.md` gets one entry.

## Test strategy (item 6)

TDD, synthetic events, temp git projects, in `tests/v2/test_context_isolation.py`. One group per AC: AC-035 (foreign docker/npm/func/read/stop and byte-identical checkpoint and owner file), AC-036 (owner and roles unchanged, also after a handoff), AC-037 (write tool, git, ai-dev, Agent, credential reads; drift after an arbitrary file change; forged checkpoint; forged owner file; deleted owner file), AC-038 (no self-declared switch, pasted text, model emitted text), AC-039/040 (no executable classification, fingerprint, branch and HEAD drift, commit allowance, no silent re-baseline), AC-041 (no session id, no owner, run id mismatch, corrupt owner file), AC-042/043 (takeover, history, tickets not adopted, role of the previous owner denied, race with two threads, typed commands refused), AC-044 (a 2.0.1 `session.json` schema accepts a checkpoint with an owner file next to it, legacy checkpoint unchanged, full existing suites). Option tests are parametrized over the write-capable options of git (`--output`, `--out`, `-o`, `--ext-diff`, `-c`, `-C`, `--git-dir`). Existing tests are not weakened; a change of an existing assertion needs a recorded classification.

## Native-harness evidence (item 5)

A script `tests/native/` is out of scope, so the procedure and raw logs go to `evidence.md`. A disposable git project outside the repository gets the hooks of this branch (the `ai-dev hook` entries or a logging wrapper that calls `guard` directly from this checkout), synthetic stand-ins for docker, npm and func (shell scripts on PATH that write a marker and bind nothing), and real `claude -p` processes with distinct `session_id` values. NH-1 to NH-5 run as real sessions and the logs are summarized in `evidence.md`. Anything that cannot run is reported as open.

## Slices (dependency order)

1. Owner file, schema, `read_owner`, `context_of`, bind at `start` and `resume`, `save` checkpoint check (AC-041, AC-042, AC-043, AC-044).
2. Fingerprint, `require_clean`, gate wiring, `/v2-resume reconcile`, `status.drift` (AC-037, AC-040).
3. Guard: context dispatch, foreign rules, shell scanner, option allowlists, role events of a previous owner, typed command refusals (AC-035 to AC-039).
4. Docs, CHANGELOG, evidence, native-harness run, independent review of the exact revision, one fix round, draft PR.
