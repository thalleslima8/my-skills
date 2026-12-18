---
name: mediate-decisions
description: Resolve disputed requirements with independent specialist rounds.
---

# Mediate decisions

## Rounds
Work the decision tree by its frontier: ask every question whose prerequisites are settled, numbered and self-contained. Investigate a fact; never put it to a specialist or the user. Send the same questions to the Analyst and the Architect in separate contexts. Do not show one initial answer to the other.

A mediation round sends the counter-arguments of the open conflicts. Before each one, run `ai-dev flow round mediation`. The run allows the configured `limits.mediation` rounds (default 2, PD-010). At the limit the command refuses the round, records a blocker and keeps the checkpoint: stop, list the open questions and propose how to split the rest. The command counts rounds only; it does not see questions or counter-arguments.

## Cross-check, for each question
- Same practical answer: settled by consensus.
- A goal, priority, budget, risk or approval question: it belongs to the user. Agreement does not settle it.
- Different answers: one counter-argument that carries a short synthesis of the other side. Never a second one.

## Outcome
A question is critical when no answer lets the work continue, only the user can decide it, or it is hard to reverse. A critical question without agreement blocks its dependent work; record it in the specification as pending. For a non-critical one, the specialist of the area decides it as provisional, with the other view and how to revert.

Record each decision as `DA-###` with rationale and how it was settled. For each technical decision, the Architect states the test strategy: what is tested, the contract, the minimum mocks and the behavior that the tests prevent. A technical decision without a test strategy is incomplete. A specialist cannot approve a MUST exception. Offer an ADR only for a decision that is hard to reverse, surprising and a real trade-off.

## Record the comparison
In `/v2-spec`, write `specs/<id>/mediation.json` before drafting: the two report digests that `ai-dev flow status` prints, and one row for each question with `id`, `result` (`consensus` or `resolved`) and `decision`. Run `ai-dev flow compare <file>`. An open conflict is not recorded; resolve it or ask the user. If an assessment no longer counts, run `ai-dev flow reassess` and launch both roles again.
