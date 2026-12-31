# Visual-QA reviewer brief - Onmyou Taisenki: Byakko Enbu (PS2)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (outside the standing non-bugs listed below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (approved project rulings in `docs/decisions.md`):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- **D9 (Title logo)**: "ONMYOU TAISENKI" over "BYAKKO ENBU" with "WAR CHRONICLE" in the reading banner;
- **D10 (Trigrams)**: Bagua trigrams translated as meanings (Thunder, Wind, Fire, Earth, Lake, Heaven, Water, Mountain);
- **D11 (Summon cut-ins)**: name in syllables on the left column (e.g. KO / GE / N / TA), clan on the right (OF / BYAK / KO), fixed card count;
- **D12 (Stage scenery kanji)**: architectural seal-script floors/pillars, worn shrines/plaques, grave boards, Isoroku's `五十六` sash, and the single decorative kanji on each Drive are kept as scenery;
- **D13 (16 px menu emblems)**: the tiny 16 px `印` emblems on the Seal Check menu (`MENU_09`) and tiny decorative rank orbs on the Status panel (`MENU_05`) are intentionally kept as icons because English does not fit in 16 px;
- **D14 (Attract-mode movies `DEMO*.PSS`)**: pre-rendered silent attract gameplay video clips retain their original burned-in Japanese HUD;
- **D15 (Status dial digits)**: level numbers 1–7 / MAX on the status octagon (`MENU_05`) are intentionally drawn upright for readability;
- **D17 (Short units)**: "pts", "sec", and "EXP" beside numbers, "HP" for stamina/HP, and "Guard" on the battle button vs "Defense" on markers/talismans;
- **D19 (6-line save/load warnings)**: sentence 1 uses the full Sony product names (`memory card (8MB) (for PlayStation 2) in MEMORY CARD slot 1/2`); sentence 2 uses short back-references ("the console", "the memory card or controller") to fit the 6-line panel;
- **D20 (`MENU_03` 26 px stage orb)**: the 4th stage orb (`極`) is labeled `FINAL` to match `HEART`/`SKILL`/`BODY` cleanly inside the 26 px circle (the full name "Ultimate Fukumaden" stays in text and `KIWAMI_STAGE.PNG`). Small stage orbs on full-frame `stress_*_stage` sheets are also inspected at 2× zoom on companion `stress_*_stage_crop` sheets.
- **Special-move zoom echo**: special-move banners animate with a semi-transparent zoom-in ghost layer before settling (identical to the original's kanji zoom effect); a doubled ghost frame during the zoom-in is the game's own animation. On `ev_sp_570` ("Four-Way Assault Slash"), the hyphen in "Four-Way" is a verified single stroke; Rangetsu's dark shoulder-armor outline sits directly behind it in the 3D scene.
- **Built-in proportional FONT metrics**: subtitle and dialogue text uses the game's own original Fontworks proportional ASCII glyphs (`DATA/common.lz` `FONT`); minor 1 px spacing differences after capitals (`R`, `B`, `T`) are native to the original font. On `events_gfx/ev_story_103` (`ev_story_103_sub`), `"Even Rangetsu...!"` (`main_15055_1`) has all three ellipsis dots verified at native size (the first dot sits right beside `u`'s outline and can look faint at sheet scale).
- **EyeToy card-scanner screen (`menus/menu_cards`)**: this screen waits for a physical Bandai Toujin-fu card in front of the EyeToy USB camera; there is no browsable list or detail view to open (all talisman descriptions `35001..35099` are verified in `dialogue_all`). Its caption `"Line the card up with the frame!"` is stitched from 3 UV strips (`MENU_25.PNG`).
- **Distant 3D arena trigram orbs (`gameplay/gp_ch4_boss`)**: floating purple trigram orbs above background 3D pillars (`Water`, etc.) are small world-space 3D props; all 8 trigram textures are redrawn in English and verified up close on `menus/menu_seals`.
- **String-viewer sheets (`dialogue_all/view_b*`)**: these display every active MSDA string inside the `Scene 0x09` `ScenarioMessage` preview box (`620 px` wide, 3 lines tall) for 100% script visual verification. Because the preview box is narrower and shorter than some native containers:
  - `intro` (`10001..10015`) and `subtitle` (`10101..18999`) are `740 px` full-screen overlays (no box border in gameplay, verified natively on `boot_caution2` and `ev_story_101..104`): lines crossing the grey `ScenarioMessage` side borders in `view_b*` are expected; flag only if text clips off the screen edges, is misspelled, has bad glyphs, or has broken wording/line breaks.
  - 6-line `save` (`40001..40077`), 8-line `minigame` (`50001..50301`), and 9-line `battle_help` (`50500..50504`) strings are taller than the 3-line `ScenarioMessage` box (verified in their full native boxes on `boot_autosave`, `boot_save_create`, `gp_mg_*`, `gp_bhelp_*`): lines past row 3 extending below the 3-line frame in `view_b*` are expected.
  - 3-line `tutorial` pages (`10201`/`10202`) sit at the same vertical position as the original's 3-line `Scene 0x09` preview (compare with the JP twin).
- **Live battle HUD gauges**: in battle scenes (`gp_story_battle`, `gp_boss_battle`, `gp_ch4_boss`), the Spirit bar and its numeric badge (`0`–`10`) update live; EN and JP captures may differ by a few Spirit segments depending on frame timing (check that the digit matches the number of filled green bar segments, not the JP digit). On `gameplay/gp_mg_tally` tile 1, the glowing blue cursor orb hovers over the left edge of the top-right `Start` badge as the route clicks it, identical to the JP sheet (the unobstructed `Start` badge is verified on `gameplay/gp_mg_seal` and `menus/menu_main`).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
