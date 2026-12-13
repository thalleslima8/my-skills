---
name: checkpoint-run
description: Record the minimum state needed to resume a development run.
---

# Checkpoint run

Keep run state on disk, outside version control. Save branch, revision, stage, finished items, next slice, open decisions, fix round counts and evidence references. Append to the progress record; do not rewrite earlier entries. Preserve the plan and the register.

A handoff names the completed work, the next item and anything that code and checklist do not show. Two handoffs without a new finished item stop the run.

On resume, rebuild from the checklist, branch, revision, pull request and disk state, never from chat memory. The checklist wins over a handoff. Stop on a mismatch and do not overwrite work. Do not persist credentials.

Each commit has a Conventional Commits subject in English. Its body carries the decisions, deviations and open findings.
When the run stops, record what is finished, where it stopped, the open question with each view, and how to continue.
