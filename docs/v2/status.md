# v2 status by evidence level

> Historical record of commit `bba1231`, before the releases. Later evidence is in
> [specs/evidence.md](../../specs/evidence.md).

Reviewed commit: `bba1231`. Source: technical review on PR #1 (step 1 of the
completion plan). The "Step 2 result" section adds the step-2 work on top of
that commit. This page states what each part of v2 has actually shown.
A passing CI run does not authorize a release.

## Evidence levels

| Level | Meaning | Counts as native validation? |
|---|---|---|
| Implemented | Code or contract exists in the repository | No |
| Simulated | Runs with scripted stage results (`ai-dev run --simulate`, `core/scripts/simulator.py`) | No |
| Deterministic test | Unit or integration test over fixtures, in CI on Linux and Windows | No |
| Native validation | A real Claude Code session with a real model, checked against the broker | Yes. None recorded yet |

Missing evidence is never PASS.

The experimental native probe (one headless Claude Code run, synthetic files) is partial
evidence about the broker. It is not native validation: no independent contexts,
approvals, test isolation, resume, reviews or workflow runs were observed.

## Status by epic

| Epic | Implemented | Simulated | Deterministic test | Native validation |
|---|---|---|---|---|
| E08 Adapters | Read-only Claude Code and Copilot profiles | — | Rendering and profile tests | Not done (Copilot: DEFERRED, DA-008) |
| E09 CLI | init, migrate, check, doctor, upgrade, rollback, adapter add | — | CLI tests, Linux and Windows | Not applicable |
| E12 Parity | 180-obligation matrix (`parity.md`): 10 missing, 139 partial, 31 equivalent-unverified, 0 verified; 130 native-required. Run start and CI result at host level (`ReferenceHost`); `ai-dev run` not wired | Scripted stage and CI results in the gate tests | Traceability and verdict tests (`evals/parity/review.txt`); host start, CI result and gate-matrix tests (`evidence.md`) | None. Review R1-R8 by model agents, no human review; the 130 native-required rows did not run natively |
| E13 Runtime | Broker, reference host, policy wiring | Scripted runs through the pinned engine | Policy, approval, session-limit and Git-boundary tests; Docker runner isolation in real containers (CI `runner-isolation`) | One experimental headless probe (`e13-threat-model.md`), not the full validation. Native sessions are refused by default |
| E14 Workflows | Four compositions: feature, bug-fix, code-review, pr-feedback | Run with the simulator only | Simulator tests | Not done. `ai-dev run` accepts only `--simulate` and `--dry-run` |
| E15 Distribution | Resolution, cache, integrity, lockfile | — | Local fixtures; wheel built and installed in CI | No real HTTPS release or signed tag |
| E16 Starter kit | Companion PR ai-starter-kit#1 | — | Not rerun against the final SHA | Not done |
| E17 Native, cross-platform | Windows fixes W01–W04 | — | CI on Ubuntu 24.04 and Windows 2025 | W03 partial: the CI runner is elevated |
| E18 Release | — | — | — | Not started |

## What remains for each missing level

Step 2 (E12): the deterministic part of the 10 missing rows (see "Step 2
result"); code for the polish-round bound (REV-20); one CI re-run for each red
CI run (CI-02); the host reads the CI run itself; a new review of the rows
that the step-2 code changed; the maintainer decision on the 64 KB edit
restriction (DA-029). No row is `verified` and no scope change is approved.
Step 3 (E15): real HTTPS acquisition and package install on a pre-release.
Step 4 (E13/E14/E17): operational `ai-dev run` that calls the host start path
(DA-025), bypass tests, end-to-end runs with a real model, and
the 130 native-required parity rows. Step 5 (E16) and step 6 (E18): starter
kit validation, maintainer acceptance, then explicit authorization for release
and merge.

## Step 2 result

Nothing in step 2 is native evidence. No native session ran.

| Item | Result | Evidence level |
|---|---|---|
| Independent review of the 180 rows | Done. Reviewer calls R1-R8 wrote one verdict per row (`evals/parity/review.txt`, DA-028). The reviewers are model agents that wrote none of the destinations. The review found 11 gaps and moved 10 rows to `missing` (`open-obligations.md`) | Deterministic test of the verdict file (`scripts/parity.py check`, `tests/v2/test_parity.py`): it checks that the verdicts and the matrix agree, not that a verdict is correct. No human review. The 130 native-required rows did not run natively |
| `begin_run`, `begin_task_run`, `ci_transition` in the production path | Host level only: `ReferenceHost.begin_run`, `begin_task_run` and `ci_result` (DA-025, DA-026, DA-027; call chain in `evidence.md`, "Host start path and CI result"). `ai-dev run` does not call them (step 4) | Deterministic test through `ReferenceHost` (`HostStartTest`) on a synthetic Git repository and a `gh` stub; not evidence of a real GitHub login or a real CI run |
| Positive and negative gate tests | Done for the review gate, the CI gate, stale and missing evidence, MUST approval, resume after a restart, the session limit, review rounds, CI re-runs and CI rounds (`evidence.md`, "Gate matrix"). Not done: the polish-round bound has no code and no test | Deterministic test with scripted stage and CI results |
| Broker 64 KB edit limit | Not changed. The restriction is documented and submitted for maintainer acceptance; the maintainer has NOT accepted it (DA-029, `e13-threat-model.md`) | Documentation; existing protocol tests (`BrokerReadLimitTest`) |
| Each obligation verified or a maintainer-approved scope change | Not done: 10 missing, 139 partial, 31 equivalent-unverified, 0 verified, 0 scope changes | None |

Missing rows and where their work goes. "E12" is the remaining step-2 work
in this repository; "step 4" is the native validation.

| Row | Gap found by the review | Carried by |
|---|---|---|
| FLOW-07 | No ordering round by the architect and the analyst | E12, then step 4 (native) |
| DOD-06 | No linter run and no "a new warning is a failure" rule | E12, then step 4 (native) |
| DOD-07 | No check that rejects an incomplete DONE report before review | E12 (not native-required) |
| REV-02 | The standards and spec axes run in one reviewer context | E12, then step 4 (native) |
| REV-08 | No baseline smell list and no baseline-only mode | E12, then step 4 (native) |
| REV-14 | No gate stores a snapshot; `snapshot_delta` has no caller | E12 (not native-required) |
| ROLE-01 | The analyst is not told to challenge before validating | E12, then step 4 (native) |
| ROLE-05 | Security implications are not part of the design stage | E12, then step 4 (native) |
| ROLE-15 | Nothing checks the permission content of local settings | E12, then step 4 (native) |
| USE-01 | No usage report per session and agent kind | E12, then step 4 (native) |

Delta review R9: an independent reviewer call re-read the 15 rows that the
step-2 code changed (FLOW-01 to FLOW-04, FLOW-06 to FLOW-08, IMPL-03, IMPL-12,
CI-01 to CI-04, GIT-02, GIT-03). The verdict file stays in the run folder
(`.flow`); this is its summary. Result: 14 rows unchanged and 0 regressions.
FLOW-07 could move from `missing` to `partial`, because `epics.read_epics` now
reads `Depends on:` lines. The v1 ordering round by the architect and the
analyst is still missing, so FLOW-07 stays `missing`.

Open limits that R9 found and that remain:

- `begin` and `begin_composition` skip the start checks. They are for tests only (DA-025).
- The clean-session fact counts the agent calls of the previous stored run, not of the live session. The first run on a new state root always passes. A new session after a completed run with agent calls is refused unless `run_here` is set.
- The caller gives `workflows`, `default_branch`, `date` and `run_here`. An empty `workflows` list sets CI mode `none`.
- The remote check reads only the fetch URL (`remote.origin.pushurl` is not read), and the `gh auth status` login is not tied to the `origin` host.
- `ci_reruns` does not reset for each red CI run; the legacy flow allows one re-run for each red CI run (CI-02).
- The host does not read the CI run itself; the caller gives the run to `ReferenceHost.ci_result`.
- A `filter.<driver>.clean` program from the clone's configuration can run during `git status`; the clone is trusted input until step 4 (DA-026).

Other open items: the polish-round bound (REV-20) is prompt text only:
`engine.record_fix_round` and `next_fix_round` accept only `review` and `ci`
(`core/scripts/engine.py:411`, `:439`). `ai-dev run` does not call the host
start path (step 4). Host Git allowlist: one read-only form added,
`git remote get-url origin` (DA-026).
