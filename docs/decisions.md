# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 are defaults the agent took in the pre-approved run, copied from the owner's rulings on the sister project
(Onmyou Taisenki Zeroshiki, GBA). The owner can overrule any of them.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Default taken: keep honorifics, Western order, as in Zeroshiki D1. |
| D2 | 2026-12-31 | Romanization source for names | official art, earlier patch, Hepburn | Default taken: official English names where they exist, else the Zeroshiki patch's spellings (same series, same characters), else Hepburn without macrons. |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | Default taken: English, as in Zeroshiki D3. |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Default taken: engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | Default taken: none, title logo included (Zeroshiki D13: "ONMYOU TAISENKI"). |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved (harness prompt): keep going through every checkpoint, report at the end. Never publish a release or change the repo's visibility. |
| D7 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | codex (harness prompt). Replaced by D18. |
| D8 | 2026-12-31 | 体力 / ＨＰ | Stamina, Vitality, HP | Default taken: HP for both. The game shows them for the same gauge, and the menus have little room. |
| D9 | 2026-12-31 | Title logo wording | ONMYOU TAISENKI / BYAKKO ENBU, a translated title | Default taken: "ONMYOU TAISENKI" over "BYAKKO ENBU", with "WAR CHRONICLE" in the banner that held the kana reading (as Zeroshiki D13). The kana under the subtitle is dropped. |
| D10 | 2026-12-31 | Trigram seals (震 巽 離 坤 兌 乾 坎 艮) | keep the kanji, names (Zhen, Xun ..), meanings | Default taken: meanings (Thunder, Wind, Fire, Earth, Lake, Heaven, Water, Mountain), because the player has to tell them apart in the seal games. |
| D11 | 2026-12-31 | Summon cut-ins, one kanji per card | syllables, letters, keep | Default taken: name in syllables in the left column (KO / GE / N / TA), clan in the right one (OF / BYAK / KO). The number of cards is fixed. |
| D12 | 2026-12-31 | Kanji in stage art and on props | redraw, keep | Default taken: keep. Seal-script floors and pillars, worn plaques, grave boards, Isoroku's 五十六 sash and the one character on each drive are scenery; nothing has to be read. Listed with reasons in `gfx/inventory.tsv` (`kept`). |
| D13 | 2026-12-31 | Small emblems on menu sheets | redraw, keep | Default taken: keep the 16 px 印 emblems of `MENU_09` and the tiny rank orbs inside the `MENU_05` panel. English doesn't fit in 16 px. Phase 8 checks that the screens still make sense with them. |
| D14 | 2026-12-31 | Attract-mode movies `DEMO*.PSS` | leave, re-encode from patched play | Default taken: leave. Three silent clips of 10 s with a Japanese HUD. Can be recorded again from the finished patch if the owner wants. |
| D15 | 2026-12-31 | Level digits on the status dial (`MENU_05`) | tilted like the kanji, upright | Default taken: upright. The original kanji lean with the octagon's sides (`work/states/sub_status.png`: 壱 at 45°); a 6 or 7 lying upside down is hard to read. If phase 8 shows the dial turning, tilt them. |
| D16 | 2026-12-31 | Readings of the staff names in the credits | - | Default taken: names also credited in Zeroshiki keep its spelling (Tomizawa, Nanjo, Mukoyama, Synatec), Kosuke Ohori as on Wikipedia, the rest are the likely Hepburn reading. Kawano, Masaru Onozawa, Mitsutoshi Nomura, Tokutaka and Hatto come from the review agent, which cited MobyGames pages; those pages refuse automated reading, so nobody has confirmed them. The agent also reads Masahiko Saito, Takeshi Koide, Tomisawa, Tomoaki Nanjo, Mukaiyama, Yasuhiro Ohori and Synertech. |
| D17 | 2026-12-31 | 防 in the graphics | Guard, Defense | Default taken: "Guard" on the button (`GUARD.PNG`), as in the texts; "Defense" on the attack/defense marker (`KOUBOU`) and the defense talisman, where it names the side or the stat. "pts", "sec" and "EXP" beside numbers stay, as in the text score rows (flagged under D4). |
| D18 | 2027-01-01 | Review agent | claude, codex, opencode, antigravity | claude:claude-sonnet-5-6 (harness prompt), from the phase 6 fixes on. The reviews before that were made by codex. |
| D19 | 2027-01-01 | Repeated full Sony product names in 6-line save/load warnings (`main_40009_1`..`40077_1`) | repeat full names (needs extra page / wider panel), keep short back-reference in sentence 2 | Default taken: keep short back-reference ("the console", "the memory card or controller") in sentence 2. Sentence 1 of every affected message already names `memory card (8MB) (for PlayStation 2) in MEMORY CARD slot 1/2` in full, and repeating the full product names a second time does not fit the 6-line save panel. |
| D20 | 2027-01-01 | 26 px stage orb label for 極 (`MENU_03.PNG` Stage Select) | `ULTI/MATE` (2 lines), squeezed `ULTIMATE`, `FINAL` | Default taken: `FINAL`. 8-letter `ULTIMATE` does not fit cleanly inside a 26 px orb without splitting mid-word or spilling outside the circle; `FINAL` matches `HEART`/`SKILL`/`BODY` in width and legibility, while the full name "Ultimate Fukumaden" stays in the Stage Select text panel and `KIWAMI_STAGE.PNG`. |
| D21 | 2027-01-01 | Publishing v1.0 | - | The user asked to publish the game and then clean up. This lifts D6's "never publish" for v1.0 only. |
