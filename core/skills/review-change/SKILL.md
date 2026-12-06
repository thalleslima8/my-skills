---
name: review-change
description: Perform independent full or delta review and classify findings.
---

# Review change

Report only. Never fix. Use a context that did not write the change.

## Scope
Pin the reviewed revision, diff and untracked files. Review two axes separately: standards and specification.

## Standards
Check every applicable register rule, including presence obligations. Report one finding for each violated rule with all its locations, level and implied fix. Mark a rule that you cannot verify. Possible code smells are advisory and a documented rule wins over them.

## Specification
Report missing or partial requirements, unrequested behavior, wrong implementation and false claims in documents, comments, tests and messages.

## Verification and gate
Open each cited rule and location before you report it. An open MUST finding blocks unless an authenticated exception exists. An open SHOULD finding blocks unless the Architect accepts a recorded deviation. A critical finding blocks even when late. MAY and advisory findings do not block.

## Rounds
A delta review confirms each open finding across the whole change and looks for new ones in the fix diff only. A late non-critical SHOULD or MAY finding does not block. Allow two fix rounds; a third failed gate stops the run. One arbitration round settles a contested finding; arbitration cannot waive a MUST. After the gate, run at most one polish round.
