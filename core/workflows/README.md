# Independent development workflows

`mediate` obtains independent initial opinions before cross-checking. The
counter-round artifact states either not needed, resolved, or unresolved.
At most one counter-argument is allowed per question. Record decisions as
DA-###. A pending critical question blocks dependent stages only.

`plan` outputs the acceptance spec, rule register and scoped slices.
The readiness decision needs all mandatory criteria, verify commands and
resolved dependencies before a slice starts.

`implement-slice` repeats once per ready slice. A blocked or handoff result
returns control to the orchestrator without counting the slice as complete.
An isolated test run must supply revision-bound evidence.

`review-full` reads the whole change. `review-delta` rechecks every open
finding and reads the delta. A new critical finding is blocking regardless
of when it appeared. Iterate with an explicit fix slice; no late bypass.

`delivery` validates the final evidence against current head and records
a handoff. It does not merge. A draft can show pending work without
declaring it delivered.

`resume` verifies revision and checkpoint before continuing. Use the checkpoint
and evidence files, not an earlier agent's chat context.

`compositions.json` combines the workflows into the run types (DA-017,
DA-018): `feature` (mediate, plan, implement-slice, review-full, delivery),
`bug-fix` (plan, implement-slice, review-full, delivery), `task` (plan,
implement-slice, review-full, delivery, started from a task text without an
epic), `code-review` (review-full) and `pr-feedback` (implement-slice,
review-delta, delivery).

The JSON defines within-workflow ordering. A host combines workflows in this
sequence: mediate where needed → plan → implement all ready slices → full
review → fix and delta if needed → delivery. Decisions, gate evaluation and
authorized tool execution are separate from this ordering.
