# Validation evidence

This is draft verification, not release acceptance. The planned delivery gate
still requires native provider validation for unattended execution.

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

- Portable suite: 25 tests passed, including 12 baseline contract subcases.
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
