---
name: checkpoint-run
description: Record the minimum state needed to resume a development run.
---

# Checkpoint run

Save the current branch, revision, workflow stage, completed results, next slice, unresolved decisions and evidence references. Preserve the plan and rule register. On resume, verify the actual revision and state before writing. Escalate mismatches without overwriting work. Do not rely on chat history or persist credentials.
