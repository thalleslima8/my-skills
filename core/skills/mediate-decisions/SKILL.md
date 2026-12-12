---
name: mediate-decisions
description: Resolve disputed requirements with independent specialist rounds.
---

# Mediate decisions

## Rounds
Work the decision tree by its frontier: ask every question whose prerequisites are settled, numbered and self-contained. Investigate a fact; never put it to a specialist or the user. Send the same questions to the Analyst and the Architect in separate contexts. Do not show one initial answer to the other. Stop after four rounds and propose how to split the rest.

## Cross-check, for each question
- Same practical answer: settled by consensus.
- A goal, priority, budget, risk or approval question: it belongs to the user. Agreement does not settle it.
- Different answers: one counter-argument that carries a short synthesis of the other side. Never a second one.

## Outcome
A question is critical when no answer lets the work continue, only the user can decide it, or it is hard to reverse. A critical question without agreement blocks its dependent work; record it in the specification as pending. For a non-critical one, the specialist of the area decides it as provisional, with the other view and how to revert.

Record each decision as `DA-###` with rationale and how it was settled. For each technical decision, the Architect states the test strategy: what is tested, the contract, the minimum mocks and the behavior that the tests prevent. The host refuses a decision register with a technical decision that has no test strategy. A specialist cannot approve a MUST exception. Offer an ADR only for a decision that is hard to reverse, surprising and a real trade-off.
