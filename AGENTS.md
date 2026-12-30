# Onmyou Taisenki: Byakko Enbu (PS2) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py` -> build/onmyou_byakko_en.bin + .cue (checks the dump against `rom.sha1` first)
- Marker:   `python -X utf8 build.py --marker` -> build/marker.bin + .cue (phase 5 check includes the cold-boot tour, see `docs/re/marker.md`)
- Check:    `python -X utf8 tools/check.py` (tests + lint; the pre-commit hook runs this; needs `pip install pytest`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/onmyou_byakko_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- States:   `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom build/onmyou_byakko_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4 --resume --sav-cases "work/saves/case_*.ps2" --sav-route "760 -; 6 down; 25 -; 6 circle; 120 -; 29 lx=1.0; 4 ly=0.5; 10 -; 6 circle; 360 -" --sav-flag 683AA1=FF`
- Viewer:   `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/onmyou_byakko_en.cue --out work/qa/view --script tools/debug/warp.lua --var "VIEW_IDS='10001,12001'" --frames 1200`
- Save:     `python -X utf8 tools/debug/save.py info|edit ...` (`tools/debug/save_layout.md`; base save `work/saves/base.ps2`)
- Phase:    `python -X utf8 tools/run_check.py N` (runs phase N's check from `docs/status.json` as written)
- Unpack:   `python -X utf8 tools/datadat.py extract work/disc/tree/DATA.DAT work/data`, then `python -X utf8 tools/unpack.py work/data/DATA work/unpacked`
- Release:  `python -X utf8 tools/release.py --version X.Y` (copied from the skill in phase 9; patch + verify; never publish without the user)
- Hooks:    `git config core.hooksPath tools/hooks` once per clone.

## Paths
- Original disc: `rom/Onmyou Taisenki - Byakko Enbu (Japan).bin` + `.cue` (SLPS-20417, PS2 CD, 731,987,088 bytes; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Tools, all gitignored, each with a `SOURCE.txt`: `tools/pcsx2-headless/` (QA fork qa-2), `tools/bios/` (ps2-bios), `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Restore with `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" <name>`.
- Savestates: `work/states/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulators run at idle priority and this PC is often kept 100% busy by other projects: emu.py then gets no CPU and times out. Start emulator runs as background tasks through `python -X utf8 tools/when_idle.py -- <command>`.
- Same series as `../onmyou-taisenki-zeroshiki-en` (GBA, finished): reuse its glossary spellings.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
