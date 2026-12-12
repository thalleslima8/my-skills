# Relation to the humanizer skill and limits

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
