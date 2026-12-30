# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (Phase 1 Research and recon complete).
- **Done:**
  - Phase 0 (2026-12-31): setup, dump pinned in `rom.sha1`, tools fetched, `emu.py --selfcheck` OK.
  - Phase 1 (2026-12-31): full RE documented in `docs/re/disc.md`, `docs/re/text.md`, `docs/re/graphics.md` (`docs/re/README.md` index).
    - **Text engine solved (`docs/re/text.md`):** all runtime strings live in `DATA/common.lz` (`PGPK common` -> `FILE[3]` Bank 0, 33 entries; `FILE[4]` Bank 1, 1,669 entries = 991 ruby + 678 translatable entries) in `MSDA` Shift-JIS format with `@CR@`, `@RB...@`, `@RP...@` control codes. `common.lz` `part[1]` (`FONT`) already includes proportional VWF ASCII (91/92 printable chars, missing `@`, `[`, `]`, and `\` in slot 1).
    - **Graphics solved (`docs/re/graphics.md`):** `tools/ebtx.py` decodes/re-encodes all 914 `EBTX` textures (354 unique PNGs, 0 failures); `tools/lgtx.py` decodes/re-encodes `SKM3`-embedded `LGTX` textures (including CSM1 CLUT and PS2 GS `PSMT8` swizzling), uncovering all 9 pages of Japanese staff credits (`EVENT/901/ev901_01..04.pak`, `e_001..e_009`). Complete graphics-text survey recorded in `docs/re/graphics.md`.
    - **Compression & archive repacking solved:** `tools/lz.py` (`compress_lzb`, `compress_lzw`) and `tools/datadat.py` (`repack`, byte-identical when unmodified) verified in `tests/test_formats.py` (12 passing tests).
    - **Cold-boot PoC verified (`work/qa/poc/run2/sheet.png`):** edited `MSDA` ID `30101` (rendered in crisp proportional VWF ASCII) and `MENU_36.PNG` (`EBTX` `はい` button) inside `common.lz`, recompressed with `LZB1`, repacked `DATA.DAT` (grown by 26 KB — proving no hardcoded LBAs), rebuilt ISO, and cold-booted cleanly in `pcsx2-headless`.
- **Next (phase 2, debug tool):**
  - Build the Lua warp/debug tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`) to reach every game mode, chapter/event cutscene, battle, minigame, calibration/options menu, and the `901:Credit` ending from a cold boot via `scene_states.py regen`.
  - Add a string viewer mode (hooking `0x458620` / `0x47E6F0` or `0x44CCF0` in `SLPS_204.17`) so any `MSDA` message ID can be displayed in the game's own box.
  - Check memory card save format (`BISLPS-20416OET`) and build save-editor cases (`--sav-cases`) if needed for unlocking modes/cards/stages.
- **Open bugs:** none in the build. (`pcsx2-headless` qa-2 occasionally exits 1 with empty logs — rerun once; see `docs/skill-gotchas.md`.)
- **Not checked:** keyboard input in an emulator window (unattended run; headless input proven).
- **Waiting on the user:** nothing blocking. D1–D7 in `docs/decisions.md` are defaults copied from Zeroshiki; say so if any should differ. Note for later: `MOVIE/DEMO*.PSS` are 3 short silent attract-mode clips with burned-in Japanese HUD; `KANJI_PIC_01..08.PNG` / `IN_1..4.PNG` are traditional Bagua trigrams.
