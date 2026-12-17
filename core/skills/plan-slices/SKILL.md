---
name: plan-slices
description: Prepare bounded implementation slices before product changes.
---

# Plan slices

Plan before any product change. Write only the plan.

## Inputs
Read the pending items, the decisions that bind them, the register and the code they touch. Take the verification commands from CI, or from project documents when there is no CI. Look up a fact instead of asking about it.

## Plan content
- Context map: path, relevant lines and why they matter.
- Decisions in force.
- For each item: files, approach, tests, rule IDs and open question.
- For each technical decision: what is tested, the contract, the minimum mocks and the behavior that the tests prevent.
- Verification commands, including a targeted command for each layer.

## Questions
Return every foreseeable question now, in one batch: an open choice, a conflict between the specification and the code, an undecided frontend interface, a change to a tested rule, or a needed MUST exception. Each question has a number, kind, context, location, options and blocked items. Continue to plan independent items.

## Slices
Use one phase for each slice. Join two or three phases only when they hold six items or fewer in total. Split a phase of more than eight items. A slice fits about 60 tool calls.
