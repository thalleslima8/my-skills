# B1 proposed legacy maintenance: migrate-legacy-claude

Status: **AWAITING MAINTAINER APPROVAL.** The protected files did not change.

Patch: `b1-migrate-legacy-claude.patch`. It supports the single `CLAUDE.md`
template and the `AGENTS.md` plus thin `CLAUDE.md` template.

## Lock update that the patch causes

SHA-256 prefixes, line endings normalized:

| File | Current | After patch |
|---|---|---|
| `plugins/workflow/skills/migrate-legacy-claude/SKILL.md` | bb69bd419539b856 | 482c18c4882a7475 |
| `plugins/workflow/skills/migrate-legacy-claude/scripts/instruction_layout.py` | new | 947f55cd87f7040e |

## To apply after approval

```
git apply docs/v2/proposals/b1-migrate-legacy-claude.patch
python scripts/legacy_guard.py approve --reason "B1: support AGENTS.md templates" --approved-by "<maintainer>"
```

Then update the `MIG` rows of the parity data if their anchors changed.

## Verified and not verified

- The resolver: both fixture layouts, the real starter files at `50f7ce8` and
  `763888d`, missing and conflicting files, no writes.
- NOT VERIFIED: model behavior of the skill (dry run, idempotence, backup,
  preservation). No native model run was made. The skill has no rollback
  command; its backup directory is the recovery path.
- The plugin version and `CHANGELOG.md` are not changed. `CHANGELOG.md` has
  uncommitted maintainer edits.
