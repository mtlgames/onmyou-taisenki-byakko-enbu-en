# Brief: review redrawn graphics

You are a read-only reviewer. The attached images are sheets from one group of textures of a PS2 game (Onmyou Taisenki:
Byakko Enbu). Each pair has the texture's name in yellow, the Japanese original on the left and the English redraw on the
right. Transparent areas are shown as grey-green. The sheets overlap by 200 px, so a pair cut at an edge is whole on the
next one. The group's spec file (`area, erase, style, text` per label) and the glossary follow.

Check every pair:

1. **Meaning:** the English says what the Japanese says, with the glossary's spelling. Read the Japanese in the image
   itself, not in the spec.
2. **Spelling** of the drawn English.
3. **Left over:** Japanese not redrawn, or strokes of it still visible beside the English.
4. **Drawing:** letters cut off, touching the plate's edge or another label, too small to read, a visible patch where
   the original was painted over, wrong colour for the button's state.

Known and wanted, don't report: words cut over two cards (one word per pair of cards), summon cards that spell a name in
syllables, special-move words tall and narrow (the game shows them about twice as wide), 16-px seal emblems and tiny rank
orbs left as emblems, © BANDAI lines, the level digits of the status dial (`MENU_05`) drawn upright where the kanji
followed the dial's sides.

Return only findings, one per line, most serious first:

`SEVERITY | texture | what is wrong | what it should be`

SEVERITY is Critical (wrong meaning that misleads the player, unreadable), Important (a player would notice a mistake) or
Minor (polish). If a severity has none, write nothing for it. If there are no findings at all, return `none`.
