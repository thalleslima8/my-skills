---
name: review-change
description: Perform independent full or delta review and classify findings.
---

# Review change

Report only. Never fix. Use a context that did not write the change.

## Scope
Pin the reviewed revision, diff and untracked files. The framework sets the `Status` line of the specification, and the run writes its own records under `specs/<id>/`. Do not report either as a scope violation; check the claims in the records. Do not run the tests: read `verification` in `ai-dev flow status`; `current: true` means that it covers the present content, also before the commit. A gap in the plan or checklist of the run is advisory; a false claim in it is a finding. Review two axes separately: standards and specification.

## Standards
Check every applicable register rule, including presence obligations. Report one finding for each violated rule with all its locations, level and implied fix. Mark a rule that you cannot verify. Possible code smells are advisory and a documented rule wins over them.

## Specification
Report missing or partial requirements, unrequested behavior, wrong implementation and false claims in documents, comments, tests and messages.

## Verification and gate
Open each cited rule and location before you report it. An open MUST finding blocks unless an authenticated exception exists. An open SHOULD finding blocks unless the Architect accepts a recorded deviation. A critical finding blocks even when late. MAY and advisory findings do not block.

## Pull request comments
Triage every pending pull request comment against the register before a fix request uses it. Give each one an item of kind `change`, `reply-only` or `contradicts-standard` (`core/schemas/comment-triage.json`). Do not leave a pending comment out. If a comment contradicts a register rule, do not apply it. Mark its item `contradicts-standard` with the rule ID and level. Quote the rule in its thread as `{rule ID} ({LEVEL}): "{rule}"` and ask the user to decide. The run does not read replies in the thread. For a MUST rule, `ai-dev flow next` refuses to leave the triage until the user records a MUST exception for that rule in this run; the refusal prints the command. For a SHOULD rule, no check applies: apply the comment only after the user agrees in the session, and add a `- {rule ID}: {justification}` line to the "Justified SHOULD deviations" section of the pull request description.

## Finding identity
A finding is its `id`, `rule` and `location`. To update or close a known finding, repeat all three exactly as `ai-dev flow diff` gives them, and put a new position in `evidence`. An `id` with another rule or location is a different finding: it gets a new `id`, and a closure that does not match closes nothing.

## Parallel reviews
Reviews are parallel when one is launched before the result of the other is recorded. For the same content, the worst criterion result stays (`fail`, then `missing`, then `pass`), a finding that one of them reports open stays open, and its highest severity and level stay. The delivery order does not count. To resolve a failure, correct the content and launch the review again.

## Rounds
A delta review confirms each open finding across the whole change and looks for new ones in the fix diff only. A late non-critical SHOULD or MAY finding does not block. Allow two fix rounds; a third failed gate stops the run. One arbitration round settles a contested finding; arbitration cannot waive a MUST. After the gate, run at most one polish round.
