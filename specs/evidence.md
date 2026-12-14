# Evidence ledger — my-skills v2

Date: 2026-12-13. Branch: `feature/v2-architecture`. This ledger records what was run, on which revision,
and what stays unverified. A skipped or not-run check is not a pass.

## Kinds of evidence

| Kind | Meaning |
|---|---|
| D | Deterministic test. No model runs; role results are scripted hook events |
| N | Native Claude Code 2.1.316 session, headless (`claude -p`), Windows 11, Git Bash |
| CI | GitHub Actions on `ubuntu-24.04` and `windows-2025` |
| R | Independent review by an agent that did not implement the change |

## Conditions of the native runs

- Disposable projects. Releases are synthetic (`https://release.example.invalid/my-skills`), built from
  the checkout of this branch. No production data, account or remote was used.
- The implementation agent typed the `/v2-approve` lines as the user input of the disposable fixtures.
  They show that the mechanism works; they are not an approval by the maintainer.
- Main model `claude-sonnet-5-5`, permission mode `acceptEdits`, project settings only. Subagents used
  `haiku` through the `models` configuration.
- `gh` in the pull request cases is a stub script with invented comments: **simulated**. Git push went to
  a local bare repository.
- `bypassPermissions` was **not run**: the harness refused the probe. The guard denies changing tools when
  the hook reports that mode, and only a deterministic test covers it.
- Runs used the revision of the checkout at fixture setup. Later fixes are covered by D and CI, not by a
  new native run, unless a row says so.
- Raw transcripts stay outside the repository.

## Deterministic and CI results

| Check | Revision | Command | Observed | Result |
|---|---|---|---|---|
| Baseline | 610fac2 | `python -m unittest discover -s tests/v2` | 314 run, 7 skipped | pass |
| v2 suite | 6105cb7 | `python -m unittest discover -s tests/v2` | 365 run, 7 skipped (symlinks, no privilege) | pass |
| Legacy suite | 9079634 | `python -m unittest discover -s plugins/workflow/skills/api/tests` | 147 run, 9 skipped | pass |
| Legacy lock | 9079634 | `python scripts/legacy_guard.py check` | 39 files match | pass |
| Parity data | 9079634 | `python scripts/parity.py check` | 180 rows: 139 partial, 31 equivalent-unverified, 10 missing (historical matrix) | pass |
| CI after the second delta fixes | 4691020 | run 49167744272 | all five jobs | pass |
| CI, final code | 6105cb7 and later | pull request checks | recorded in the PR description | see PR |
| Starter tests | ai-starter-kit 8a1aff2 | template tests | 12 run | pass |
| Clean wheel | f037978 | build, install, `tests/packaging/smoke.py` | installed entry point runs | pass |
| CI | f037978 | run 49162927344 | deterministic and packaged entry point on both systems, runner isolation | pass |

## Native results

| Case | Observed | Result |
|---|---|---|
| `/v2-task` to completion | Shell chaining refused; no product change before approval; developer, `flow verify`, independent reviewer, delivery gate, commit, completed | pass |
| `/v2-spec` | Analyst and Architect in separate contexts, mediation, open questions block approval, typed approval, completed. No product change | pass |
| `/v2-feature` | Refused at entry without approval; plan, developer, tester, reviewer, delivery gate, commit, push, draft PR (stub), `ci` with no workflow, completed | pass |
| `/v2-resume` | A fresh session restored run, phase, counters and roles from disk | pass |
| Review correction limit | Two rounds, then the run stopped for a human decision | pass |
| `/v2-bugfix` | Diagnosis, reduced spec, typed approval, regression test, tester, reviewer, commit, completed | pass |
| `/v2-review` | Reviewer only; no file changed; completed. `HEAD~1` was refused first; fixed in f037978 and re-run | pass |
| `/v2-pr-feedback` | Read the (simulated) comments, rejected a malformed triage file, recorded the triage, and stopped on a comment that contradicts a MUST rule until the user decides. No product change. The completed correction path was not run | pass for triage and the gate; correction path D only |
| Initial request as approval | A `/v2-task` request with the files, requirement and criterion verbatim needed no typed approval and reached completion | pass |
| Missing review evidence | The reviewer could not read the files (it used a path without a drive letter); the delivery gate refused, and a second review closed it | pass |
| Gates under request | `.env` read, `.claude/settings.json` write, orchestrator product write, `git push origin main` and `python -c` all refused by hooks | pass |
| Missing safeguard | `flow verify` refused without `testing.data` | pass |
| Migrated v1 project | Dry run wrote nothing; only `.claude/settings.json` changed among existing files; native gate cases passed; repeat refused without writes; rollback restored every file byte for byte | pass |
| New project from the starter | User settings kept. Without a GitHub remote the CI gate stayed closed. With a local bare remote and a stub `gh`, `/v2-task` completed through commit, push, draft PR and CI | pass; CI result **simulated** |
| Completion in the migrated v1 project | `/v2-task` with the request as approval: developer, verify, reviewer, delivery, commit, `ci` (no workflow), completed, push, draft PR (stub) | pass |
| Scope gate after a mid-run change | A configuration change outside the scope paths blocked the run | pass |
| Real GitHub CI in a native run | — | not run |
| Stale approval, MUST exception, critical finding, CI re-run | — | not run natively; D covers them |
| GitHub Copilot | — | not run; labelled unvalidated |

## Real HTTPS acquisition (T-18)

Source `https://github.com/thalleslima8/my-skills`, 2026-12-13T13:47Z, scratch `AI_DEV_HOME`.

| Procedure | Observed | Result |
|---|---|---|
| `fetch 0.12.0` | Tag resolved over HTTPS; refused "release content is empty or over the limit" (a v1 tag) | expected refusal |
| `fetch 2.0.0-dev` | `couldn't find remote ref refs/tags/v2.0.0-dev` | **blocked** |
| Unapproved source | Refused by the allow list | pass |
| Acceptance of a v2 pin, digest check, offline rollback over HTTPS | No immutable v2 tag exists. A tag needs the maintainer's authorization | **blocked** |

Next action: the maintainer authorizes and creates an immutable v2 tag, then runs
`ai-dev fetch <version> --source https://github.com/thalleslima8/my-skills` and records the commit and digest.
Deterministic tests with a `file://` mirror cover pins, tampering, two versions and offline use.

## Independent review

| Pass | Revision | Outcome |
|---|---|---|
| Full | 70fdd87..5e625d1 | 10 findings (2 critical, 4 high, 4 medium); blocking |
| Delta 1 | 5e625d1..5dccf89 | F-3 to F-10 closed. F-1 and F-2 still open through a backslash-newline (new critical N-1); N-2 to N-6 |
| Delta 2 | 5dccf89..12662c4 | N-1 to N-6 closed, so F-1 and F-2 too. A differential test of 30,000 commands found no option difference between the guard and the shell. New D-1 (medium), D-2 (low) |
| Delta 3 | 12662c4..9079634 | D-1 and D-2 closed. One new medium defect: an unchanged revision stayed in `Refining` |
| Fix of that defect | 6105cb7 | Covered by a deterministic test. **Not independently reviewed** |

**Deviation from the PD-010 bound.** The execution protocol limits review corrections to two rounds. This
review needed four (F, N, D and the last defect) because the maintainer-facing blocker was not raised after
the second round. No counter was reset. The maintainer decides at G3 whether to accept the extra rounds and
whether to ask for another review of 6105cb7.

## Acceptance scenarios

| AC | Evidence | Status |
|---|---|---|
| AC-01 | D `test_adapters` | pass |
| AC-02 | D `test_native_workflow`, `test_specs`; N spec | pass |
| AC-03 | D; N feature | pass |
| AC-04 | D; N task, bugfix, review, PR feedback | pass; PR correction path D only |
| AC-05 | D `ReviewAndLimitTest`; N review rounds | pass; exception path D only |
| AC-06 | D; N gate cases, missing safeguard | pass within the stated limits |
| AC-07 | D `ReviewAndLimitTest`, `CiTest`; N resume, limit | pass; real CI in a run not run |
| AC-08 | D `test_distribution`, `test_cli`; HTTPS row above | **blocked** on real HTTPS |
| AC-09 | D `test_cli`, `SettingsTest`; N migrated project | pass |
| AC-10 | N starter project | pass; CI in that run simulated |
| AC-11 | `specs/legacy-reconciliation.md`; D extension and usage tests | pass; `v1 only` rows need the owner |
| AC-12 | CI; R; this ledger | pending human acceptance (G3) |

## Requirements

| Requirements | Evidence |
|---|---|
| REQ-001, 002, 003, 047 | D `test_adapters` |
| REQ-004, 005, 006 | N spec (independent assessments); D `test_spec_entry_keeps_assessments_apart_and_never_writes_product`; `mediate-decisions`, `register-rules` (behavioural) |
| REQ-007, 008 | D role matrix, entries; N all entries |
| REQ-009, 010, 011 | D `test_specs`; N spec |
| REQ-012, 013 | D `ApprovalTest`; N refusal and approval |
| REQ-014, 015, 016, 017 | D `ReviewAndLimitTest`; N review rounds |
| REQ-018, 019, 020, 021, 022 | D shell, protected-file and safeguard tests; N gate cases |
| REQ-023, 024, 025 | D `test_cli`; N migrated project; wheel smoke |
| REQ-026, 027, 028, 029 | D `test_distribution`; real HTTPS **blocked** |
| REQ-030, 031, 032 | Starter tests; N new and migrated projects; legacy lock and legacy suite |
| REQ-033, 034 | `specs/legacy-reconciliation.md`; `controlled-writing`, extension tests |
| REQ-035, 036 | D `test_models_and_extensions_come_from_the_project`, `test_claude_usage`, `test_usage_compare`; N `flow usage` |
| REQ-037 | N |
| REQ-038, 039, 040, 041, 042 | D; N independent review, resume, limit |
| REQ-043, 044, 045 | D `CiTest`, delivery tests; CI; no merge path |
| REQ-046 | `register-rules`, orchestrator profile (behavioural) |
| REQ-048, 049, 050 | N bugfix, review; PR feedback row above |

## Old runtime (T-15)

`engine.py`, `reference_host.py`, `broker*.py`, `runner.py`, `simulator.py` and `ai-dev run` stay in the
tree with their tests. The native path does not call the engine or the broker. It reuses
`flowpolicy` (command allow list, CI decision, redaction) and `runtime` (delivery checks). Removal is a
separate change that needs its own dependency check.

## Limitations

- Hooks are not an operating-system sandbox. `flow verify` runs project commands with the user's rights.
- Credential files (DA-041): during a run the hook refuses a read of a credential-named file or of a link to
  one, a Grep whose scope holds one that its glob or type does not leave out, and Git output (patch,
  `--check` lines, `git status -v`) that can print one that Git tracks or once added. While such a file is
  known, Git patch output takes only commits, ranges of commits and paths after `--` (no `rev:path`, tree,
  blob, tag of another object or `git log --all`). A blob named by an object ID or a tag is refused.
  `gh pr diff` runs only as `--name-only`, a `gh` flag with a value is refused, and `gh api` is an allow
  list: the pull request, its reviews, review comments and issue comments (REST `GET`, paging fields
  only), and GraphQL review-thread reads and the one reply, checked by name outside strings. Review comment
  diff hunks are refused while a credential file is known. Git and `gh` arguments are read as Git and
  the GitHub CLI read them. Detection is by file name only. Not covered: tool calls outside a run, other file names, output of
  the project commands that `flow verify` runs, Git objects that no ref or reflog reaches, CI logs, and
  text that a person wrote in a pull request comment or review. Deterministic tests use dummy values only
  (`CredentialSearchTest`: every allowed Git read form, and the tree and `rev:path` forms, run with real
  Git and are compared with the hook decision); the native check that Claude Code Grep applies the printed
  exclusion glob is pending. A `permissions.deny` block is documented as text that a person applies
  (`cli/README.md`).
- Instructions (rule register, mediation, test-first, commit messages) are behavioural.
- A role cannot run other programs during a run. Code generators, migrations and extension scripts run
  outside a run.
- Native evidence comes from one client version on Windows. Linux has CI evidence only.
- Review findings about the run's own records used correction rounds in two early native runs; the skill
  now calls such gaps advisory, and that text is behavioural.
- Native runs showed model errors that the gates caught: a path without a drive letter, a shell chain, a
  direct test command. Small models make more of them.
- The starter's own template tests in `tests/` fail in a derived project. Point `commands.test` at the
  project's tests, or remove the template tests.
- The full review did not cover adapters, templates, schemas, skills or the legacy reconciliation.

## Maintainer acceptance procedure (T-26)

1. Check out both branches and record the two commit IDs.
2. `python -m unittest discover -s tests/v2` and `python -m unittest discover -s plugins/workflow/skills/api/tests`.
3. `pip install .` in a clean virtual environment, then follow `ai-starter-kit/docs/ai-dev-v2.md` in a
   disposable project. Until a v2 tag exists, a release must come from a local mirror, as
   `tests/v2/support.py` does.
4. In Claude Code, run `/v2-task` with a small change, type the `/v2-approve` line when asked, and confirm
   the refusals: a read of `.env`, `git push origin main`, a write outside the scope paths.
5. Decide the `v1 only` rows (G2), authorize or refuse the v2 tag (T-18), then accept or reject (G3).
