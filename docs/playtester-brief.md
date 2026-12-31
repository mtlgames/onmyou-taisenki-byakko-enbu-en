# Playtester brief - Onmyou Taisenki: Byakko Enbu (PS2)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/onmyou_byakko_en.cue`), a session dir of your own, and a goal. Optional:
  `--sav` (a memory card `.ps2`; preferred, survives rebuilds) or `--state` (a `.p2s` savestate from the SAME build).
  A savestate from an older build can show stale or garbled text: when the first screens of a `--state` start look
  wrong, say so instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes below, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION --rom build/onmyou_byakko_en.cue --wait 760
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION circle
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION "lx=1.0*29" "ly=0.5*4" circle
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION circle circle --gap 120 --every 60
python -X utf8 "$(python tools/skill.py)/scripts/play.py" SESSION --back 2
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- On Windows PowerShell, resolve `$SKILL` once (`python tools/skill.py`) and pass the full path to `play.py`.
- Japanese PS2 game: **circle** confirms, **cross** cancels/backs out.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Long dialogue/cutscenes: batch `circle` presses with `--gap 120`..`180` and `--every 60`, or `--wait 300 --every 60`
  for auto-advancing voiced scenes. Every page must be read in some shot; if one fell between shots, `--back 1` and
  replay with a smaller `--every`.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, or moving the left analog stick
  (`lx=1.0*20`, `lx=-1.0*20`, `ly=1.0*20`, `ly=-1.0*20`), then `--back` and take another path.

## Watch for (each shot)
- Japanese left on screen (outside the standing non-bugs in `docs/visual-qa-brief.md` / `docs/decisions.md`:
  architectural stage kanji D12, 16 px seal/rank emblems D13, attract-mode `DEMO*.PSS` movies D14);
- garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending
  mid-sentence, an empty box where text belongs;
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question;
- freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Onmyou Taisenki: Byakko Enbu, PS2)
- **Controls (Analog Controller mode):**
  - **Boot control-select (`Scene 0x09`):** press `down` then `circle` to pick Analog Controller (default is EyeToy).
  - **Pointer-driven menus (Autosave Yes/No, Main Menu, Sub-Menus, Pause, Stage Results, Minigames):** this is an
    EyeToy-first game! Menus use a floating pointer cursor moved with the **left analog stick** (`lx=-1.0..1.0`,
    `ly=-1.0..1.0`, e.g., `"lx=1.0*25"`, `"ly=-1.0*20"`), NOT the D-pad, and confirm with `circle` (or `cross` to
    cancel/back out). In `Scene 0x01` autosave Yes/No, `"lx=1.0*29"` `"ly=0.5*4"` lands on Yes and `circle` confirms.
  - **ActionField (3D map exploration):** move with the left analog stick (`lx`/`ly`), `start` opens the Pause menu,
    `circle` interacts/confirms, `cross` cancels/backs out. Walking toward enemies or stage portals triggers battles,
    minigames, or story cutscenes.
  - **Battle (`Scene 0x0B`):** real-time action fighting (EyeToy/Analog gesture-driven). Left/right analog sticks
    (`lx`/`ly`/`rx`/`ry`) and face buttons (`circle`, `square`, `triangle`, `cross`, `l1`, `r1`) attack, guard, and
    draw seals. With `GOD=1` cheat enabled, P1 HP stays pinned so you cannot lose; still check HUD labels, timers,
    pause/help overlays, and special-move cut-ins.
  - **Story cutscenes (`Scene 0x06` / voiced subtitles):** subtitles advance automatically with voice lines (usually
    every 90–180 frames); use `--wait 360 --every 60` to read every line without skipping, or `start` if skippable.
- **Standing non-bugs (do not file):** D9 title logo (`ONMYOU TAISENKI` / `BYAKKO ENBU` / `WAR CHRONICLE`), D10
  trigram meanings (Thunder, Wind, Fire, Earth, Lake, Heaven, Water, Mountain), D11 syllable summon cards, D12 stage
  scenery kanji, D13 16 px menu icons, D14 attract movies `DEMO*.PSS`, D15 upright status dial numbers, D17
  `pts`/`sec`/`EXP`/`HP`/`Guard`/`Defense`, D19 short back-reference in sentence 2 of 6-line save warnings, D20 `FINAL`
  on the 26 px stage orb.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.p2s`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
