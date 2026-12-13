---
name: ears-gherkin
description: Write EARS requirements and Gherkin acceptance with stable IDs. Use when writing or changing a specification.
---

# EARS and Gherkin

## Files

`ai-dev spec new <name> --full` or `--reduced` creates `specs/<id>/` from the templates. Keep the section headings. The header has `Kind:` and `Status:` lines. The framework sets `Status`.

## Requirements

One line for each requirement: `- REQ-001 [MUST]: <sentence>`. Levels are MUST, SHOULD, MAY. Each sentence has one response verb, "shall" (in Portuguese, "deve").

| Pattern | Form |
|---|---|
| Ubiquitous | The <system> shall <response>. |
| Event | When <trigger>, the <system> shall <response>. |
| State | While <state>, the <system> shall <response>. |
| Unwanted | If <condition>, then the <system> shall <response>. |
| Optional | Where <feature>, the <system> shall <response>. |

Combine patterns only when one behaviour needs them.

## Acceptance

`- AC-001 [MUST] (REQ-001): Given ..., when ..., then ...`, or a `### AC-001 [MUST] (REQ-001)` heading with Given, When and Then lines. Each MUST requirement has at least one criterion. Add negative and boundary cases where they matter. Gherkin is a writing form: no BDD library is needed. A criterion adds no requirement of its own.

## Scope paths

List the files that implementation may change, such as `src/orders/**` or `tests/test_orders.py`. A change outside them blocks delivery.

## Semantic review

`ai-dev spec check <id>` checks IDs, references, coverage and form. You check the meaning:

- Each requirement is atomic and testable, with an observable result.
- No two requirements conflict.
- No word is vague: "fast", "robust", "as needed" need a measure.
- Assumptions are questions, not requirements.

## Approval

Only the user approves, by typing `/v2-approve <id> <digest>`. A change to context, objectives, scope, requirements, business rules, acceptance or constraints needs a new approval.
