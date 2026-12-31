# English marker disc and measured windows

Run `python -X utf8 tools/run_check.py 5` from the repo root. The check waits for CPU, builds
`build/marker.bin` and its cue, opens the repacked DataChain entries, checks the message
pages and runs the emulator from reset. It finishes with the save check and the skill's
`boxes.py`. For just the disc run `python -X utf8 build.py --marker`. This stages edits in
`work/marker/tree` and leaves `work/disc/tree` and the ordinary build alone.

## Translation limits

Use `marker.group(bank, msg)` and `marker.LIMITS` in the batch exporter. Each limit is
a maximum sum of advances **per stored line** and a maximum number of lines per page.
`docs/boxes.tsv` repeats the measurements with a screenshot for each group. Its note
starts with the line count. Shots are regenerated locally under `work/qa/marker`.
`work/marker/widths.tsv` contains character, tab, integer advance. Read it without
stripping the space entry. Pass plain displayed lines to `marker.width`. Use newlines
at word boundaries. Include headings in the line count. Keep the original first-page
`@CR@` where present and remove ruby and ruby pitch. Use CP932 `＠` for a literal at-sign.
The other 94 printable characters use ASCII. The font test pages 19001–19004 exercise
these glyphs, punctuation and a double space, and should revert to data on release.

The foreground is measured in units of the original 32-pixel font cell. At the
standard 19-unit size the trace at 0x483424 shows an advance of glyph width × 19/32
plus 3. Space advances 0.3 × 19 plus 3. Rounding these to font units gives glyph
width plus 5 and a 15-unit space. The framebuffer and output PNG have different
scales. There is a little headroom for rounding, shadow and size differences. Test
the translated lines again in their actual scenes, especially the right edge and
the vertical space above prompts. The marker uses wider glyphs on the first line
and narrow ones on subsequent lines to exercise the character count separately.
It totals 65,247 bytes against 32,573 CP932 source bytes after removing the Japanese
markup, across the three banks. This ratio describes displayed text. The original
raw pool also stores thousands of ruby tags.

## What the check covers

- The marker build writes all 695 candidate MSDA pages, including prototype and
  sample, and an English save title. Markers carry the decimal message ID and a
  page suffix for 10201 and 10202. Every packed page is checked for ID, page number,
  alignment tag, marker and width. The skill's `jp_left.py` scans decompressed
  message slots including continuation pages with `--kanji-runs --min 2`.
  Ruby dictionaries, placeholders and diagnostic data are checked separately.
- `work/marker/text.tsv` holds the 662 main candidates and the ELF title. The
  route log traces the actual bank count at 0x47E6F0. Even requests for 2000
  and 1000 in the viewer search the 1,669-entry main bank and give blank panels.
  No tested route fetched a prototype or sample entry. Keep the 33 inactive
  candidates in `work/marker/unused.tsv` for rechecking if a new path reaches them.
- The 712 CSV and 43 caption locations stay data. The ELF loads the battle CSV
  at 0x419C50, sends it to 0x5933D0 and reuses the input buffer. At 0x593644
  the parser steps past the name and compares the element against the strings
  at 0x5F5A68 (water, metal, earth, fire and wood). Translating those keys
  would change game logic. The ELF has no literal caption key. No caption or
  CSV name appeared as live script in the tested scenes. Graphics remain in
  [the graphics survey](graphics.md), including the menu art above the markers.
- The opening narration, event subtitles, message panel, three EyeToy blocks,
  memory-card messages, Continue, stage results, minigame instructions and the
  tally are native screen tests. Reaching the tally needs the Start input
  followed by the score state hook. 50500 is forced through the instruction
  window. The viewer uses the game's ScenarioMessage panel for the compact
  profile, short save and slot labels, unlock and paged tutorial tests. These
  are conservative measured fits in that panel. They cannot establish a
  different layout or prove natural reachability. Revisit them when touring
  the English build. The last pages are tested by sending zero-based page
  indices 3 and 2 to 0x47E610. Its reader advances over NULs to the requested
  page. The preprocessor writes at widget +0x888, followed by a second buffer
  at +0xC8A (0x402 bytes apart). The marker pages stay below that bound.
- The check verifies the full title and split in a new card's `icon.sys`. The
  picture with 40001 is an in-game two-line preview. The PS2 system browser
  itself was outside the headless tour. This check cannot detect Japanese
  in artwork, movies or unvisited code paths.

## Engine edits to carry into insertion

1. `marker.extend_font` preserves the two sorted FONT tables, adds square brackets,
   fills slot 1's missing backslash and rebases all bitmaps. The glyph tables use
   eight-byte entries. A low nibble precedes a high nibble in each pixel pair.
2. `tools/asm/vwf.asm` reserves the ASCII half of the fallback conversion table at
   0x5C3C80 for a width lookup and measurement routine. The sole original reference
   is at 0x48487C. The lower bound at 0x484864 now excludes ASCII. The parser at
   0x4848D0 accumulates widths into the widget's line counters. Both centering
   paths at 0x4839A0 and 0x483BBC now subtract half the scaled advance from 256.
   Otherwise a long line starts off-screen because every Latin letter counts
   as a full cell. The double-byte path assumes the only English double-byte
   glyph is the at-sign. Extend this before adding symbols. Keep the actual
   draw's existing per-glyph advances.
3. The tally uses the same constructor for each minigame. Move the score column's
   right edge from 416 to 384 and the unit from 425 to 393. This leaves the left
   labels 345 units beside a five-digit value ("Obstacles Broken" is 327) and the
   unit 76 ("pts" is 60). The tag [50006] is 150 wide, so its marker shows `[6]`
   (`marker.tag_id`). Phase 5 first put the columns at 330 and 339 to fit that tag,
   which cut the labels to 290.
4. The title at 0x5EC450 has 56 apparent bytes of space. Bytes starting at +24
   changed to B0 04 during a real save. Move the string to 0x625BC0, the last
   64 bytes of segment padding before the startup clear at 0x625C00. Adjust
   both references, including the length check, and both line-break constants
   at 0x52EEB8 and 0x52EEE4. Keep the original save directory. The title is
   fullwidth Onmyou Taisenki / Byakko Enbu, 52 bytes plus NUL, second line
   at byte 30.
