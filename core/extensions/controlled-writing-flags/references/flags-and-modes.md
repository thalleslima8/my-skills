# STE flags, how to work and output modes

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

