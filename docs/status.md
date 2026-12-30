# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (Phase 3 Identity build complete).
- **Done:**
  - Phase 0 (2026-12-31): setup, dump pinned in `rom.sha1`, tools fetched, `emu.py --selfcheck` OK.
  - Phase 1 (2026-12-31): full RE documented in `docs/re/disc.md`, `docs/re/text.md`, `docs/re/graphics.md` (`docs/re/README.md` index). Text (`MSDA` in `common.lz` + proportional VWF ASCII `FONT`), graphics (`tools/ebtx.py`, `tools/lgtx.py`, full Japanese graphics-text survey including `EVENT/901` credits), LZ packer (`tools/lz.py`), `DATA.DAT` repacker (`tools/datadat.py`), and cold-boot PoC verified.
  - Phase 2 (2026-12-31): complete debug tool, string viewer, and PS2 memory card save editor (`docs/re/debug.md`, `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, `tools/debug/save.py`, `tools/debug/save_layout.md`, `tests/test_save.py`).
    - **Scene warps (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`):** cold-boot warps through `g_SceneManager` (`0x668E60`) + `0x41A240` hook, Main Menu -> Sub-Menu hook (`0x5456EC`/`0x545708`/`0x5457B0` + `0x53A240`), ActionField portal/minigame hook (`0x48965C`/`0x489804` + `0x4B7E00`), Battle encounter hook (`0x4CAFB4`), Stage Results/Continue hook (`0x57F254`), and `GOD=1`/`FAST=1` cheats. Covers **40 distinct scenes**: boot/EyeToy/autosave/control-select, caution1/logos/caution2/title-demo/title/calibration, Main Menu + all 9 Sub-Menus, Prologue + Chapters 1–4, normal/boss/Ch4-boss battles, pause menu, stage results, continue prompt (`36001`), all 4 minigame types, summon/story/special-move events, and the `901:Credit` ending roll.
    - **String viewer (`VIEW_ID` / `VIEW_IDS` + `LOG_TEXT=1`):** hooks `FontWidget::setMessageId` (`0x458620`) on `Scene 0x09` (`操作方法`), displays arbitrary `MSDA` IDs in the game's own `ScenarioMessage` box (~10 strings/s in one cold boot), and logs `TEXT <hex id>` for `textcover.py`.
    - **PS2 Memory Card save editor (`tools/debug/save.py`):** full PS2 MCFS `.ps2` reader + in-place writer with 128-byte Hamming ECC, 64-bit Knuth LCG XOR cipher (`0x52F380`), and byte-sum checksum (`0x52F340`). Generated game-written base save `work/saves/base.ps2` and edited test cases `work/saves/case_unlocked.ps2` and `work/saves/case_maxrank.ps2`.
    - **Phase 2 check verified (`tools/run_check.py 2`):** `42/42 ok` (40 scenes with distinct `.p2s` states + proof shots in `work/states/` + 2 edited `.ps2` saves verified loading `683AA1=FF` on cold boot), `tools/check.py` 15/15 tests passing.
  - Phase 3 (2026-12-31): `python -X utf8 tools/run_check.py 3` passed. Fresh unpack and repack matched every byte of the BIN (731,987,088 bytes, SHA-1 `d78280ff2de7827fee1f572c27fc18751ba623f3`). The normal build matched too, cold-boot smoke passed, and `tools/check.py` passed 19 tests.
    - `tools/identity.py` verifies 547 entries, 486 PAKs, 508 PGPKs, 2,079 FILE entries, 556 LZ blocks (recompression tested separately, unchanged tokens preserved) and 3,241 native textures. See `docs/re/disc.md` for the dummy-sector fix and `tools/gamepak.py` for the container APIs.
    - Refreshed `work/unpacked/` with zero failures. The old texture index missed `sample.pak`. Include its nine text assets from `docs/re/graphics.md` group D when regenerating the graphics inventory.
- **Next (phase 4, extract):**
  - Extract both MSDA banks from `DATA/common.lz` (PAK part 0, PGPK FILE entries 3 and 4). See `docs/re/text.md` and the skill's pipeline §Extract. Prove complete range coverage and byte-exact decode/encode roundtrips.
- **Open bugs:** none in the build. (`pcsx2-headless` qa-2 occasionally exits 1 with empty logs on parallel startup — `--resume` retries cleanly; see `docs/skill-gotchas.md`.)
- **Not checked:** keyboard input in an emulator window (unattended run; headless input proven).
- **Waiting on the user:** nothing blocking. D1–D7 in `docs/decisions.md` are defaults copied from Zeroshiki; say so if any should differ. Note for later: `MOVIE/DEMO*.PSS` are 3 short silent attract-mode clips with burned-in Japanese HUD; `KANJI_PIC_01..08.PNG` / `IN_1..4.PNG` are traditional Bagua trigrams.
