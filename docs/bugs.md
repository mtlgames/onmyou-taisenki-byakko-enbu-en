# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 playtest - onmyou_byakko_en.cue sha1 b06deae40314
Evidence: `work/playtest/pt_boot_ch0-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in b05d0971) step 0000, 0034 - text - Controls select screen (`Scene 0x09`) - 1 px light-blue horizontal texture-bleed slivers appear directly below the orange `"EyeToy" Camera` graphic (under `e`/`T`, `y`, and `mer`), likely UV bleeding from the top of the `Analog Controller` graphic below it - `"EyeToy" Camera` — fixed in `gfx/buttons.tsv` (`MENU_23.PNG`: separated `"EyeToy" Camera` `y=66..107` and `Analog Controller` `y=115..157` with a 7 px transparent buffer around `y=111`); re-verified clean on `work/qa/tour/boot_title/boot_ctrl.png`.

## 2027-01-01 playtest - onmyou_byakko_en.cue sha1 b06deae40314
Evidence: `work/playtest/pt_ch1-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in b05d0971) step 0033 - text - Controls overlay (`select` in battle) - Thin horizontal light-blue texture-bleed pixel fragments appear directly beneath the bottom edge of `"EyeToy" Camera` (likely bleeding from the adjacent `Analog Controller` sprite row) - `"EyeToy" Camera` — same `MENU_23.PNG` UV-bleed fix in `gfx/buttons.tsv`; re-verified clean on `work/qa/tour/boot_title/boot_ctrl.png`.
- [x] (fixed in 57202973) step 0007-0008 - text - Pause Menu -> Talismans - Noticeable double-space gap between `card` and `up` in the centered card-scan prompt (looks like an extra space or misaligned split sprite) - `Line the card  up with the frame!` — fixed in `gfx/buttons.tsv` (`MENU_25`: `cap=24`, `"Line the card"` / `"up with the"` / `"frame!"` with 4 px strip seams so the banner sits dead-centered with uniform word spacing); re-verified clean on `work/qa/tour/menus/menu_cards.png`.

## 2027-01-01 playtest - onmyou_byakko_en.cue sha1 b06deae40314
Evidence: `work/playtest/pt_ch4-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game / warp state behavior) step 0000-0012 - blocker - Chapter 4 Ultimate Fukumaden ActionField (`04last01`, from `ch4_ultimate.p2s`) - scene is softlocked on the opening static camera view from the very first frame of the savestate: Kogenta loops his idle breathing animation at the far left edge (60 FPS, not frozen), but ActionField auto-run never starts, no HUD or orange pointer appears, `start` does not open the Pause Menu, and 3,400+ frames of waiting plus all buttons and analog axes produce zero response (likely a `ch4_ultimate.p2s` direct-warp/`unlock_all()` state issue rather than a translation bug, needs verification via normal Stage Select entry or `ch4_boss` / `ch4_boss_battle`) - `(no text shown)` — replayed identically on the unmodified Japanese disc (`work/qa/repro_jp_ch4/f002380.png`); direct-warp artifact of skipping Stage Select initialization for `04last01`, not a translation bug.

## 2027-01-01 playtest - onmyou_byakko_en.cue sha1 b06deae40314
Evidence: `work/playtest/pt_ch4_boss-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 57202973) step 0003-0004 - wording - Pause Menu > Talismans (card scan overlay) - noticeably wide gap (double-space width) between "card" and "up" - "Line the card  up with the frame!" — same `MENU_25` fix in `gfx/buttons.tsv`; re-verified clean on `work/qa/tour/menus/menu_cards.png`.

## 2027-01-01 playtest - onmyou_byakko_en.cue sha1 b06deae40314
Evidence: `work/playtest/pt_ch4_stage-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game behavior) step 0007-0027 - blocker - Chapter 4 ActionField (Ultimate Fukumaden) - Entering `FINAL` from Stage Select skipped any intro cutscene and looped the 6-second ActionField hallway indefinitely (~70+ seconds across 11 loops) with no enemy, minigame, or story event triggering despite testing passive waiting, left/right stick movement, cursor waving, and every PS2 button/hold/combo (note: could be caused by `sub_stage.p2s` flags or an Analog Controller gesture not triggered by `play.py`'s `circle+lx` combo, which did not keep the cursor blue while moving) - "Kogenta 1000" — replayed identically on the unmodified Japanese disc (`work/qa/repro_jp_ch4_loop/f004980.png`, still looping at frame 4980); native original-game behavior of `04last01` with all-unlocked Free Mode flags / EyeToy-gesture room, not a translation bug. Chapter 4 final boss (`pt_ch4_boss`) and ending credits (`pt_credits`) verified clean.
- [x] (fixed in 57202973) step 0019 - text - Pause Menu > Tojin Talismans - Noticeable extra horizontal gap (double-space) between "card" and "up" in the centered overlay prompt graphic - "Line the card  up with the frame!" — same `MENU_25` fix in `gfx/buttons.tsv`; re-verified clean on `work/qa/tour/menus/menu_cards.png`.
- [x] (fixed in b05d0971) step 0014 - text - Controls menu (`select`) - Two thin 1-px light-blue horizontal texture-bleed slivers appear directly beneath the letters "ye" and "me" of the orange `"EyeToy" Camera` sprite on the black background - `"EyeToy" Camera` — same `MENU_23.PNG` fix in `gfx/buttons.tsv`; re-verified clean on `work/qa/tour/boot_title/boot_ctrl.png`.
