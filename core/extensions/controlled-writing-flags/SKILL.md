---
name: controlled-writing-flags
description: Use for every reply to the user and for every piece of prose written for a person to read later — README, CHANGELOG, docs, ADR, epic text, PR description, commit body, any .md file. Writes and rewrites in ASD-STE100 Simplified Technical English (English) or in its Portuguese adaptation (pt-BR), in the language of the reader. Flags sentence by sentence the ambiguous words, complex tenses, unclear passives, multi-instruction sentences, long noun clusters, dropped words, long sentences, phrasal verbs, nominalized actions, semicolons, hedge stacks and marketing adjectives, and returns the rewritten text alone. Triggers automatically in any command or agent; the spike must apply it before it saves a .md file or returns a PR description.
---

# ASD-STE100 writing

ASD-STE100 is a controlled form of English. It gives each word one meaning and each sentence one job, so a reader who is not a native speaker, a translator and a tool all read it the same way.

This skill has three jobs:

1. **Reply** to the user in STE.
2. **Rewrite** text the user gives you into STE.
3. **Gate** the prose that a session writes into files and pull requests, so the work that reaches the repository is already in STE.

## Language

ASD-STE100 is an English specification. This skill uses its principles in two languages:

- **English:** ASD-STE100 as described below.
- **Portuguese (pt-BR):** an adaptation of the same twelve flags, in "Portuguese adaptation" below. No official Portuguese STE exists, so the adaptation has no official dictionary.

Choose the language like this:

- **A reply to the user** uses the language the user writes in. For a user who writes Portuguese, reply in pt-BR STE.
- **Prose in a file or a pull request** uses the language of that document. Read the existing file, the project's `CLAUDE.md` and the repository's convention. A new document uses the repository's documentation language (English when nothing says otherwise).
- **A rewrite** keeps the language of the source text.
- Keep any text the user asks you to quote in its original language.

The tables below show English examples. The flags and the limits are the same in both languages.

## Scope

**Applies to**
- every reply to the user, questions included;
- prose you add or change in a `.md` file: README, CHANGELOG, docs, ADR, glossary, epic text, release notes;
- a pull request description, a commit body, a code comment you add.

**Does not apply to**
- code, code spans and fenced blocks, commands, paths, URLs, identifiers, link targets, YAML front matter;
- an error message or a log line quoted word for word;
- legal or contractual text, and any text quoted from a person or a source;
- the structured blocks that agents return to a coordinating command, such as the v1 `/flow` (`DONE`, `BLOCKED`, `HANDOFF`, plans, registers): their reader is a program or a session, not the user;
- files whose reader is a model: `SKILL.md`, agent and command definitions, `CLAUDE.md`. Use STE there only when the user asks.

**In an existing document, change only the prose you add or edit.** Do not rewrite untouched lines. A one-line fix must not become a whole-file diff. When the user asks you to convert a whole document, convert it.

**Technical names stay.** A term from the project's glossary, a product name, a type, a command or a flag is a technical name. Do not replace it with a simpler word. Use the same term every time for the same thing, and never two terms for one thing.

## Read only what the step needs

| Need | Read |
|---|---|
| The violation table V1 to V12, the working steps, the four output modes | `references/flags-and-modes.md` |
| Portuguese (pt-BR) signals and examples | `references/pt-br.md` |
| Order with the humanizer extension, and what this skill does not do | `references/humanizer-and-limits.md` |

`scripts/check_ste.py` finds the flags that a program can find (V1, V2, V7 to V12 signals and the paragraph limit) in English and pt-BR. It never rewrites. `check_ste.py diff ORIGINAL NEW` reports only the lines that changed, which enforces the rule to change only the prose you add or edit.
