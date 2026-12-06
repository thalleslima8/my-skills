# Obligations still missing

Each entry says why code cannot enforce it yet and what the owner decides. None is deferred as a group.

| ID | Obligation | Why it stays missing | Owner decision |
|---|---|---|---|
| ROLE-04 | The architect requires a test strategy per decision | A decision register entry has no schema field for a strategy. Adding one changes the `decision-register` evidence shape that the starter and the legacy sessions do not know. | Approve a `test_strategy` field in the decision schema, or keep the rule in the architect prompt only. |
| ROLE-10 | Direct task entry without an epic | A run needs a spec and a gate. A task without an epic has no acceptance criteria, so the delivery gate cannot judge it. | Say whether a task run may skip the spec, and which gate then applies. |
| ROLE-13 | Restart local servers before testing | The restart exists in the `local-api-client` extension (`host restart`). A tester role that must restart a server needs a broker operation that kills processes, which the threat model denies. | Approve a narrow, host-owned restart operation, or keep it as an instruction to the user. |
| PR-05 | Flag a comment that contradicts a project standard before applying it | The check compares free text with the project's standards. Only a model can judge that. | Accept it as a prompt rule in `review-change`, with model evidence marked pending, or provide a machine-readable standards index. |

Everything else that was missing at the start of this batch now has a destination, an enforcement
level and an evaluation in `evals/parity/obligations.txt`. No row is marked `verified`.
