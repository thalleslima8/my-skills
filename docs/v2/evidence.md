# Validation evidence

This is draft verification, not release acceptance. The planned delivery gate
still requires native provider validation for unattended execution.

## Current counts (CI run 48896537895, `f1ef3bf`)

- Portable suite (`tests/v2`): 286 tests, OK, 2 skipped, on Ubuntu 24.04 and
  on Windows 2025. I did not record which two tests were skipped on each OS.
- Legacy HTTP helper: 147 tests, OK; 9 skipped on Windows, none on Ubuntu.
- Jobs `runner-isolation` and `packaged-entry-point` (Ubuntu, Windows) passed.
- Counts in the sections below come from earlier batches and are kept as
  history. Where they differ, this section governs.

## Source and distribution compatibility

- Stable workflow, dotnet and writing marketplace files and the legacy
  token script were compared with my-skills base
  `b6f85c100c9dddd1c235b16deb2517c9b781a5eb`; no tracked differences.
- Starter kit `72aa2cb` preserves `CLAUDE.md`, `.claude/settings.json`
  and the coding standards. A temporary checkout exercised initialization,
  adding the second adapter, manifest verification (28 files), preview and
  migration of the legacy template (20 files), and rollback. Existing
  CLAUDE.md and settings were unchanged byte for byte.
- V2 profiles load separately. No legacy run is converted without a separate
  migration design. V1 command names are unchanged.

## Executed checks

- Portable suite (first batch, historical): 28 tests passed, including 12 baseline contract subcases.
  The declarative instructions for controlled writing and the rule register
  are checked structurally; that is not a model behavior evaluation.
- Legacy HTTP helper: 147 tests passed. It uses loopback and temporary fixtures.
- Adapter rendering: identical skill bytes when both providers are selected;
  profiles specify only read/search tools, no shell, writes or merge.
- Runtime: verifies required criterion evidence, revision, late critical
  findings, scoped action denials and authenticated MUST approval.
- CLI: exercises all commands using clean temporary projects. It checks dry
  run, idempotence, rollback, local drift and symbolic-link refusal.

## Pending before release

1. Claude Code and GitHub Copilot CLI executables were absent in the Dot cloud
   environment. No native provider sessions, model evaluations, token totals,
   user-side VS Code tests or production changes were performed.
2. The runtime broker requires a trusted host and isolated platform. The
   cloud could not start a local bubblewrap network namespace (operation not
   permitted). Test handlers in the deterministic suite use disposable
   fixture data; they do not prove a production-grade OS sandbox. Native
   profiles intentionally fail closed for writes and tests.
3. Demonstrate a connected host with scoped writes, isolated tests, distinct
   specialist contexts, authenticated approval and comparison against the
   old workflow. Record provider version, interface and exact test results.
4. Keep both pull requests in draft until these limitations are addressed and
   the maintainer reviews. Do not merge automatically.

Reproduce the suites with `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover
-s tests/v2 -v` and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover
-s plugins/workflow/skills/api/tests -v` from the repository root.

## W01-W04 batch (commit 9539bee)

- GitHub CI run 47527891701: Windows 2025 ran 39 tests with no skips; Ubuntu
  24.04 ran 39 with 2 skips (Windows-only junction tests). Legacy HTTP helper:
  147 tests, 9 skipped on Windows and none on Ubuntu.
- Maintainer host, Windows 11, non-elevated: 39 tests, 38 passed, the symlink
  test skipped (NOT VALIDATED there). Both junction tests passed.
- Before the fix, `init` wrote 20 files outside a project whose `.claude` was a
  junction. The runtime now refuses that path.
- Limits: the hosted Windows runner is elevated, so its symlink result is not
  non-administrator evidence. Path checks do not stop a concurrent process
  that swaps a directory after the check. 8.3 short names of protected paths
  are not covered. No native model session ran for this batch.

## E12, E13 and E15 batch

- E12: `evals/parity/obligations.txt` holds the obligations with exact legacy
  anchors, checked against the committed legacy files. No row is `verified`.
  The audit is a single-author reading, not independently reviewed (state of
  this batch; step 2 added the review R1-R8, see `status.md`, "Step 2 result"). The `api`
  script and humanizer patterns are audited at capability level only.
- E12 evaluations check traceability and four missing contract fields
  (expected failures). They are not model behavior evaluations. No v1 and v2
  model comparison ran.
- E13: see `e13-threat-model.md` for the one native probe and its limits.
- E15: proposed schemas and examples validate. No CLI behavior exists.
- W03 disposition after review: PARTIAL. Non-elevated symlink coverage is
  NOT VALIDATED.

## Restored procedures, gates and B1 patch

- Seven canonical skills now state the mediation, planning, rule register,
  implementation, review, verification and resume obligations. Prompt text is
  `partial` parity. No model evaluation ran.
- The gate blocks open MUST findings (also late ones), open SHOULD findings
  without an Architect deviation, and unresolved reported test failures. The
  engine counts at most two review and two CI fix rounds. No workflow loop calls
  the counter yet, and the host supplies all facts.
- A late MUST finding blocks. The v1 gate did not block late findings. This
  stricter rule needs maintainer confirmation.
- The four former expected failures are replaced by behavior tests.
- Open: independent review of the parity audit; no second reviewer was used.
- B1: patch and lock digests presented for approval; protected files unchanged.

## Batch after the integration decision (local, Windows 11, non-elevated)

- `legacy_guard.py check` and `parity.py check` pass; parity counts are the same.
- v2 (historical, earlier batch): 69 tests, 2 skipped (symlink creation needs privilege). NOT VALIDATED
  for those two on this host.
- B1: refined patch only; protected files unchanged. Model behavior not run.
- A2: retry limits and restart persistence tested on the reference host. No
  native harness calls it yet.
- A3: independent parity review is QUEUED. No reviewer or model run was started.
- E15: acquisition tested with a synthetic local repository. No real release,
  no HTTPS fetch.

## E15 implementation (local, Windows 11, non-elevated)

- Config and lock schemas, `init`, `check`, `upgrade`, `upgrade --to`,
  `adapter add`, `rollback`, `command`, format 1 manifest migration and the
  cache are tested with synthetic release repositories (no network).
- Tested: two projects on two versions; offline check; tampered cache, lock and
  pin; refusal without a confirmation; atomic migration and rollback.
- Wheel: built and installed by CI job `packaged-entry-point` (Ubuntu and Windows).
- NOT VALIDATED: install of a real release; no real HTTPS fetch; signed
  tags are not implemented; the two symlink tests are skipped on this host.

## E13 and E14 implementation (local, Windows 11, non-elevated)

- Approvals, runner, simulator, `ai-dev run` and four compositions (feature,
  bug-fix, code-review, pr-feedback) have deterministic tests.
- A composition keeps the review and CI round counters across workflows. The
  third review round writes a blocker. A CI failure after delivery returns to
  delta review and then the delivery gate.
- T5 on POSIX has a test that runs only on Linux. It is skipped on this host.
- Runner isolation: CI job `runner-isolation` (Ubuntu 24.04) runs
  `tests/isolation/test_docker_isolation.py` in a real Docker container from an
  image pinned by digest (`core/runner-image.json`, re-checked against the
  registry each run). It checks denied network, denied writes outside scope,
  unreachable host files and credentials, denied escape primitives, an
  unprivileged process and a positive control. This is deterministic evidence of
  the container boundary, not of the whole runtime or of a native session.
- Native evidence so far: one experimental headless probe (see
  `e13-threat-model.md`, "Native probe"). It is not the native validation of E13,
  E14 or E17.
- NOT VALIDATED: any complete native session, real signer, Windows T5,
  cancellation, plugin and hook bypass.

## E12 rules in code, and T5 on Linux

- `core/scripts/flowpolicy.py` enforces, as host-side checks, 19 legacy rules
  that were missing: refused Git and GitHub commands, commit message shape,
  run branch, clean tree, CI mode from workflow files, CI re-run and missing
  run, epic scope and order, pending PR feedback, one draft pull request,
  description sections, output tail and session budgets. Each row stays
  `partial`: no workflow calls these checks yet and no model ran.
- The commit imperative check is a heuristic.
- T5 (directory swapped for a link) passes on Ubuntu 24.04 in CI. The first
  version of the check was skipped there because of a wrong feature test. A
  separate test now fails on Linux if the feature test breaks again.
- Parity: 180 obligations, 58 missing, 109 partial, 13 equivalent unverified,
  0 verified.
- A3 (independent parity review) is QUEUED. Cost under the existing allowance
  could not be confirmed, so no model reviewer ran.

## Delivery policy on engine transitions

`engine.submit` now refuses a gate stage without trusted workspace facts and applies `flowpolicy`: run branch, head equal to the run revision (stale evidence), clean tree and, at the delivery gate, commit message, pull request state, description sections and default-branch separation. `engine.ci_transition` treats a result for another commit as no result, allows one re-run for an infrastructure failure and sends a real failure to a fix round; the third round writes a blocker. `engine.advance` pauses a run at a workflow boundary after 16 agent calls (12 in a mediation workflow) and `engine.resume_session` continues it with a fresh budget. `engine.begin_run` and `begin_feedback_run` apply scope, dependency order, the clean tree rule and the pending feedback rule. Counters live in the persisted run state, so they survive a restart. Tests: `tests/v2/test_policy_wiring.py`. CI mode discovery is wired at run start: see "CI mode discovery" below.

## Git gate in native sessions and output limit

A native session has no Git path. `cli/launcher.py` `launch_errors` checks the final launch plan, not the constants that build it: only the known flags, each once, `--tools ""`, `--setting-sources ""`, `--permission-mode dontAsk`, the broker tools as the only allowed tools, the broker as the only MCP server, no bypass flag and `vcs: host-only`. The check also needs a launch state folder outside the project, a `--mcp-config` path equal to `mcp.json` in that folder, and a broker server whose command is the host Python interpreter and whose arguments are the planned broker script and `broker.json` in that folder. `broker_config_errors` checks the content of `broker.json`: the planned project and state folder, a role, a revision and a non-empty scope of relative paths inside the project (no `..`, absolute path, drive, backslash or `.git` part). `launch_plan` refuses a plan that fails the check. Git and GitHub commands go only through `ReferenceHost.run_vcs` (orchestrator only, `flowpolicy.git_errors` before the executor) (DA-022). `git_errors` is an allowlist that fails closed: a tool other than `git` or `gh`, a subcommand, an option or a form that it does not list is refused. The tool is the exact name `git` or `gh` in any case, with an optional `.exe` and no path, because the executor runs `argv[0]` as given; `run_vcs` reads the argv once and gives the executor the argv that it checked. It skips the Git global flags without a value (such as `--no-pager`) before it reads the subcommand, and refuses `-C`, `--git-dir`, `--work-tree`, `--namespace` and `--bare` (another repository, work tree or ref namespace), `-c`, `--config-env`, `--exec-path` and any unknown option before the subcommand. An option reads its value from the next argument or after `=`, as the tool does, and an option with a value occurs once, except `git commit -m`, `git log --author` and `--grep`, and `gh api -f`, `-F` and `-H`; the short and long forms count as one option. A file option (`git commit -F`, `gh pr --body-file`) names a relative path inside the project, with no `..` or `.git` part. The Git commands are the ones the legacy flow documents (`fetch`, `switch`, `add`, `commit -F`/`-m`, `push`, `mv`) and read-only inspection (`status`, `diff`, `log`, `show`, `rev-parse`, `rev-list`, `ls-files`, `ls-remote`, `remote get-url origin`, `branch` as a list), each with its own option list. A push is only `git push [-u] origin <run-branch>`: no `--repo`, wildcard, `+`, `:` or `HEAD`. The run branch is the `run_branch` keyword of `run_vcs` when the host names it, otherwise a `flow/<date>` branch, and never the default branch; `switch` and `pr create --head` follow the same rule. `fetch` reads only from `origin`, and a refspec names one ref with no `:` or `+`, so a fetch writes no local branch. `git stash` runs only as `git stash push -u -m "flow: changes made before the run"`, the fixed command that parks the changes made before the run, or as `git stash list`. `config` (and so a Git alias), `update-ref`, `checkout`, `clean`, `reset`, `rebase`, `merge`, `tag` and every other subcommand are refused; the legacy flow documents none of them. For `gh` it refuses `-R`, `--repo` and `--hostname` (gh finds the repository from the clone), and a pull request or run argument is a number or a branch name, never a URL. It allows `auth status`, `repo view`, `pr create`, `pr edit` (title and body only), `pr comment`, `pr checks`, `pr view`, `pr diff`, `pr list`, `run list`, `run watch`, `run view` and `run rerun`. `gh api` names a path of the GitHub API, not a URL, and allows a REST call only as a GET (fields without `-X GET` send a POST, so they are refused), only an `Accept` header, no `--input`, no field read from a file and only plain field names, each once. A GraphQL call carries one `query` field and no `operationName`. The host reads the document with the GraphQL lexical grammar and refuses a document that it cannot lex exactly like the server: a block string (`"""`), a string escape or a character that the grammar does not define. A document without a mutation is a read, and the only mutation allowed is one `addPullRequestReviewThreadReply`. `alias`, `pr merge`, `pr close` and every other command are refused. Two commands that the legacy flow documents stay refused: `gh pr ready` (no authorization path in the host, as before), and a bare `git push` after the first push (its upstream can be the default branch); the host pushes with `git push origin <run-branch>` instead. `run_vcs` needs the `default_branch` keyword: a branch name, or `None` when the host cannot resolve it. This is Git absent by construction. Native enforcement is not verified; the bypass scenario belongs to e5. Tests: `tests/v2/test_run.py` (`LaunchPlanTest`, dry-run plan), `tests/v2/test_flowpolicy.py` (`GitPolicyTest`), `tests/v2/test_reference_host.py` (`VcsGatewayTest`), `tests/v2/test_broker_prototype.py`.

The host applies the output limit, not the model (DA-024). `ReferenceHost.run_vcs` and `run_tests` return the end of a long output: 100 lines and about 16 kB (`flowpolicy.tail_for_context`, `MAX_SHOWN_BYTES`), after a marker line. Exactly 100 lines that end with a newline are not cut. Before the host shows or saves an output, `flowpolicy.redact_secrets` replaces known secret shapes (private key blocks, authorization and cookie headers, bearer and basic credentials, a user and password in a URL, common token formats, and `key=value`, `key: value` and JSON `"key": "value"` pairs whose key names a password, passphrase, passcode, secret, token or key, or ends in `pass` or `pwd`; the rest of the line after such a key is redacted, so an escaped quote or a space in the value hides nothing). This redaction is best effort: a secret in another shape stays in the text. The host saves the redacted text it received to `output/` below the state root, outside the project, with file mode 0600 and folder mode 0700 where the platform supports it (on Windows `chmod` sets only the read-only flag). The host keeps the 50 newest logs (`reference_host.OUTPUT_LOGS`) and deletes older ones at each save. The marker and the `cuts` field of the result give, for each cut field, the saved path, the omitted lines and bytes and the count of redacted shapes. Every text and bytes value of a result is bounded (`output`, `stdout`, `stderr` or another key); a result that is not text, bytes or a dictionary, or a non-text value whose JSON is over the byte bound, is refused. A host parser that needs every line passes `whole=True` to `run_vcs`. `runner.py` keeps the last 200,000 bytes and marks the cut with `truncated` and `omitted_bytes`; after such a cut the marker says that the runner dropped the first bytes and that the host saved only the output it received, and the counts include the dropped bytes. The broker `read_file` returns a file up to 64,000 bytes whole with its digest; a larger file returns a marked slice (`offset`, `limit`, `size`, `next_offset`) with no digest, and `propose_edit` refuses to replace it. Limits: the model cannot open a saved log; a file over 64,000 bytes cannot be edited through the broker (restriction submitted for maintainer acceptance, not accepted: DA-029, `e13-threat-model.md`); a saved log can still hold a secret in a shape the redaction does not know, so it stays outside the project, is never committed and is kept with the run state until a newer log replaces it. Tests: `tests/v2/test_flowpolicy.py` (`OutputLimitTest`), `tests/v2/test_reference_host.py` (`OutputLimitHostTest`), `tests/v2/test_runner.py`, `tests/v2/test_broker_prototype.py`.

## CI mode discovery and acceptance through the engine interfaces

The host reads `.github/workflows/*.yml` and `*.yaml` again at each `ai-dev run` invocation (`cli/ai_dev.py` `ci_workflows`), as legacy resume step 2.1 asks, and stores the mode in the run (`ci`: `push`, `pull-request`, `unknown` or `none`, and `may_have_no_run` for a `paths` filter or the `unknown` mode) through `ReferenceHost.record_ci` and `engine.record_ci`. `engine.begin_run` and `begin_task_run` need the workflow texts and store the mode at start. Nothing in a workflow file is executed (DA-013). A linked workflow folder, a linked or non-regular workflow file (a folder named `*.yml` included), a file over 256,000 bytes, more than 100 workflow files and a file that is not UTF-8 text stop the run before any state is written, because a skipped workflow could hide CI. The parser reads a subset of YAML with the standard library and fails closed: a form it cannot read with certainty (an anchor, alias, tag, block scalar, tab indentation, an unknown filter, `branches` together with `branches-ignore`, an odd glob pattern and similar forms) makes the file unclear, and an unclear file makes the mode `unknown` unless another file already gives `push`. It reads comments, a UTF-8 byte order mark, flow and block collections, multi-line flow lists, ordered `!` patterns and tags-only push filters. `unknown` means CI is expected: `engine.ci_transition` never reports success without a run, and reports no run for the commit as such. `engine.ci_transition` reports "no CI configured; local tests are the only validation" for mode `none` and reads no result; with a `paths` filter, no run for the commit is reported as such and never as success. The default branch comes from `origin/HEAD` of the clone; without it the default branch is unknown, so a pull request filter makes the mode `unknown` and never a false `none`. Limits: `engine.ci_transition`, `begin_run` and `begin_task_run` are called by the `ReferenceHost` API (see "Host start path and CI result" below), but not by `ai-dev run`, so the parity rows FLOW-04, IMPL-03 and RES-05 stay partial; the parser does not read every YAML form, and an unread form gives `unknown`, not a precise mode. Tests: `tests/v2/test_policy_wiring.py` (`CiTransitionTest`, `BeginRunTest`), `tests/v2/test_run.py` (`RunCommandTest`). The link case is skipped on a Windows host without the symbolic-link privilege.

`tests/v2/test_run_acceptance.py` checks the E12 acceptance through `ai-dev run --simulate` with the pinned core and through `ReferenceHost` over state on disk, not through isolated functions:

- A run interrupted after two stages continues from the stored checkpoint and does not repeat done stages.
- Call limits persist across processes (DA-023). Process 1 drives `ReferenceHost.complete` and `advance_workflow` through a `feature` run with one review fix round; the engine counts 19 calls and pauses at the boundary. A fresh interpreter sees the pause, the call count and `fix_rounds`, gets no work until `resume_session`, then gets `check-evidence`. The test does not use `Simulator.run_composition`, because it calls `resume_session` on a pause; the harness does not count calls or pause.
- A new commit makes the stored run stale ("does not match the trusted revision"); evidence or a head for an older commit blocks the delivery gate.
- An unmet mandatory criterion (failed, no references or absent), an open critical finding (late or not), an open MUST finding, and a MUST exception with no approval block the delivery gate through `ai-dev run --simulate`; a control case with passing evidence and no open finding is delivered. The CLI host has no approval key and no maintainer list, so approval authenticity is checked through `ReferenceHost` only: a MUST exception without an authentic approval (none, another revision, another rule, an unknown maintainer, a forged signature, a text key, no key, an empty maintainer list) blocks the delivery gate, and an authentic approval releases the exception and the run reaches `check-evidence`. Each blocked case leaves the stored run byte for byte as it was. `runtime.valid_approval` refuses a key that is not bytes or is shorter than 32 bytes, and a maintainer list that is not a list, tuple or set.

Limit: these runs use scripted stage results; they are not model evidence and not native-session evidence (e5).

## Host start path and CI result

Host level only. `ai-dev run` does not call these methods: CLI wiring is pending (step 4). `ReferenceHost.begin_composition` stays for tests only; it applies no start check.

Call chain:

- `ReferenceHost.begin_run` (`core/scripts/reference_host.py`) → `_start_facts` → `run_vcs` with the host executor `_host_command` for `git -c core.fsmonitor=false status --porcelain --untracked-files=all`, `git -c core.fsmonitor=false remote get-url origin` and `gh auth status`; the session agent calls come from the stored run → `epics.read_epics` (`docs/epics/{state}/*.md`, `Depends on:` lines, unchecked items) → `engine.begin_run` → `engine._run_branch` (`flowpolicy.clean_session_errors`, `github_errors`, `tree_errors`) → `runtime.state_write`.
- `ReferenceHost.begin_task_run` → `_start_facts` → `engine.begin_task_run` → `engine._run_branch` → `runtime.state_write`.
- `ReferenceHost.ci_result` → `engine.ci_transition` (`flowpolicy.ci_decision`) → `runtime.state_write` with `ci_reruns` and `ci_decision` (the decision and the run revision). `ReferenceHost.start_fix_round(actor, "ci")` needs a stored `fix-round` decision for the run revision, and the opened round removes it (legacy CI-03, flow-execution E3.6). `Simulator.ci_result` gives a scripted CI result to the host, and the host stores the decision with `"simulated": true`; it is not CI evidence, and `start_fix_round` refuses it unless the host is built with `simulated=True`.

The caller gives no start fact. A stored run that is not complete is never replaced. The host finds `git` and `gh` on PATH and never runs a program from the project folder. `flowpolicy.git_errors` allows `git remote get-url origin` and no other `git remote` form, and `-c core.fsmonitor=false` as the only `-c` option. The child process gets only the variables in `HOST_ENV`, plus `GH_ENV` for `gh`: no `GIT_*` variable reaches Git.

Tests (`tests/v2/test_run_acceptance.py`, `HostStartTest`, through `ReferenceHost`, on a synthetic Git repository with a GitHub-shaped `origin` URL): a dirty tree, an `origin` URL that is not GitHub or no `origin`, an unauthenticated GitHub CLI, a session that already made agent calls, an unknown epic name, a stored run that is not complete and a role that is not the orchestrator each refuse the start and leave the stored run as it was; a clean start stores the run branch, the revision, the composition and the CI mode; a session with agent calls starts with `run_here`. A task run needs the task text. The CI result, the re-run counter and the decision survive a new `ReferenceHost` on the same state folder. A CI round is refused with no result, a green result, no run for the commit, a first infrastructure failure (a re-run), a red result of an older revision and a stored decision of an older revision; a round consumes the decision; the third CI round is refused with `fix_rounds` `{"ci": 2}`. `tests/v2/test_compositions.py` submits a failed CI result before each CI round. `tests/v2/test_epics.py` checks `read_epics`.

Limits: a synthetic `gh` stub on PATH answers `gh auth status`; it is not evidence of a real GitHub login. The host does not read the CI run with `gh run list`; the caller gives the run to `ci_result`. `ci_reruns` is counted for the run, not for each red CI run, and it does not reset after a fix round, while the legacy flow allows one re-run for each red run (CI-02 in `evals/parity/review.txt`). This behavior is not changed yet.

### Gate matrix (positive and negative)

Each case goes through `ai-dev run --simulate` (CLI) or `ReferenceHost` over state on disk; no case calls an engine or policy function directly. A "restart" is a new `ReferenceHost` on the same state folder; only the session-limit case uses a new interpreter. Every refusal asserts that the stored run did not change. `RA` is `tests/v2/test_run_acceptance.py` and `CO` is `tests/v2/test_compositions.py`.

| Gate | Positive case | Negative case | Covered by |
|---|---|---|---|
| Review gate | Passing evidence passes `full-gate` (CLI); a blocked gate, then one review round, reaches delivery | A critical finding, a MUST finding, evidence of another revision, no gate evidence, no host-verified evidence: `full-gate` refuses (CLI) | `RA.CliRunAcceptanceTest.test_the_review_gate_refuses_failing_evidence_and_passes_good_evidence`, `CO.CompositionTest.test_review_gate_blocks_then_one_fix_round_reaches_delivery`, `CO.CompositionTest.test_exception_without_a_signature_blocks_delivery` |
| CI gate | A green result continues; a red result of the run revision opens a CI round that the delivery gate judges again | No result, no run for the commit, a first infrastructure failure (re-run), a red result of an older revision, a stored decision of an older revision: no CI round | `RA.HostStartTest.test_the_ci_result_of_the_run_revision_decides_through_the_host`, `RA.HostStartTest.test_a_ci_round_needs_a_ci_fix_round_decision`, `CO.CompositionTest.test_ci_failure_runs_delta_review_and_the_delivery_gate_again` |
| Evidence, stale | Control: evidence of the current revision is delivered | Evidence or a head of an older commit blocks delivery; a new commit makes the stored run stale | `RA.CliRunAcceptanceTest.test_evidence_of_an_older_commit_does_not_authorize_delivery`, `RA.CliRunAcceptanceTest.test_a_new_commit_makes_the_stored_run_stale` |
| Evidence, missing | Control: complete evidence is delivered | No gate evidence entry, no host-verified stage evidence, a report that names no evidence: delivery refuses | `RA.CliRunAcceptanceTest.test_missing_evidence_does_not_authorize_delivery` |
| MUST approval | An authentic approval of the exact rule for the current revision releases the exception | No approval, another revision, another rule, an unknown maintainer, a forged signature, a text key, no key, no maintainers; an approved exception of another rule leaves the MUST finding open | `RA.HostAcceptanceTest.test_only_an_authentic_approval_for_the_current_revision_releases_a_must_exception`, `RA.CliRunAcceptanceTest.test_unmet_criteria_critical_findings_and_unapproved_must_exceptions_block_delivery` |
| Resume after restart | An interrupted run continues from its checkpoint (CLI); a restarted host reopens a blocked or handed-off stage and the run completes | A done stage, a role that is not the orchestrator, a host of another revision: no reopen; a run blocked by an exhausted budget refuses reopen, a new session, advance and a CI round; a stored run that is not complete is not replaced | `RA.CliRunAcceptanceTest.test_an_interrupted_run_resumes_from_its_checkpoint_without_repeating_done_stages`, `RA.HostAcceptanceTest.test_after_a_restart_the_host_reopens_only_an_incomplete_stage_of_its_revision`, `RA.HostAcceptanceTest.test_a_run_blocked_by_an_exhausted_fix_budget_refuses_every_resume_after_a_restart`, `CO.CompositionTest.test_blocked_stage_stops_the_composition_and_resume_continues_it`, `RA.HostStartTest.test_a_run_starts_only_through_the_host_start_checks` |
| Session limit | In a new interpreter, `resume_session` gives a fresh call budget and the next stage opens | The paused run gives no work until `resume_session` | `RA.HostAcceptanceTest.test_call_limits_and_fix_rounds_persist_across_processes` |
| Bounded retries: review rounds (2) | Two review rounds open; the counters survive a new interpreter | The third review round is refused and the run stores a blocker | `CO.CompositionTest.test_retry_budget_is_shared_across_workflows_and_exhaustion_blocks`, `RA.HostAcceptanceTest.test_a_run_blocked_by_an_exhausted_fix_budget_refuses_every_resume_after_a_restart`, `RA.HostAcceptanceTest.test_call_limits_and_fix_rounds_persist_across_processes` |
| Bounded retries: CI re-run (1) and CI rounds (2) | One re-run for an infrastructure failure; two CI rounds open, counted apart from review rounds | The second infrastructure failure goes to a fix round; the third CI round is refused | `RA.HostStartTest.test_the_ci_result_of_the_run_revision_decides_through_the_host` |
| Bounded retries: polish round (1) | Not tested | Not tested | None: open item. The bound is prompt text only (`core/skills/review-change/SKILL.md:26`, parity row REV-20, enforcement `prompt`). `engine.record_fix_round` and `next_fix_round` accept only `review` and `ci` (`core/scripts/engine.py:411`, `:439`), and `ReferenceHost` has no polish round. |

Limits: scripted stage and CI results; not model, native-session or real CI evidence. The CI re-run budget is counted for the run (CI-02 above).
