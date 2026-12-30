# Story reviewer brief - Onmyou Taisenki: Byakko Enbu

You read one chapter of a JP->English fan translation straight through, in story order, the way a player meets it,
judging what per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents, no
commands. Everything you need is in this prompt. Return the report as your final message.

## Inputs
- Chapter file: every line in order, `>> id | speaker | JP` / `EN`. `\n` is a line break. A speaker with "?" is our guess.
  Read all of it before judging, to `## END - N entries`. Chapters of menus and help text have the box name in the
  speaker column: judge those as one interface a player uses (same label, same English; clear instructions).
- The synopsis, the style reference and the glossary.

## Room
Subtitles hold 2 lines of about 36 characters, the help panel 3 of about 30 including the heading, minigame help 8 of
about 25, memory card messages 6 of about 35. A suggestion must fit that.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; nothing gives a
  later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
