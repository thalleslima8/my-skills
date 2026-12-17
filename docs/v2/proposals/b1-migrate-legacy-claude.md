# B1 proposed legacy maintenance: migrate-legacy-claude

Status: **APPLIED at 48e14c5.** The maintainer approved this exact delta in
https://github.com/thalleslima8/my-skills/pull/1#issuecomment-7459607758.
The legacy lock records it. Model behavior is still NOT VERIFIED (see below).

Patch: `b1-migrate-legacy-claude.patch`. It supports the single `CLAUDE.md`
template and the `AGENTS.md` plus thin `CLAUDE.md` template.

## Behavior

- The resolver accepts only an unindented `@AGENTS.md` or `@./AGENTS.md` line.
  It ignores comments, fenced or indented code and code spans. It stops on an
  unclosed fence or comment, on another form of the import (also next to the exact line), on a link,
  a folder or an unreadable file, on a redirected root or ancestor, and on a
  `.claude/CLAUDE.md` that names `AGENTS.md`.
- `--template` resolves one commit and fetches both files from it. Only a 404
  means that `AGENTS.md` is absent. Conflicting layouts stop.
- The skill writes extracted rules to the resolved instruction file only, never
  copies credential values, and records created files for manual recovery.

## Behavior change to approve

The current skill copies local test credentials into `CLAUDE.md`. The patch
stops this: it records an environment variable name, and the user sets it.

## Lock update that the patch causes

SHA-256, line endings normalized:

| File | Current | After patch |
|---|---|---|
| `plugins/workflow/skills/migrate-legacy-claude/SKILL.md` | bb69bd419539b856ddf39d0a5cb8e047df5da2e6b00f60b77d256e6f0805a981 | 08cb3264d4e6b961373a451289f224844bbb3e7ba36107af3815eea42ccb1607 |
| `plugins/workflow/skills/migrate-legacy-claude/scripts/instruction_layout.py` | new | b59a8661da4483b9683f2c75aaf80a56bf3d61fe9c38a4d9f3826abb0ad1f205 |

## To apply after approval

```
git apply docs/v2/proposals/b1-migrate-legacy-claude.patch
python scripts/legacy_guard.py approve --reason "B1: support AGENTS.md templates" --approved-by "<maintainer>"
```

The three `MIG` parity anchors stay present after the patch (tested).

## Release note (add to CHANGELOG.md when applied)

> `migrate-legacy-claude` supports templates where `CLAUDE.md` imports
> `AGENTS.md`, stops on unclear layouts, and no longer copies credential values.

## Verified and not verified

- Deterministic: resolver and template fetch with fixtures and a fake API;
  read-only repeat runs; the patch applies. Manual run on 2026-12-05: starter
  files at `50f7ce8`, `763888d`, `efb0401` and `b0c78fb`, and `--template` on the real
  default branch (`50f7ce8`, single layout).
- NOT VERIFIED: model behavior of the skill (dry run, idempotence, backup,
  recovery, preservation, writes outside scope). No native model run was made.
- The resolver is not a complete Markdown parser. It does not follow imports in
  other files. Fixtures of the five starter layouts at `b0c78fb` are pinned copies.
- The plugin version and `CHANGELOG.md` are not changed.
