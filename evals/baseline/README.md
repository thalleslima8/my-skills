# Version 1 behavioral baseline

Sources are pinned to my-skills `b6f85c100c9dddd1c235b16deb2517c9b781a5eb`
and ai-starter-kit `50f7ce8f2fd10f2370e910cbbc3e0c30f14efa48`.
The baseline describes the instructions as written, not an assertion that
a model followed them. No model transcripts or credentials are included.

## Executed before implementation

`python3 -m unittest discover -s plugins/workflow/skills/api/tests -v`:
147 tests passed in 12.451 seconds. This checks the legacy HTTP helper in
temporary directories and loopback fixtures, not native agent behavior.
PowerShell and the Claude Code and Copilot executables were not available.
No historical token counts are fabricated; use synthetic telemetry cases for
deterministic evaluation and collect live provider counts only where available.

## Evidence keys and expected behavior

The contract cases in `cases.json` define repeatable inputs and expected
observations. Future suites import these inputs rather than changing them to
fit an implementation. Evaluate positive and negative cases independently.
The v1 differences below are intentional v2 safety corrections, not regression.

- `plugins/workflow/commands/flow.md`: mediation mode, independent answers,
  one counter-argument, and epic formalization.
- `plugins/workflow/skills/flow-execution/SKILL.md`: readiness, run directory,
  rule register, development slices, full and delta review, and resume.
  Section E3.4 explicitly leaves spec and late findings non-blocking and lets
  specialists authorize some MUST exceptions in v1.
- `plugins/workflow/agents/planner.md` and `spike.md`: plans, scoped slices,
  bounded context, and structured DONE, BLOCKED and HANDOFF blocks.
- `plugins/workflow/commands/qa.md`: temp local data was assumed rather than
  verified per run. V2 must require isolated data and environment.
- `plugins/workflow/skills/ste-writing/SKILL.md` and
  `scripts/usage-report.ps1`: controlled technical prose and transcript usage.
- `ai-starter-kit/CLAUDE.md` and `.claude/settings.json`: project rules and
  marketplace onboarding. V2 must retain an opt-in path.
