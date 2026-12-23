# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

Versions of this work: `workflow` plugin and marketplace 0.13.0, which the marketplace serves after the
merge; v2 core and CLI 2.1.0, which is not published until its tag exists.

### Upgrade notes

v2, after the tag `v2.1.0` exists. The CLI and the schemas do not change.

1. Install the `ai-dev` of 2.1.0.
2. In an interactive terminal, run
   `ai-dev fetch 2.1.0 --source https://github.com/thalleslima8/my-skills` and confirm the commit.
3. In the project, run `ai-dev upgrade --to 2.1.0 --dry-run`, then `ai-dev upgrade --to 2.1.0`.
4. Run `ai-dev doctor` and `ai-dev check`, then commit the changed files.

### Added

- Execution context for a native run (spec 002). `.ai-dev-state/owner.json` records the session that owns the run.
  The session that types a workflow command, or `/v2-resume`, owns it. Another session of the project keeps the
  ordinary permissions of the harness for local work (`docker`, `npm`, `func`) and is refused on the control set,
  the repository history, `ai-dev flow` and the launch of roles. A run without an owner file keeps the global guard.
  `session.json` and the schemas of the checkpoint do not change.
- A fingerprint of the control set. A gate refuses while a hook file, the approvals store, the checkpoint, the
  approved sections of the specification, the branch or HEAD changed outside the framework. `/v2-resume reconcile`
  accepts the change. This detects a change. It does not prevent one made by a program. See
  `docs/security.md#execution-context-and-its-limits`.

- Review of the final candidate (spec 004). A full specification is not approved until the Analyst and the
  Architect reviewed its exact baseline digest. A new `spec-review` phase follows `draft`. A review ledger
  (`<approvals key>.reviews.json`, next to the approvals store) holds one record of each role for a digest.
  The engine refuses the approval from the typed `/v2-approve`, from a direct call and from `ai-dev flow next`
  when a record is missing. A small change after a full review can use a delta review, with a closure that the
  engine computes. Approvals before this change stay valid and are not shown as reviewed. A run in the
  `spec-review` phase fails closed in 2.0.1. The ledger detects a change. It does not prevent one.

- Execution continuity (spec 005). The governing specification is pinned in `.ai-dev-state/baseline.json`, and a
  change blocks the gates until `/v2-resume reconcile`, with or without an owner file. A terminal run is archived
  once, with a lineage entry, before a new run starts. `/v2-resume adopt <archive>` classifies prior work as
  reusable, impacted, pending or unrelated and sets the original base, with no file change. Evidence records
  depend on the digest of each criterion. A register of human decisions (`decisions.json`) records an answer
  that arrives while a specialist runs, keeps receipt, delivery, acknowledgement and application as separate
  states, freezes an urgent decision at the next tool call of the role and blocks a report while a mandatory
  decision is not acknowledged. `/v2-approve decision <id> <class|waived|applied>` sets it. The files are not
  signed. The interruption of a running tool and a message to a running subagent are unsupported.

### Renamed

- v1 `workflow` plugin: `/architect` and the `architect` agent are the canonical names. `/arquiteto` and
  `arquiteto` stay as deprecated aliases with the same instructions until the next major version of the
  plugin. A rule that denies `arquiteto` does not deny `architect`: copy the rule. See the migration note in
  `docs/legacy/README.md`.

### Changed behavior

- v1 `/flow` calls `workflow:architect` and `workflow:analyst`. A project agent named `analyst` or
  `arquiteto` no longer replaces the plugin agent in `/flow`.
- The API client (`api` skill and the `local-api-client` extension) writes `ERROR:` instead of `ERRO:`.
  The exit code is still 2.
- The v2 `controlled-writing` skill writes in the language of the document or of the project, then
  English. It asked for English before.
- Shared extensions name `/architect`, `/flow`, `/spike` and `/analyst` as commands of the v1 plugin.

### Added

- User guides in `docs/`: getting started, architecture, workflows, agents, governance, configuration,
  migration, security, troubleshooting and a documentation index.
- `docs/skills.md`, `docs/glossary.md` and `docs/examples/end-to-end-feature.md`, and architecture
  principles with their limits.
- A v1 page, `docs/legacy/README.md`, with the marketplace documentation that was in the root README.
- An English language and naming policy in `docs/CONTRIBUTING.md`, and a language and naming audit with
  a rename inventory in `docs/v2/language-audit.md`.
- A test of component names and slash command references, `tests/v2/test_naming.py`.

### Changed

- The root README presents v2 as the primary subject.
- `cli/README.md` uses published versions and lists the `flow` and `spec` commands.

### Fixed

- `/v2-approve exception <rule> <reason>` recorded an approval that no gate used when the rule was a criterion ID,
  an unknown rule or a critical finding. The command now resolves the target first and refuses before it records
  anything. It names the blocked gate and the eligible rule IDs.
- A `TEST-B` exception is bound to the failure that was unclassified when it was made. A new failed
  `ai-dev flow verify` creates a new failure instance. A comment-triage exception covers the comment IDs of its
  record. Records of earlier versions keep exactly their present effect.
- `ai-dev flow status` lists the exception records of the run with their types and effect, and `status` and `next`
  give each blocked criterion its own state and evidence. They no longer suggest an exception or a reviewer rerun
  as a remedy for a criterion or a critical finding.
- `cli/README.md` said that the CLI creates no Git branch and that only `fetch` uses the network.
- `docs/v2/e15-contracts.md` said that `extensions` must be empty.
- This changelog had release links to tags that do not exist, and no note that 2.0.0 was published.

## [2.0.1] - 2026-12-18

A fix release for the v2 native Claude Code workflow. v1 plugins do not change.

### Upgrade notes

Run `ai-dev upgrade --to 2.0.1` to install the new hooks ([steps](cli/README.md#upgrade-from-200)).
Specification and evidence: `specs/001-spec-review-integrity/`.

### Fixed

- v2: in Claude Code `auto` mode the guard refused `SubagentHandback`, so role reports were lost and review
  results were never recorded. A report now counts only for the launch it belongs to and after the harness
  confirms its delivery.
- v2: simultaneous hook processes lost records of a run.
- v2 `/v2-spec`: empty or unrelated messages counted as assessments, evidence survived attachment and
  specification changes, mediation advanced without a comparison, and guidance did not mention `attach`.
- v2: a later review could lower or overwrite an open finding. A finding is now its ID, rule and location.
- v2: a delivery confirmation was accepted without a comparison of the delivered text.
- v2: an earlier reviewer result satisfied the gate while a later or parallel one was pending or withheld.
- v2: with parallel reviewers the last delivery decided the result, so a `pass` replaced a `fail`. The worst
  criterion result and an open finding now stay, in any delivery order.
- v2: `ai-dev doctor` did not report a missing or changed project hook (`project_hooks`).

### Added

- `ai-dev flow compare` and `ai-dev flow reassess`.
- A hint when a `/v2-` command does not expand (issue #3).

### Changed

- A role result of a 2.0.0 run does not satisfy a gate; launch the role again.
- A role result counts only from a role that the run launched.
- Install the `ai-dev` of the same release before you use an upgraded project: an older `ai-dev` does not
  know the new hook events.
- To go back to 2.0.0, move `.ai-dev-state/session.json` aside: 2.0.0 cannot read a run state that 2.0.1
  wrote ([steps](cli/README.md#upgrade-from-200)).

### Known limitations

- `ai-dev check` of 2.0.0 reports `ok` on an upgraded project.
- Simulated only: combined criterion results of parallel reviewers, a rejected content comparison, a
  pending or withheld reviewer, and a closure with a reused finding ID.
- The hint for a pasted command was not tested in the VS Code extension.
- A review launched after another result was recorded replaces that result.
- Specification 001 has an independent technical review, but no `/v2-approve` workflow approval.
- The 2.0.0 limitations stay.

## [2.0.0] - 2026-12-17

The first stable release of My-Skills v2. It changes the architecture: the process moves from
instructions in Claude Code plugins to a harness-independent core (`core/`), rendered into a project by
the `ai-dev` CLI from a pinned release, with hooks and gates that code checks. The code is the same as
the accepted candidate `v2.0.0-rc.1`.

### Highlights

- Eight agent roles and seven workflows, plus `/v2-approve` and `/v2-stop`.
- Approved specifications before product changes, and independent review before delivery.
- Per-project version pins with integrity checks, upgrade and rollback.
- Guide: [README](README.md).

### Compatibility and migration

- The v1 marketplace plugins stay supported. v2 is opt-in for each project and converts no v1 run.
- To add v2 to a project, read [Migration](docs/migration.md).
- A multi-epic run stays in v1 only.

### Known limitations

- Claude Code is the only natively validated harness. GitHub Copilot is deferred and not validated.
- The accepted limitations U-1 to U-5 are listed in [Security](docs/security.md#known-limitations-of-v2).
- The hooks are not an operating-system sandbox.

The entries below are the development record. They are written from the state before publication.
`v2.0.0` was published on 2026-12-17.

### Added

- v2 native Claude Code path: `/v2-spec`, `/v2-feature`, `/v2-task`, `/v2-bugfix`, `/v2-review`, `/v2-pr-feedback` and `/v2-resume`, plus `/v2-approve` and `/v2-stop`; project hooks for gates and role results; `ai-dev flow` and `ai-dev spec`; specification templates with EARS and Gherkin checks; typed approvals bound to a content digest; persisted limits and resume; token usage from transcripts. Evidence and limits: `specs/evidence.md`. The stable release `v2.0.0` is not published until the version change is merged and the tag is created.
- v2 (`core/`): the last four parity obligations that were missing now have code enforcement and tests (`evals/parity/obligations.txt`; `docs/v2/open-obligations.md` states the limits).
  - ROLE-04: the `record-decision` stage validates the new `decision-register` schema (`core/schemas/decision-register.json`). It refuses an empty register, duplicate decision IDs, a blank `settled_by` and a technical decision without a `test_strategy` (what is tested, the contract, the minimum mocks, the prevented behavior) (DA-019).
  - ROLE-10: a fifth composition, `task` (plan, implement-slice, review-full, delivery), started with `engine.begin_task_run` from a task text without an epic (DA-018). The run stores the task text and gives it to every stage as the `question` context, also after a resumed session. A stored run whose task text does not match its composition is refused. The `specify` stage must give acceptance criteria that validate as `requirements`; the run stores them, cannot leave `plan` without them, and every gate, a CI round included, must judge those same criteria.
  - ROLE-13: `ReferenceHost.run_tests` requires the long-running local services as an explicit list (`core/schemas/services.json`; `[]` declares none) and refuses the test run while a service started from another revision, before the last source change, or with a time without a time zone (`flowpolicy.stale_service_errors`, DA-020). V2 does not restart the service; the host operator does, and no role gets a process-kill operation.
  - PR-05: `engine.begin_feedback_run` requires a triaged fix request (`core/schemas/comment-triage.json`) with one entry for every pending comment (DA-021). `flowpolicy.flag_reply_text` quotes the contradicted rule and asks the user to reply `/flow confirm {rule ID}`; a flagged thread waits and is never applied as a `change`. A `contradicts-standard` item needs that confirmation and the rule ID and level of the flag. A thread whose flags disagree on the rule ID or the level is never applied. The pull request description sections, and the justification lines, count only as whole lines outside HTML comments and fenced code. A confirmed MUST contradiction stays a MUST exception at every gate of the run, so delivery needs authenticated approval; a confirmed SHOULD contradiction needs a justified deviation in the delivery facts and in the pull request description.
  - Skills: `mediate-decisions` and `plan-slices` ask for a test strategy per technical decision; `verify-acceptance` asks for fresh local services before any test; `review-change` triages every pull request comment and flags one that contradicts a register rule instead of applying it.
- v2 (`core/`, E12 step 2, host level; `ai-dev run` wiring pending, step 4): `ReferenceHost.begin_run` and `begin_task_run` start a run through `engine.begin_run` and `engine.begin_task_run` on start facts that the host reads itself through `run_vcs` (`git status --porcelain --untracked-files=all`, `git remote get-url origin`, `gh auth status`) and on the agent calls of the stored run. `epics.read_epics` reads `docs/epics/{state}/*.md` (title, `Depends on:` in plain, bold or list form and any letter case, unchecked items) and writes nothing; it refuses a link or junction in the path and a file over its 1,000,000-byte read limit. `ReferenceHost.ci_result` applies `engine.ci_transition` to the stored run and stores the decision for the run revision (`ci_decision` in `run.json`). `Simulator.ci_result` plays a scripted CI result, marked `simulated`.
- v2 (`tests/v2`, E12 step 2): a gate matrix (`docs/v2/evidence.md`, "Gate matrix") maps the review gate, the CI gate, stale and missing evidence, MUST approval, resume after a restart, the session limit and the bounded retries to positive and negative tests through `ai-dev run --simulate` or `ReferenceHost`. New cases: the review gate through the CLI, missing evidence at delivery, an approved exception of another rule, and a resume after a restart (a done stage, another role, another revision, a blocked run). The polish-round bound has no test: no code enforces it.
- v2 (`core/extensions/ef-migrations`, T-21, D4, DA-042): optional extension for EF Core migrations, adapted from `plugins/dotnet/skills/ef-migrations`. A project selects it in `extensions` and sets `scripts/ef_verify.py` as its `build` or `test` command. `ai-dev flow verify` then fails on a model change without a migration (`migrations has-pending-model-changes`), applies the migrations to a new SQLite file (temporary, or a path that Git ignores) with an explicit `--connection`, and runs the tests. The script never generates a migration. Unlike v1, a person generates migrations outside the run and updates the developer database. Tests: `test_extension_skills.EfMigrationsTest` (`dotnet` replaced by a recorder).
- v2 (`tests/native/`, T-24): fixture kit for native Claude Code runs. `setup_fixture.py` creates a disposable folder outside the repository with the candidate `ai-dev` in a virtual environment, a local mirror release with its tag, a user home that trusts that release, a local bare remote and a project for one run kind (`task`, `feature`, `pr`, `ci`, `starter`, `v1`). `gh_stub.py` is a simulated GitHub CLI for pull request comments and CI runs: it labels each answer as simulated and logs each call. The CI does not run the kit.

### Changed

- v2 version: `core/manifest.json` and the `ai-dev` package are `2.0.0`. Decision D11 accepted the validation pre-release `v2.0.0-rc.1` (commit `42075c9`) only; it did not authorize a final release, a merge or a further tag. The stable release needs a separate maintainer decision. The maintainer asked for the definitive tag and release notes in a session request on 2026-12-17; that request is not yet recorded as a decision in `specs/decisions.md`, and this changelog does not claim authorization beyond it. The `v2.0.0-rc.1` tag stays unchanged. The code is the same as that candidate; only the version metadata changes. Accepted limitations U-1 to U-5 (D11), v1 compatibility and the deferred GitHub Copilot validation stay unchanged.
- v2 (`core/skills/prepare-test-infra`, D3): Infra writes a settings or permission change as a proposal for a person to apply.
- v2 (`specs/legacy-reconciliation.md`, T-21): final rows for FLOW-06/07/08 (D2), ROLE-15 (D3, now `native gate`), EF-01 (D4, now `optional extension`) and USE-02 (D5); counts 57 native gate, 68 native instruction, 36 optional extension, 15 superseded, 4 v1 only.
- v2 (`core/`): `ReferenceHost.start_fix_round(actor, "ci")` needs a stored `fix-round` CI decision for the run revision, and the round consumes it (legacy CI-03, flow-execution E3.6). Before, a CI round opened with no CI result. `flowpolicy.git_errors` allows `git remote get-url origin`. `ReferenceHost.begin_composition` is for tests only.
- v2 (`core/`): the host start-fact Git commands carry `-c core.fsmonitor=false` (the only `-c` that `flowpolicy.git_errors` allows) and `--untracked-files=all`, so the clone's configuration cannot hide an untracked file or run its fsmonitor program; host commands get only the `HOST_ENV` variables (`gh` also `GH_ENV`); a simulated CI decision is stored with `"simulated": true` (`run.json`) and starts no CI fix round unless the host is built with `simulated=True`.
- v2 (E12 parity): an independent review (R1-R8) records one verdict per row of `evals/parity/obligations.txt` in `evals/parity/review.txt`. The review moved 10 rows to `missing`, 18 rows from `equivalent-unverified` to `partial` and 7 rows from `partial` to `equivalent-unverified`, and corrected the citations of 5 rows: FLOW-10 (destination and evaluation test; its verdict is a `citation corrected` gap, so the status stays `partial`), PLAN-07 (destination) and IMPL-15, REV-09, CI-03 (evaluation test); the last four keep their confirmed status. A ninth field, `native`, marks 130 rows that need native validation (step 4). `scripts/parity.py check` refuses a row without a verdict, a status that differs from its verdict and a `verified` native-required row.
- v2 (docs, E12 step 2): decisions DA-025 to DA-029 record the host-level run start, the host start facts and the `git remote get-url origin` allowlist entry, the CI result before a CI round, the parity verdict file, and the broker 64 KB edit restriction. The restriction is submitted for maintainer acceptance and is NOT accepted (`docs/v2/e13-threat-model.md`). `docs/v2/status.md` gains a "Step 2 result" section with the evidence level of each item, the 10 missing rows and the open items. No native validation ran.
- v2 (`core/`): `ReferenceHost.run_tests` requires the `services` argument, and `engine.begin_feedback_run` requires the `fix_request` argument.

### Fixed

- v2 (`core/scripts/guard.py`, T-13, DA-041): during a run the hook refuses a Grep whose folder holds a credential-named file that its `glob` or `type` does not leave out, and prints an exclusion glob that it accepts; a Grep outside the project or over more than 20,000 entries; a read through a link that resolves to a credential file; and patch output of `git show`, `git diff`, `git log -p` and `gh pr diff` that can print a credential file that Git tracks or once added (`--stat`, `--name-only` or an exclusion pathspec are accepted; `gh pr diff` needs `--name-only`). Before, only a tool call that named such a file was refused. `cli/README.md` and `specs/evidence.md` state the limits and a `permissions.deny` example that a person applies.
- v2 (`core/`): a CI fix round after a completed run cleared the completed state, so the delta review and the delivery gate run again on the corrected revision.
- v2 (`core/scripts/workflow.py`): a revision that changed no approved section, and whose approval still matches, returns to `Approved` when its run leaves the `specify` or `approval` phase. Before, it stayed `Refining`.
- v2 (`core/scripts/guard.py`, `core/scripts/flowpolicy.py`, DA-041): the hook reads Git and `gh` arguments as Git reads them (`flowpolicy.split_arguments`), so an option value such as the date in `git show --since --name-only` is not taken for an option. During a run it also refuses `git status -v`, `--check` lines, `git show --all`, a blob named by an object ID or a tag in `git show` and `git diff` (also with `--name-only`), every `gh pr diff` form other than `--name-only`, a `gh` flag with a value (`--name-only=false`, `--draft=false`). `gh api` is an allow list: REST `GET` of the pull request, its reviews, review comments and issue comments with paging fields only, and GraphQL review-thread reads and the one reply. The hook checks the GraphQL names outside strings only, so a reply body is free text. Review comment diff hunks are refused while Git tracks or once tracked a credential file. While such a file is known, Git patch output takes only commits, ranges of commits and paths after `--`. Before, a `rev:path`, a tree or a tag of a tree printed paths relative to that tree, and an exclusion of the full path did not leave them out. Differential tests run every allowed Git read form, and the tree and `rev:path` forms, with real Git.
- v2 (`ef-migrations`): `ef_verify.py --database` deleted any file that Git ignores, `.env` included. Now the name must end with `.ef-verify.db`, and an existing file must be empty or a SQLite database.
- v2 docs: `adapters/README.md` said that the Claude Code profiles are read-only; it now lists the tools of each role and the limits of the run-scoped hook. `mediate-decisions` stopped after four rounds; it now follows `limits.mediation` (default 2, PD-010). `implement-slice` no longer tells a role to apply a migration (DA-042). `review-change` describes the native triage of a comment that contradicts a rule. The `task`, `bugfix` and `pr-feedback` delivery steps commit the final specification status, as `feature` does.

## [0.12.0] - 2026-11-06

### Added

- `ste-writing` **skill** (`plugins/workflow/skills/ste-writing/`): ASD-STE100 Simplified Technical English for replies to the user and for prose written to files and pull requests. Twelve flags (V1 to V12: ambiguous word choice, present-perfect or complex tense, passive with an unclear actor, multi-instruction sentence, noun cluster over three nouns, dropped words, sentence over 20 words in a procedure or 25 in descriptive text, phrasal verb, nominalized action, semicolon, hedge stack, marketing adjective). Four modes: reply, rewrite (the rewritten text alone, no preamble, no mode announcement, no change summary, plus an optional one-line `Kept as-is:` note), file (final prose only in the file) and check (one line per violation, only on request). In an existing document it changes only the lines the change adds or edits. A Portuguese (pt-BR) adaptation gives the same twelve flags with Portuguese signals and examples; no official Portuguese STE exists, so it has no official dictionary, and the `Kept as-is:` label becomes `Mantido como está:`. It does not ship the ASD dictionary; a project can name a word list in its `CLAUDE.md`.

### Changed

- `/spike`, `/flow`, `/analyst`, `/arquiteto`, `/qa`, `/infra`: a "Prose — MANDATORY" section. Replies to the user are in STE, in the language the user writes in (pt-BR for a Portuguese user). Prose in a file follows the language of that document.
- `spike` command and agent: STE rule for the prose they write, and a new definition-of-done check **5.1 Prose** (fix rounds run it too). The agent reports the evidence under `Obligations`. The structured blocks that agents return to `/flow` are out of scope.
- `flow-execution`: the rule register gets the obligation `STE-1` (SHOULD) on every build, so the review gate checks the prose; the pull request description is written in STE.
- `humanizer` skill (adapted from [blader/humanizer](https://github.com/blader/humanizer), MIT; the `LICENSE` and attribution are kept). Modification in this version: a "Precedence over this skill" section. When `ste-writing` is in force, the humanizer runs only for its content patterns (§1 to §5, §12 to §18, §22 to §25), before the STE pass. Voice matching, varied sentence length, contractions, asides and its output format are suspended.
- `workflow` plugin version `0.11.0` → `0.12.0`; `writing` plugin version `0.2.0` → `0.3.0`; marketplace version `0.11.0` → `0.12.0`.

## [0.11.0] - 2026-10-15

Driven by the transcripts of three `/flow` runs on 0.10.0. The specialist rounds were cheap (about 20k tokens per call, under 1% of a run). The cost was the spike: each call ran 76 to 158 steps and reached 317k to 604k tokens of context, re-read on every step, and together the spike calls were 80–90% of every run. Two causes: questions surfaced only after the spike had explored for dozens of steps (one slice returned 7 questions after finishing 3 items, one of them an interface the epic's own checklist announced), and the rule "continue the same agent" resumed those large contexts for every answer, fix and polish round. Each call also re-read the standards files and the whole epic (about 40k tokens together), and the orchestrating session ran on the session's model. The changes follow what others report: plan before code and keep context use at 40–60% (HumanLayer's research/plan/implement), one bounded unit per fresh context with state in files (Anthropic's harness for long-running agents), a fresh implementer per task with questions answered before it starts and a model per role (obra/superpowers' subagent-driven-development), and a clarify step before planning (GitHub Spec Kit). The spike stays on `opus`: the savings come from smaller contexts, not from a cheaper implementer, because a bug that reaches the pull request costs more than the tokens a cheaper model would save.

### Added

- `planner` **agent** (`plugins/workflow/agents/planner.md`, `model: opus`, tools `Read, Glob, Grep, Write`, `maxTurns: 40`): `/flow`'s readiness step. Read-only on product code, it reads an epic's pending phases and the code they touch, writes a plan file (context map, decisions in force, slices, and per item the files, approach, tests and register rule IDs), and returns `READY` or `QUESTIONS` with every question the implementation would stop on — `question`, `divergence`, `interface`, `rule-change`, and exceptions to MUST rules.
- `flow-execution`: **E3.0 Readiness**. For an epic with more than 3 pending items, the planner runs before any spike call, and its questions are settled in one batch (one specialist round; `design-an-interface` for interfaces) and recorded as `DA-###` before the first slice. `/flow` appends `## Answers` to the plan.
- `flow-execution`: **run directory** `.flow/<run>/` at the repository root, excluded from git through `.git/info/exclude` (the project's `.gitignore` is not touched): the rule register, one `plan.md` and one `progress.md` per epic, briefs shared by several agents, and long logs. It survives a new session, so a resumed run reuses the plan and the progress file.
- `flow-execution`: **rule register built once per run** by a `sonnet` sub-agent, after the branch is created: one line per rule (ID, level, scope), obligations, glossary terms and ADRs in force. The planner, every spike and every review gate read it instead of the standards sources. It is rebuilt only when a source changed.
- `spike` agent: **context budget** — about 60 tool calls per call, then a `HANDOFF` at an item boundary; the plan as its map; the register instead of the standards files; the epic read in parts when long; command output kept under about 100 lines (long output to a file); targeted tests while working, the whole suite once. Every block starts with `Calls: {n}`.
- `spike` agent: **progress file** — one line per finished item and one entry per call, so a fresh call resumes from disk. Implementation notes, test lists and answers no longer go into the epic.
- `scripts/usage-report.ps1`: recognizes the `planner` and the register builder, and reports `PlannerCalls` per session.

### Changed

- `spike` agent: stays on `opus`, now implementing from the planner's plan, with `maxTurns: 120` and `autoCompactWindow: 200000` as safety nets. Input blocks `[PLAN]`, `[PROGRESS]` and `[REGISTER]` replace `[STANDARDS SOURCES]` and `[PREVIOUS SLICES]`; `HANDOFF` notes live in the progress file.
- `flow-execution`:
  - **Models:** the skill declares `model: sonnet`, so the orchestrating turn runs on `sonnet` whatever model the session started with; every agent call runs in the foreground, so the run stays one turn. The planner and the spike run on `opus`, since their output becomes code; the register builder, the specialists and the review and design sub-agents on `sonnet`.
  - **Slices:** one phase per slice; two or three phases together only when they add up to 6 pending items or fewer; a phase over 8 items is split (was: up to 3 phases or 12 items).
  - **Continue or start fresh:** `SendMessage` continues the spike only when its last block reported 40 tool calls or fewer; otherwise a fresh call with the full block reads the progress file. A call that ends without a block (including one stopped by `maxTurns`) gets a fresh call from the progress file instead of a resume.
  - **This session holds paths, not contents:** it never reads the plan, the progress file or the standards sources; a brief that goes to both specialists (or to the design sub-agents) is written once to a file; a CI log is saved to a file and only its failing part is read.
  - **Session budget:** 16 agent calls before the pause at an epic boundary (was 12), to leave room for the readiness calls.
  - E3.2 now settles both the planner's questions and a spike's `BLOCKED`; E3.3 resumes from the progress file; resume reuses the run directory.
- `code-review` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modification in this version: in gate mode the Standards sub-agent builds its register from the run's rule register, opening a source file only to quote a rule it reports or for a touched file no source covers; the delta gate takes its rules from the same register.
- `design-an-interface` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modification in this version: under `/flow`'s execution mode, two designs (house pattern, or common caller first when there is none, plus minimal), and a third (composition) only for a module shared across features; the brief is written once to a file. The module usually arrives from the planner, before any code.
- `/spike` command: a "Keep the session's context small" rule (epic and large files read in parts, the register instead of re-reading the sources, short command output, targeted tests while working and the whole suite once), and implementation notes go to the commit message instead of the epic — the same rules the `spike` agent follows.
- `/flow` command, `arquiteto` and `analyst` agents, `/infra`, `README.md` and `docs/CONTRIBUTING.md` describe the planner and the new run. `docs/CONTRIBUTING.md` gains "Keeping an autonomous run cheap" and the new numbers to compare.
- `workflow` plugin version `0.10.0` → `0.11.0`; marketplace version `0.10.0` → `0.11.0`.

### Upgrade notes

- A run leaves `.flow/` at the repository root, ignored only on that machine. It is safe to delete once the run's pull request is merged.
- Compare a run before and after with `pwsh scripts/usage-report.ps1 -Project <name> -Days 7`: `SpikeMaxCtxK` should stay under about 150k.

## [0.10.0] - 2026-10-10

Driven by the transcripts of real `/flow` runs. The spike was not called too often; the cost was the loop implementation → gate → fix → gate, which existed because the spike was judged against rules it had never been given. In one measured epic, two fix rounds for four findings in test fixtures and a changelog cost more input tokens than the implementation and its first gate together. Everything ran on the session's model, the spike received seven phases in one call and filled its context window, and the orchestrating session grew past 250k tokens.

### Added

- `spike` **agent** (`plugins/workflow/agents/spike.md`), `/flow`'s implementer in execution mode. It replaces calling a general-purpose sub-agent with the `/spike` command's file, which loaded every mode of the command on each call. It declares `model: opus`.
  - **Rule register before coding:** it reads the standards sources `/flow` passes (`CLAUDE.md`, `docs/standards/` by scope, the glossary as naming rules for code, tests, fixtures and docs, accepted ADRs, the `DA-###` in force, contributing guides, the pull request template) and lists every rule that binds the slice, obligations included.
  - **Definition of done before every `DONE`**, run over the whole change: rules by class (every occurrence, not the first), obligations present and consistent with the text around them, factual claims in docs, changelogs, comments and test names checked against the repository, acceptance items mapped to code and tests, leftovers, and the CI's own commands on the whole suite.
  - The `DONE` block carries the evidence: `Rules`, `Obligations`, `Claims`, `Gaps` and `Verify`.
  - Fix rounds of kind `review` are fixed by class of finding; a new kind, `polish`, takes the non-blocking findings, which the spike fixes or declines with a reason.
  - On a question it goes on with what does not depend on it and gathers every foreseeable question into one `BLOCKED` block. It never stages (`git add`, `git reset`, `git stash`): the index is `/flow`'s review snapshot.
- `flow-execution` **skill**: `/flow`'s execution mode, moved out of the command so a mediation session does not carry its rules. The `/flow` command loads it when a run starts (`user-invocable: false`; never started on its own).
- `scripts/usage-report.ps1` (PowerShell 7): reads a project's local Claude Code transcripts and reports, per session and per kind of sub-agent, the calls, the largest context reached and the input tokens spent; `-Detail` shows one session's context timeline and tool sizes. `README.md` and `docs/CONTRIBUTING.md` say what to compare before and after a workflow change.

### Changed

- `/flow` execution mode (now in the `flow-execution` skill):
  - **Models:** every call names its model or takes it from its agent definition, so a run no longer costs what the session's model costs. The session itself works on `sonnet`.
  - **Pre-flight:** a run starts in a session that carries nothing else (a session that already ran a mediation is refused unless the user says to run there). The standards sources are collected once per run and the verification commands are read from the CI workflows; both go to every spike call (`[STANDARDS SOURCES]`, `[VERIFY]`).
  - **Slices:** `/flow` decides how much the spike gets per call — at most 3 pending phases or 12 pending items — instead of leaving it to the spike's sense of its own context. Earlier slices' summaries go in `[PREVIOUS SLICES]`; the last slice writes the epic's commit message. `HANDOFF` stays as a safety valve.
  - **Continuing the same agent:** answers to a `BLOCKED`, review fix rounds and polish rounds continue the spike that did the work (`SendMessage`) instead of starting a new one from a cold context.
  - **Review gate:** `/flow` checks the `DONE` block's evidence before spending a review. The first gate reviews the whole epic; then `/flow` stages everything, and every later gate is a delta gate. Fix requests ask for a sweep by class. A finding in code the fix round did not touch is a late finding and never blocks.
  - **Polish round:** once per commit, after the gate passes, the non-blocking findings (MAY, baseline, Spec and claims, late findings) go to the spike before the commit, instead of going to the pull request and coming back as a comment round. What is declined or left open still goes to the pull request.
  - **Session budget:** at each epic boundary, 12 or more agent calls in the session pause the run for a new session to resume. A count replaces "when the session is heavy". A pull request comment round runs in a session of its own, and uses the comments as the gate's spec.
- `/flow` command: holds mode detection, mediation and the rules common to both modes, and loads `flow-execution` for a run. Code evidence for a mediation comes from a read-only sub-agent with a self-contained brief on `sonnet`, no longer from the `/spike` command's file. The "getting heavy" warning is decided by a count (12 agent calls or 3 trees), at the end of a point.
- `/spike` command: the "Mode: Epic implementation under /flow" section is gone (the `spike` agent replaces it). New mandatory "Rule register and definition of done" section, wired into epic implementation, direct implementation and bug fixes; the whole test suite replaces "or the affected subset".
- `code-review` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modifications in this version:
  - The Standards sub-agent reports violations by rule: one finding lists every location of that rule in the change.
  - The Spec sub-agent also reports **claims**: factual statements the change makes that the repository contradicts, with statements about external systems marked `unconfirmed`. The report gets a "Claims" subsection.
  - Both sub-agents are called with `model: "sonnet"` unless the user asks otherwise.
  - Gate mode: the standards sources come from `/flow` instead of being collected at every gate; a new **delta gate** for every gate after an epic's first (open findings confirmed across the whole change, new findings only in the delta, the Spec sub-agent only when there are Spec items to confirm, late findings never blocking); non-blocking findings go to `/flow`'s polish round before the pull request.
- `design-an-interface` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modification: the design sub-agents are called with `model: "sonnet"` unless the user asks otherwise.
- `arquiteto` and `analyst` agents: `model: sonnet` and `tools: Read, Glob, Grep`. They give opinions and write nothing, so they no longer inherit the session's model nor every tool.
- `conventional-commit` and `test-failure-triage` skills, `/infra`, `README.md` and `docs/CONTRIBUTING.md` refer to the `spike` agent where they described `/spike` as `/flow`'s sub-agent. `docs/CONTRIBUTING.md` gains "Keeping a command light" and "Measuring a workflow change".
- `workflow` plugin version `0.9.0` → `0.10.0`; marketplace version `0.9.0` → `0.10.0`.

### Upgrade notes

- A project without `docs/standards/` gives the gate only unlevelled rules, and every unlevelled documented rule blocks as "important". Writing the project's rules there with IDs and MUST / SHOULD / MAY levels makes the gate predictable.
- Ask `/flow` to implement in a new session, and start another one for the pull request comment round.

## [0.9.0] - 2026-10-03

### Added

- `/flow` **execution mode**, entered only on an explicit request to implement; mediation mode is unchanged and stays the default. The goal is to take the user out of the spike ↔ flow loop between planning and review.
  - **Scope and order:** with no argument, every epic in `in-progress/` and then in `backlog/`; with an argument, only the epics named. In-progress epics come first, then the backlog. Inside each folder, epics follow their declared dependencies (`Depends on:`), or, when none are declared, an ordering round with the architect and the analyst under the mediation round rules. The order is not submitted for approval; it goes into the pull request description.
  - **Pre-flight:** a clean working tree (or a run being resumed), `gh` authenticated, the default branch, and the CI triggers read from `.github/workflows/` as a fact: push CI, PR-only CI or no CI.
  - **Git:** one `flow/<yyyy-mm-dd>` branch from the default branch per run; one commit per epic, made by `/flow` (never by `/spike`) with a conventional-commit message whose body explains why, carries `Epic: {slug}` and records everything the pull request description needs from that epic (the `DA-###` with provisional ones marked, accepted SHOULD deviations, non-blocking findings and Spec findings); a push after each commit; never a force-push. A single pull request for the whole run, opened as draft on the first push when CI only runs on `pull_request` and marked ready at the end, or opened at the end when CI runs on `push`.
  - **CI:** validated after every push (`gh pr checks --watch` or `gh run watch`). A flaky or infra failure gets one re-run before it counts; a real failure goes to `/spike` with `test-failure-triage` and comes back as an extra `fix(...)` commit that references the epic.
  - **`/spike` as a sub-agent:** called with `spike.md` prefixed, the epic's pending phases, the `DA-###` in force and the answers to earlier blocks. It returns exactly one block: `DONE` (summary, tests, commit message), `BLOCKED` (questions of kind `question`, `divergence`, `interface` or `rule-change`, with context and `file:line`) or `HANDOFF` (at a phase boundary when its context is heavy). The epic's `- [x]` checklist is the source of truth for where to resume.
  - **Questions:** resolved with the architect and the analyst under the mediation rules (independent rounds, at most 1 counter-argument per question). A question is critical when it blocks the epic, is the user's to decide or is hard to reverse. A critical question without consensus stops the run. A non-critical one without consensus is decided by the area's specialist (architect for technical questions, analyst for functional ones) and recorded as a provisional `DA-###`, listed in the pull request for the user to confirm or revert.
  - **Frontend interfaces:** `design-an-interface` runs in `/flow`'s session (it spawns sub-agents, which `/spike` cannot as a sub-agent); the architect picks, the analyst validates, and the choice becomes a `DA-###`.
  - **Review gate:** `code-review` runs in `/flow`'s session for each epic before its commit, on `git diff HEAD` plus untracked files. Approval means the code follows the project's standards: a violated MUST rule blocks unless excepted by a `DA-###` or ADR citing the rule ID, and a violated SHOULD rule blocks unless the architect accepts the spike's reason. MAY findings, baseline smells, `not verifiable` rules and the Spec axis (information only) go to the pull request. Contested findings are arbitrated in one round (architect for standards, analyst for spec). At most 2 fix rounds per epic, counted separately for the review and for CI; the third failure stops the run.
  - **Single checkpoint:** with every epic committed and CI green, `/flow` opens the pull request (or marks it ready) and stops. The description carries the order and its reason, one commit per epic, the `DA-###` settled during the run with the provisional ones highlighted, justified SHOULD deviations, MAY and baseline findings, unverifiable rules, Spec findings and CI status.
  - **Comment rounds:** only when the user says so, never by polling. `/flow` fetches only the unresolved review threads (`gh api graphql` with `isResolved`), the review bodies and the general comments. `/spike` fixes, `code-review` runs again on the correction, and a comment that contradicts a project standard is flagged in its thread instead of being applied silently. Each round is one commit, then a push and a CI check, and `/flow` replies in each thread with the commit SHA without resolving it. The merge is the user's, and `/flow` ends when the user says the pull request is approved.
  - **Stop and resume:** epics already approved stay committed and pushed, and the stopped epic's partial work stays uncommitted in the working tree. `/flow` writes the open question into the epic as a pending decision and hands the user a brief. A new `/flow` request to implement, in a new session, rebuilds the state from the epics' checklists, the `flow/*` branch (including the epic commit bodies) and the open pull request, with no extra state file. In execution mode the "session is getting heavy" warning stops at an epic boundary and says so.
- `/spike`: a "Mode: Epic implementation under /flow" section, used only when `/flow`'s execution mode calls it, with explicit overrides. The call itself is the explicit request to implement. It still never commits or pushes, but now hands the message to `/flow`. Bug fixes and investigations need no confirmation. Interface choices, divergences, questions and category B rule changes go back as `BLOCKED`, the context warning becomes a `HANDOFF`, and it never runs `code-review` or `design-an-interface` (they spawn sub-agents).

### Changed

- `code-review` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modifications in this version:
  - `docs/standards/` at the project root is stated as the **primary source** of the review when the project uses that convention, and its format is documented: a `README.md` index with a table of file, prefix and scope (`GEN` general, `BE` backend, `FE` frontend, `API` REST, `DB` database); rules with stable IDs (`GEN-001`); MUST / SHOULD / MAY levels (DEVE / DEVERIA / PODE); the precedence order legal/security/compliance > `DA-###` and ADRs > `CLAUDE.md` > standards > idiomatic conventions; MUST exceptions recorded as a `DA-###` citing the rule ID; SHOULD deviations justified in the PR (and treated as `excepted` when reviewing a PR that justifies them); removed rules as `~~ID~~ (removed: reason)`. The report says when the project has no `docs/standards/`.
  - New **gate mode** for `/flow`'s execution mode: run in `/flow`'s own session, fixed scope (`git diff HEAD` plus untracked files), the epic as spec with no question to the user, findings numbered `F1…`, no closing question, and a `Gate` section with a pass/fail verdict. A violated MUST blocks unless excepted, a violated SHOULD blocks unless the architect accepted a reason, and MAY findings, baseline smells, `not verifiable` rules and the Spec axis never block. `/flow`'s limit of 2 fix rounds replaces "Do not loop" in this mode.
- `design-an-interface` skill (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT; the `LICENSE` and attribution are kept). Modification: an "Under /flow's execution mode" section. `/flow` runs the skill in its own session, the framing goes to the architect, `/flow` gives no recommendation, the architect picks, the analyst validates (one counter-argument, then the architect's choice stands as provisional unless the question is critical) and the choice is recorded as a `DA-###`.
- `conventional-commit` skill: states who runs the commit. The user does everywhere except in `/flow`'s execution mode, where `/flow` commits the message `/spike` wrote and adds to the body what the pull request description needs from the epic (decisions, accepted SHOULD deviations, non-blocking and Spec findings). The body lists the `DA-###` an epic commit applies.
- `test-failure-triage` skill: under `/flow`'s execution mode, category B goes back to `/flow` as a `BLOCKED` `rule-change` and is settled by the architect and the analyst like any other blocked question; category C in CI gets one re-run.
- `arquiteto` and `analyst` agents: they answer any `/flow` prompt that ends in a `[TASK]` in the format it asks for, which now covers ordering, blocked questions, provisional decisions, arbitration of contested findings, interface choice and validation, and rule-change checks. Their descriptions mention the execution-mode roles.
- `/infra`, `README.md` and `docs/CONTRIBUTING.md` describe the two `/flow` modes and `/spike` as `/flow`'s sub-agent.
- `workflow` plugin version `0.8.0` → `0.9.0`; marketplace version `0.8.0` → `0.9.0`.

## [0.8.0] - 2026-10-03

### Added

- `design-an-interface` skill in the `workflow` plugin, adapted for frontend modules from the upstream skill of the same name in [mattpocock/skills](https://github.com/mattpocock/skills) at `f958fa17c1b6` (MIT, Copyright (c) 2026 Matt Pocock), the last commit before upstream removed it (`c66bdee`) and absorbed its technique into `codebase-design` as `DESIGN-IT-TWICE.md`. The upstream `LICENSE` ships next to the skill.
  - Kept from upstream: "design it twice", requirements gathered first, 3+ parallel sub-agents each under a different constraint and forced to differ radically, designs presented one at a time and then compared in prose (simplicity, depth, general-purpose versus specialized, ease of correct use), no judging by implementation effort, and no implementation.
  - Taken from the successor `DESIGN-IT-TWICE.md`: a short framing of the problem shown to the user before the sub-agents start, invariants and error modes as part of the interface, and an opinionated recommendation (or hybrid) at the end.
  - Changed: scoped to frontend module interfaces (component props, children, slots and events; hook or composable arguments and return values; client stores; client API and data-fetching modules), with the "interface ≠ visual UI" distinction spelled out. It fires on its own when frontend work creates or changes such an interface and says why it skips otherwise (styling, markup, internal changes, private subcomponents, an interface already decided in a `DA-###`, an ADR or earlier in the session). Requirements are looked up in the callers and in existing modules of the same kind before asking. Every design is bound by the project's frontend rules (`CLAUDE.md`, `docs/standards/` by rule ID), and a design that breaks a mandatory rule is dropped. The sub-agent constraints are frontend ones (minimal interface, composition, common case first, house pattern / UI library idioms), each design states who owns accessibility, and the comparison adds accessibility, rendering cost, testability through the interface and fit with the codebase. Sub-agents may not edit files, invoke the skill or spawn agents. The chosen interface is restated as the reference for implementation, with an ADR offered through `domain-modeling` when the choice qualifies.

### Changed

- `/spike` gets a mandatory "Frontend interfaces" rule: before writing frontend code, it checks whether the work creates or changes a frontend module's interface and, if so, runs `design-an-interface` and implements only after the user picks a design — the one exception to "do not ask whether to start" in direct implementation. Wired into epic implementation, direct implementation and bug fixes (only when the fix has to change an interface).
- `workflow` plugin version `0.7.0` → `0.8.0`; marketplace version `0.7.0` → `0.8.0`.

## [0.7.0] - 2026-10-03

### Added

- `loop-me` skill in the `workflow` plugin, started only with `/loop-me [workflow]` (`disable-model-invocation`). Adapted from the upstream skill of the same name in [mattpocock/skills](https://github.com/mattpocock/skills) at `d81f3a183412` (MIT, Copyright (c) 2026 Matt Pocock), where it sits in the beta `in-progress` bucket. The upstream `LICENSE` ships next to the skill.
  - Kept from upstream: the loop lens, the vocabulary (trigger, checkpoint, push right, brief) used only when a workflow calls for it, "mandate nothing structural", the definition of done (an implementer agent could build the spec without a single question), and the workspace (`workflows/*.md`, `NOTES.md`), with the user's world interviewed first when `NOTES.md` is thin.
  - Changed: it runs on this plugin's `grill-me` (upstream `grilling` was merged into it), without `grill-me`'s docs mode, so it never writes the project's glossary, ADRs or code. It confirms the directory before creating the workspace, reads the existing state at the start of each session, writes each settled decision into the spec in the same turn, keeps unresolved questions in the spec as open so the next session resumes them, deletes or merges a spec only on the user's decision, and never commits. Files are written in the language of the session unless the existing ones use another.

### Changed

- `workflow` plugin version `0.6.0` → `0.7.0`; marketplace version `0.6.0` → `0.7.0`.

## [0.6.0] - 2026-10-03

### Changed

- `code-review` skill in the `workflow` plugin rewritten from a fixed checklist into a review driven by the repository's documented standards, adapted from the upstream skill of the same name in [mattpocock/skills](https://github.com/mattpocock/skills) at `d81f3a183412` (MIT, Copyright (c) 2026 Matt Pocock). The upstream `LICENSE` ships next to the skill.
  - Kept from upstream: two axes (Standards and Spec) in parallel sub-agents, never merged or re-ranked, with a worst issue per axis; the repository overrides the baseline; the Fowler smell baseline as labelled judgement calls; skipping what tooling enforces; failing on a bad ref or an empty diff before spawning anything; "no spec available" instead of inferred requirements.
  - Changed: the Standards sub-agent builds a register of every documented rule that applies to the touched files (`file:line` each) and reports each one as `ok` / `violated` / `not verifiable`; rules that require something (a test, a changelog entry, a doc update) count as violated when it is missing. Standards sources go beyond `CONTRIBUTING.md`/`CODING_STANDARDS.md` to the project's `CLAUDE.md` (read first, and it can point elsewhere), `docs/standards/` (the ai-starter-kit convention: its index is read first and only the files whose scope matches the touched code are used; rules are cited by their stable ID, their level — MUST/SHOULD/MAY or DEVE/DEVERIA/PODE — sets the severity, the declared precedence order settles conflicts, and a breach with a recorded exception such as a `DA-###` naming the rule is reported as `excepted`), nested `CLAUDE.md` files scoped to their subtree, `AGENTS.md`, accepted ADRs, the glossary, other agents' rule files and the PR template; conflicting sources are reported instead of resolved silently. Scope is not limited to a fixed point: a ref, a PR (`gh`), a path, or by default the working-tree changes or the branch against the default branch. Spec sources include the project's epics and `gh issue view`, with no dependency on `docs/agents/issue-tracker.md`. Both sub-agent briefs forbid invoking the skill again or spawning agents (the upstream fan-out bug) and editing files. Findings are verified against their citations before reporting. Severity is critical / important / improvement, taken from the rule's own wording. The previous checklist's error-handling, input-validation, sensitive-data, layering and test items join the baseline as hygiene checks.
- `/spike`'s code review flow now runs the `code-review` skill's process instead of its own steps.
- `workflow` plugin version `0.5.0` → `0.6.0`; marketplace version `0.5.0` → `0.6.0`.

## [0.5.0] - 2026-10-02

### Added

- `grill-me` skill in the `workflow` plugin, started with `/grill-me [docs | no-docs] [topic]` or by `/flow`; its description tells Claude never to start it on its own. It merges `grill-me`, `grill-with-docs` and `grilling` from [mattpocock/skills](https://github.com/mattpocock/skills) at `d81f3a183412` (MIT, Copyright (c) 2026 Matt Pocock); upstream, the first two are one-line wrappers around `grilling` and `domain-modeling`. The upstream `LICENSE` ships next to the skill.
  - Kept from upstream: the design tree worked in rounds (the whole frontier per round, numbered, with a recommended answer), facts looked up through sub-agents without blocking the rest of the round, decisions left to the user, and no action before the user confirms the shared understanding.
  - Changed: one skill with two modes instead of two skills. Docs mode (applies `domain-modeling`) is picked automatically inside a repository and plain (stateless) mode outside one, announced in the first round; `docs` / `no-docs` override it. Questions are asked in the user's language. The skill pushes back once on an answer that looks wrong, keeps "I don't know" as an open decision, sends ungrillable questions to a throwaway prototype (`/spike`), proposes splitting when the scope keeps growing, honors a "one question at a time" rule from `CLAUDE.md`, and never commits. `disable-model-invocation` is not set, so a command can run it; when one does, the command's scope and next step win.
- `domain-modeling` skill in the `workflow` plugin, adapted from the upstream skill of the same name. It triggers on its own when terms are being challenged or defined, when `GLOSSARY.md` is edited, or when an ADR is recorded. `GLOSSARY-FORMAT.md` and `ADR-FORMAT.md` are kept from upstream. Changes: the project's `CLAUDE.md` can name other locations for the glossary and ADRs; read-only personas (`/analyst`, the agents) only propose terms and ADR candidates, and sessions that write docs record them; ADRs are linked both ways to the `DA-###` decisions of `/arquiteto` and `/flow`; files are never committed.

### Changed

- `/flow` now runs on `grill-me`'s design tree, with the specialists (not the user) answering the rounds. Each round puts the whole frontier to the architect and the analyst independently, with a one-line-per-decision `[SETTLED SO FAR]`, since agents keep no memory. The cross-check and the single counter-argument now apply per question (the counter-argument batched in one call per agent). Converged answers settle; a question still diverging after the counter-argument, or one that is the user's alone (goal, priority, budget, acceptable risk, business approval), is parked for the user. The user is asked mid-tree only when a parked question blocks the whole frontier; everything else comes at the end in one summary (consensus + what needs their decision + glossary terms + ADR candidates). Limit of 4 rounds per point, after which `/flow` proposes splitting. Consensus terms go to the glossary through `domain-modeling`, and when formalizing an epic `/flow` offers an ADR for each qualifying `DA-###`.
- `arquiteto` and `analyst` agents: when the prompt is a `/flow` question round, they answer per Q number in the requested format instead of their document/epic format; the architect marks ADR candidates, the analyst proposes canonical terms.
- `/arquiteto` reads the project's glossary at start-up and applies `domain-modeling` (glossary terms, ADRs for qualifying `DA-###` decisions).
- `/analyst` challenges the language against `GLOSSARY.md` (now the one repository file it may read, along with ADR titles) and lists settled terms and ADR candidates in the epic draft for `/flow` to record.
- `workflow` plugin version `0.4.0` → `0.5.0`; marketplace version `0.4.0` → `0.5.0`.

## [0.4.0] - 2026-09-20

### Added

- `api` skill in the `workflow` plugin — an exploratory, Postman/Insomnia-style HTTP client driven by Claude, ported from a project-local skill and made stack-agnostic. A stdlib-only Python runner (`skills/api/scripts/api.py`) builds, authenticates, sends, saves and replays requests; project state lives in `.claude/api/` (`config.json`, `env.local.json`, `requests/`, `.last/`). It complements `/qa` (no verdicts, no reports) and never fixes code (that stays with `/spike`).
  - Commands: `init`, `send`, `run`, `list`, `show`, `env show|set`, `history`, `host status|restart|logs`, `seed`.
  - Behavior kept from the original: `{{name}}` / `{{name|default}}` / `{{$guid}}` / `{{$now}}` substitution that refuses to send a missing variable (and omits a lone optional `{{name}}` in a query value), 2xx-only `--capture` with a mini-JSONPath, secret-free `--save`, output truncation with `--full`, `Retry-After`, `.last/` and `history.jsonl`, key-based secret masking, local-only guardrail with `--allow-remote`, `env.local.json` mode 600, outdated-host warning, exit code 2 with `ERRO: ...` for usage/environment errors.
  - What used to be hard-coded is now configuration in `config.json`: `baseUrl`, `localHosts`, an `auth` map with `defaultAuth`, a `host` block (`cwd`, `start`, `healthUrl`, `processPatterns`, `sourceGlobs`, `sourceIgnore`, `startTimeoutSec`) and a `seed.command` hook that the project provides. The project root comes from `--root`, then `CLAUDE_PROJECT_DIR`, then the nearest `.claude/` or `.git` above the current directory.
  - `init` creates `.claude/api/`, proposes a `host` block from the detected stack (`host.json`, a web `*.csproj`, or a `package.json` `dev` script), updates `.gitignore` idempotently, never overwrites `config.json` without `--force` and leaves an existing `requests/` and `env.local.json` untouched.
  - Hardening over the original: sensitive query-string parameters are masked in the printed URL, in `.last/` and in `history.jsonl`; `--timeout` (default 60 s); redirects are shown but never followed, so a 3xx cannot bypass the local-only guardrail; the saved PID (and its process group) is stopped first, with the PID re-checked against the command line before it is killed, and `processPatterns` as backup; a Windows `taskkill` fallback; `--save` refuses names that escape `requests/` and warns about secret-looking fixed values; `env.local.json` is created with mode 600 from the start; `seed` refuses a non-local `baseUrl` before running the hook and refuses a non-local `baseUrl` in its output.
  - The masking pattern also matches `api-key` (so an `X-Api-Key` header or query parameter is covered), not only `apikey` / `api_key`.
  - Tests (`skills/api/tests/`, stdlib `unittest`): unit tests plus end-to-end tests against a local `http.server`. Run with `python3 -m unittest discover -s plugins/workflow/skills/api/tests -v`.
- `docs/CONTRIBUTING.md` — how to run the tests of a skill that ships code.

### Changed

- `workflow` plugin version `0.3.0` → `0.4.0`; marketplace version `0.3.0` → `0.4.0`.

## [0.3.0] - 2026-09-20

### Added

- `migrate-legacy-claude` skill in the `workflow` plugin — a procedure for moving a project that already has its own `.claude/` (local commands and rules) onto the my-skills plugins. Inventory of every `.claude/` and CLAUDE.md, classification of each local command (A direct equivalent / B partial equivalent / C no equivalent, compared by responsibility, not file name), extraction of the project-specific parts of B commands into the project's `CLAUDE.md` (created from the ai-starter-kit template if missing), then backup, removal of A/B commands, and a non-destructive merge of the marketplace and plugin declarations into `.claude/settings.json`. Always shows a dry-run report and waits for confirmation before any write; C commands are never removed.

### Changed

- `workflow` plugin version `0.1.0` → `0.3.0`; marketplace version `0.2.0` → `0.3.0`.

## [0.2.0] - 2026-09-20

### Added

- `writing` plugin with the `humanizer` skill, adapted from [blader/humanizer](https://github.com/blader/humanizer) v3.0.0 (MIT, Copyright (c) 2025 Siqi Chen). The skill text is kept as upstream; changes are limited to the frontmatter (`upstream` and `upstream-version` metadata instead of `version`) and an attribution line in the "Source" section. The upstream `LICENSE` ships next to the skill.

## [0.1.0] - 2026-09-20

### Added

Initial migration of the command set that lived in `limaj-framework` (`.claude/commands/` and `template-backend/.claude/commands/`) into this repository, decoupled from any specific product and distributed as a plugin marketplace. All content is written in English.

**`workflow` plugin:**
- Commands: `analyst`, `arquiteto`, `flow`, `spike`, `qa`, `infra` — migrated with new frontmatter; `arquiteto`, `infra` and `spike` rewritten to remove product coupling (see "Changed" below); `flow` rewritten to call `arquiteto`/`analyst` as agents instead of reading the command `.md` as a prompt prefix.
- Agents: `arquiteto`, `analyst` — new, extracted from the persona of the commands of the same name, callable via `subagent_type` from `/flow`.
- Skills: `test-failure-triage`, `code-review`, `conventional-commit` — new, extracted from logic that used to be hardcoded inside the original `spike.md` and that now triggers by context, not only when someone types a command.

**`dotnet` plugin:**
- `ef-migrations` skill — new, isolates the rule of applying every EF Core migration to the local database in the same turn it is created (previously hardcoded inside the original `spike.md`).

**Repository:**
- `.claude-plugin/marketplace.json` and one `plugin.json` per plugin.
- `docs/CONTRIBUTING.md` — when to create a command vs. an agent vs. a skill.
- `README.md` — what the repo is, how to install, how to version.

### Changed (product decoupling)

- `spike.md`: the fixed security checklist (ownership via a product-specific identity gateway, BOLA, a product-specific function runner) and the migration rule with hardcoded project paths were replaced by: "apply the security checklist and migration conventions described in the current project's CLAUDE.md; if missing, warn and ask". The test-failure classification protocol and the review checklist were extracted into skills.
- `arquiteto.md`: the fixed infrastructure cost section (consumption plan, free tiers of one specific provider) and the fixed test pyramid (specific framework/mocks) were replaced by references to the project's CLAUDE.md.
- `infra.md`: removed all canonical/mirror copy logic and the sync script (it no longer exists — commands now come from the plugin, not duplicated in the project repo). Responsibility redefined as: project scripts, devcontainer, local tooling and the project's own `.claude/settings.json` — never the contents of installed plugins.
- `flow.md`: the mechanism of "read `arquiteto.md`/`analyst.md` with Read and use it as a prompt prefix" was replaced by direct `Agent(subagent_type: "arquiteto")` / `Agent(subagent_type: "analyst")` calls. The mediation logic (independent opinions, cross-check, one counter-argument round, escalation, epic formalization) is unchanged.
- `analyst.md`, `qa.md`: migrated with minimal adjustment — they were already generic enough.

[Unreleased]: https://github.com/thalleslima8/my-skills/compare/v2.0.1...HEAD
[2.0.1]: https://github.com/thalleslima8/my-skills/releases/tag/v2.0.1
[2.0.0]: https://github.com/thalleslima8/my-skills/releases/tag/v2.0.0
[0.12.0]: https://github.com/thalleslima8/my-skills/tree/v0.12.0
[0.11.0]: https://github.com/thalleslima8/my-skills/tree/v0.11.0
[0.10.0]: https://github.com/thalleslima8/my-skills/tree/v0.10.0
