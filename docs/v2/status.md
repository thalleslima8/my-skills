# v2 status by evidence level

Reviewed commit: `bba1231`. Source: technical review on PR #1 (step 1 of the
completion plan). This page states what each part of v2 has actually shown.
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
| E12 Parity | 180-obligation matrix (`parity.md`): 138 partial, 42 equivalent-unverified, 0 missing, 0 verified | — | Traceability tests | No independent review yet |
| E13 Runtime | Broker, reference host, policy wiring | Scripted runs through the pinned engine | Policy, approval, session-limit and Git-boundary tests; Docker runner isolation in real containers (CI `runner-isolation`) | One experimental headless probe (`e13-threat-model.md`), not the full validation. Native sessions are refused by default |
| E14 Workflows | Four compositions: feature, bug-fix, code-review, pr-feedback | Run with the simulator only | Simulator tests | Not done. `ai-dev run` accepts only `--simulate` and `--dry-run` |
| E15 Distribution | Resolution, cache, integrity, lockfile | — | Local fixtures; wheel built and installed in CI | No real HTTPS release or signed tag |
| E16 Starter kit | Companion PR ai-starter-kit#1 | — | Not rerun against the final SHA | Not done |
| E17 Native, cross-platform | Windows fixes W01–W04 | — | CI on Ubuntu 24.04 and Windows 2025 | W03 partial: the CI runner is elevated |
| E18 Release | — | — | — | Not started |

## What remains for each missing level

Step 2 (E12): independent review of the 180 obligations; production wiring of
`begin_run`, `begin_task_run` and `ci_transition`; the 64 KB edit limit.
Step 3 (E15): real HTTPS acquisition and package install on a pre-release.
Step 4 (E13/E14/E17): operational `ai-dev run`, bypass tests, end-to-end runs
with a real model. Step 5 (E16) and step 6 (E18): starter kit validation,
maintainer acceptance, then explicit authorization for release and merge.
