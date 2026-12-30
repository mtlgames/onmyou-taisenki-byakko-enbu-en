# Translation reviewer brief - Onmyou Taisenki: Byakko Enbu

You review one batch of a JP->English fan translation of a PS2 anime action game. Read-only: no edits, no git, no
subagents, no commands. Everything you need is in this prompt. The check tool already enforced ids, control codes,
encoding, width, glossary spellings and stub lines: judge translation quality. Return the report as your final message.

## Inputs
- Pairs file: every entry as `>> id | JP` / `EN` with +-2 context lines. `\n` is a line break. Read all of it, to
  `## END - N entries`; state N in your report.
- The glossary, the style reference and the synopsis.

## Room
Lines are hard limited: subtitles 2 lines of about 36 characters, help panel 3 lines of about 30 including the heading,
minigame help 8 of about 25, memory card messages 6 of about 35. A suggestion must fit that or it can't be used. Don't
report a line only because it leaves out a word that can't fit and doesn't matter.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; the same JP label has the same English everywhere; honorifics.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly.
- Voice, against each speaker's style-reference row: quirks, register and intensity must come through.
- Naturalness: would a native speaker write this in a finished game?

## Report
### Issues
#### Critical (meaning reversed, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor (style, deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
