---
name: register-rules
description: Collect applicable project rules and obligations before implementation.
---

# Register rules

Build one register for each run, before planning. Reuse it only while no listed source changed.

## Sources
Read the project instructions first, because they can move or exclude a source: `AGENTS.md`, `CLAUDE.md` and nested copies, `.claude/rules/`. Then read `docs/standards/` (index first), contributing and style guides, accepted ADRs, the glossary, other agent rule files and the pull request template. A superseded ADR is not a rule. List linter and formatter configuration, and do not repeat what a tool enforces.

## Entries
One line for each rule: stable identifier or `file:line`, level (MUST, SHOULD, MAY; DEVE, DEVERIA, PODE), scope, source and the rule. Keep the exact strength and every condition. A nested file applies to its subtree. Skip a removed rule and do not reuse its ID. Record obligations (something that must be present) with their trigger. Always add the controlled-writing obligation for changed prose.

## Conflicts and exceptions
Use the precedence that the sources declare. Without one: legal and security requirements, then decisions and ADRs, then project instructions, then standards, then language conventions. Report a conflict that this order does not settle. Do not invent a rule. A MUST exception needs authenticated human approval for the exact rule, scope and reason, with a `DA-###`. A decision record or agent agreement alone is not approval.
