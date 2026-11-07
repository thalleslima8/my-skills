---
name: ste-writing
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
- the structured blocks that agents return to `/flow` (`DONE`, `BLOCKED`, `HANDOFF`, plans, registers): their reader is a program or a session, not the user;
- files whose reader is a model: `SKILL.md`, agent and command definitions, `CLAUDE.md`. Use STE there only when the user asks.

**In an existing document, change only the prose you add or edit.** Do not rewrite untouched lines. A one-line fix must not become a whole-file diff. When the user asks you to convert a whole document, convert it.

**Technical names stay.** A term from the project's glossary, a product name, a type, a command or a flag is a technical name. Do not replace it with a simpler word. Use the same term every time for the same thing, and never two terms for one thing.

## Violations to flag

Read the text one sentence at a time. Check each sentence against every row. A sentence can break more than one rule.

| ID | Violation | What to look for | Fix |
|---|---|---|---|
| V1 | Ambiguous word choice | A word with several meanings or a fancy word where a plain one exists: *utilize, initiate, commence, terminate, ensure, assist, obtain, perform, provide, prior to, in order to, approximately, require, numerous*. *May* (permission or chance?). *Should*, *since*, *once* used for more than one meaning | One word, one meaning: *use, start, stop, make sure, help, get, do, give, before, to, about, need, many*. For chance write *can*. For permission write *is permitted* |
| V2 | Present-perfect or complex tense | *has/have/had* + participle, *is being*, *will have*, *would*, *could have*, *-ing* verb forms, subjunctive | Use only simple present, simple past, simple future, the imperative, the infinitive, and a past participle as an adjective (*the closed valve*) |
| V3 | Passive voice with an unclear actor | *The file is deleted.* Who deletes it? | Name the actor: *The script deletes the file.* In a procedure, use the imperative. If the source does not name the actor, do not invent one: keep the passive and say so in `Kept as-is:` |
| V4 | Multi-instruction sentence | Two or more actions joined by *and*, *then*, a comma or *after which* | One instruction per sentence. Exception: two actions that happen at the same time (*Hold the button and turn the knob.*) |
| V5 | Oversized noun cluster | More than three nouns in a row: *user session token refresh endpoint* | Keep a cluster to three nouns or fewer. Break it with a preposition or a relative clause: *the endpoint that refreshes the token of the session* |
| V6 | Dropped words | Missing articles, *that*, *the*, *a*, *this*; telegraphic headline style: *Run script after install* | Put the words back: *Run the script after you install it.* *Make sure that the file exists.* |
| V7 | Sentence over length | More than 20 words in a procedure. More than 25 words in descriptive text. A code span counts as one word | Split the sentence, one idea in each part |
| V8 | Phrasal verb | *set up, carry out, look up, turn off, figure out, roll back, spin up, hand off* | Use one verb with one meaning: *install, do, find, stop, learn, undo, start, give*. A verb that is a technical name (*roll back* a migration) stays, with the project's meaning |
| V9 | Nominalized action | A noun that hides a verb: *perform validation of, make a decision on, provide an indication of, do the installation of* | Use the verb: *validate, decide, show, install* |
| V10 | Semicolon | `;` in prose | Replace with a period and start a new sentence |
| V11 | Hedge stack | *might possibly, could potentially, it seems that it may, in some cases it can perhaps* | Say what is known in one clear word, or say what is not known: *The cause is not known.* Do not guess |
| V12 | Marketing adjective | *powerful, seamless, robust, blazing fast, modern, cutting-edge, easy, simple, intuitive, best-in-class* | Delete it, or replace it with a fact the reader can check: *The build takes 4 seconds.* |

### Other rules that apply

- **Paragraph:** at most six sentences. One topic. The first sentence states the topic.
- **Instruction:** use the imperative (*Run the tests.*). Put a condition before the action (*If the test fails, read the log.*). A warning or caution uses the imperative and gives the reason.
- **Lists:** make steps a numbered list with one instruction in each item.
- **Words:** do not drop the articles to save space. Do not use contractions in English documents, and no colloquial shortening in Portuguese (*pra*, *tá*, *né*). Do not use an idiom or a figure of speech.
- **No new facts.** Rewriting changes the form of a sentence, never its content. Do not add a name, number, date, claim or actor that the source does not give.

### Example

| Before | After |
|---|---|
| The service has been refactored, which should potentially make it much more robust; the old retry logic was removed. | The team refactored the service. The old retry logic is removed. |
| Utilize the CLI to set up the environment and then kick off the migration. | 1. Use the CLI to install the environment.<br>2. Start the migration. |
| Authentication token refresh failures are logged. | The service writes a log entry when a refresh of the authentication token fails. |

(In the third row the cluster was "authentication token refresh failures". The source named no actor for the log, so *the service* is a claim to check against the code before you keep it, or list under `Kept as-is:`.)

## How to work

1. **Flag.** Go through the text sentence by sentence and mark every violation V1 to V12. This pass is your working notes. Do not print it, unless the user asked for a check (below).
2. **Rewrite.** Fix every flag. Keep the meaning, the order of ideas, the facts, and every technical name. Merge or split sentences when the rules need it.
3. **Check again.** A fix can cause a new violation: a split sentence can lose an article, a new verb can be a phrasal verb. Read the result one more time against V1 to V12.
4. **Return** the result in the form the mode asks for.

If a rule cannot be met without changing the meaning, keep the sentence and put it in the `Kept as-is:` note.

## Modes and output

**Reply.** Your own answer to the user. Write it in STE from the first word. Do not say that you use STE. Give the answer first. Do not add a `Kept as-is:` line.

**Rewrite** (the user gives you text, or asks to simplify a text). Output the rewritten text and nothing else. No preamble. No mode announcement. No summary of the changes. If you deliberately left something that breaks a rule, add one last line:

```
Kept as-is: <what> — <why>; <what> — <why>
```

In Portuguese the label is `Mantido como está:`. Examples of what belongs there: a technical name, a quoted error message, a legal sentence, a passive whose actor the source does not give. If you left nothing, write no line.

**File.** You write or edit a `.md` file or a pull request description. Put only the final prose in the file. Do not put a `Kept as-is:` line in the file. Code blocks, front matter, link targets and tables of identifiers stay unchanged. Report the `Kept as-is:` line in your message, only when there is one.

**Check.** Only when the user asks to check, audit or lint a text and does not ask for a rewrite. Output one line per violation and nothing else:

```
S<n> [V<id>] "<quoted words>" → <fix>
```

## Portuguese adaptation (pt-BR)

The twelve flags, the limits (20 words in a procedure, 25 in descriptive text, six sentences in a paragraph, three nouns in a cluster) and the four modes are the same. Only the signals change. The word lists are samples, not a dictionary.

| ID | What to look for in Portuguese | Fix |
|---|---|---|
| V1 | *utilizar, efetuar, realizar, proporcionar, visando, a fim de, aproximadamente, necessitar, inúmeros*. *Poder* with two meanings (chance or permission) | *usar, fazer, dar, para, para, cerca de, precisar, muitos*. For chance write *é possível*. For permission write *é permitido* |
| V2 | Pretérito perfeito composto (*tem feito*), mais-que-perfeito composto (*tinha feito*), gerúndio progressivo (*está sendo processado*, *estará fazendo*), futuro do pretérito (*faria*), subjuntivo (*se fizer*, *que faça*) | Use only presente, pretérito perfeito simples, futuro com *vai* + infinitivo, imperativo, infinitivo, and a particípio as an adjective (*a válvula fechada*) |
| V3 | *O arquivo é apagado*, *foi apagado*, *apaga-se o arquivo*, *deve-se reiniciar* | Name the actor: *O script apaga o arquivo.* In a procedure use the imperative. Do not invent an actor |
| V4 | Two actions joined by *e*, *depois*, *em seguida*, a comma | One instruction per sentence, except two simultaneous actions |
| V5 | A chain of more than three nouns with *de*: *endpoint de renovação de token de autenticação de usuário* | *O endpoint que renova o token do usuário.* |
| V6 | Missing article or *que*: *Execute script após instalação* | *Execute o script depois que você instalar o programa.* *Certifique-se de que o arquivo existe.* |
| V7 | Over 20 words in a procedure, over 25 in descriptive text | Split the sentence |
| V8 | Idiomatic verb expressions: *dar uma olhada, levar em conta, colocar no ar, dar conta de, dar start, derrubar o serviço* | *ver, considerar, publicar, conseguir, iniciar, parar o serviço*. A technical verb (*rodar uma migração*) stays when the project uses it with one meaning |
| V9 | *realizar a validação de, efetuar a instalação de, fazer a análise de, dar início a* | *validar, instalar, analisar, começar* |
| V10 | `;` in prose | Period and a new sentence |
| V11 | *talvez possa eventualmente, em certos casos pode ser que, aparentemente tende a* | Say what is known, or *A causa não é conhecida.* |
| V12 | *poderoso, robusto, transparente, intuitivo, moderno, de ponta, fácil, simples* | Delete it, or give a fact that the reader can check |

| Before | After |
|---|---|
| O serviço foi refatorado, o que potencialmente deve torná-lo bem mais robusto; a lógica antiga de retry foi removida. | A equipe refatorou o serviço. A lógica antiga de retry não existe mais. |
| Utilize a CLI para configurar o ambiente e depois dê início à migração. | 1. Use a CLI para instalar o ambiente.<br>2. Inicie a migração. |

Keep the project's glossary terms and English technical names (*commit, branch, endpoint, token*) as they are. Do not translate a name that the code or the glossary uses. The reply to a Portuguese user is plain pt-BR with no mixed English words except these technical names.

## Relation to the humanizer skill

The two skills cover different things, so use them as layers. **When they disagree, this skill wins.**

| Layer | Skill | Question it answers | Wins on |
|---|---|---|---|
| Content | `humanizer` (`writing` plugin) | Does the sentence say something, or does it only sound like AI? | Staging, fake depth, inflation, sales language, borrowed authority, closers, chatbot residue, text about the previous version (its §1 to §5, §12 to §18, §22 to §25) |
| Form | `ste-writing` | Can every reader read the sentence in one way? | Words, tenses, sentence shape and length, punctuation, output format |

When both apply to one text, run them in this order:

1. **Humanizer content pass.** Cut what adds nothing: run-ups, one-line closers, "not X but Y", inflated claims, chatbot wrappers, unnamed experts.
2. **STE pass** (flag, rewrite, check again) on what is left.

The humanizer rules that suspend while this skill is in force:

- Voice and sample matching. Do not keep a personal voice, opinions, asides or humor. The text stays neutral and plain.
- Varied sentence length and anything that breaks the 20 and 25 word limits. Even rhythm is correct in STE.
- Contractions, fragments used for effect, and idioms.
- The advice to avoid repeated sentence openings (§7). A repeated opening is fine when each sentence needs it.
- Its output format (draft, list of patterns, final). Use the mode output above.

A humanizer fix that creates an STE violation is wrong: redo it in STE form. A humanizer rule that this section does not suspend still applies. The humanizer's own content fixes never override V1 to V12.

## What this skill does not do

- It does not hold a dictionary, and no official ASD-STE100 dictionary exists for Portuguese. The English specification is a licensed document owned by ASD. If the project keeps a copy or a word list, `CLAUDE.md` names its path: when it does, read that file before you judge a word, and let it override the word examples above.
- It does not make a text shorter. STE removes ambiguity. A text can get longer.
- It does not change code, behavior or the meaning of a sentence.
- Rule IDs V1 to V12 are labels of this skill. They are not ASD's rule numbers.
