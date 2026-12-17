---
name: implement-slice
description: Implement a planned slice and preserve a resumable record.
---

# Implement slice

## Before
Read the assigned slice of the plan, the progress record, the decisions in force and the rules for the touched files. Apply the project security checklist and migration conventions; if the project declares none, report blocked.

## During
Change only scoped paths. Every behavior change has a test. Do not reopen a recorded decision. Names describe real behavior and use glossary terms. Do not create, edit or apply a migration in the run: the run shell allows only `ai-dev`, `git` and `gh`. When the project checks migrations, `ai-dev flow verify` applies them to a disposable database. A model change without a migration is a blocker for a person. After each item, append one line to the progress record. At about 60 tool calls, finish the current item and hand off.

## Existing test failures
Classify before any edit. A, regression: fix the code and keep the test. B, intended rule change: stop until a recorded decision allows it, then record the previous and the new rule. C, flaky or infrastructure: isolate and record it; never change assertions to hide it.

## Definition of done
Over the whole change, not from memory: every occurrence of each rule; every required artifact; every factual claim; each criterion mapped to code and test; no leftovers or stale names; changed prose checked; formatter, build and the whole suite pass. Report evidence for each, and list what you could not confirm.

## Result
Return one of done, blocked or handoff. Batch all questions in one blocked result. Never commit, push or stage.
