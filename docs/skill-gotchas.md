# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: emulators run at idle priority; with other projects holding the CPU at 100%, emu.py got 0 s of
  CPU and ended with exit 124 ("the emulator froze" or "starved"). Waiting for a gap in the load first
  (`tools/when_idle.py`) fixed it with no change to the disc or the route.
- `references/platform-ps2.md`: On SLPS-20417, check the actual last dummy extent after a fresh `dumpsxiso` 2.30 run (150 vs 25,751 sectors here). Even at the correct length `mkpsxiso` loses 157 XA boundary/postgap sectors including three 0x1A markers. See `build.py` and `docs/re/disc.md`.
- `references/pipeline.md` §Identity: Regenerate any asset index made before the final decoder fix. A stale failed odd-length LZW1 row hid 38 textures in `sample.pak`, including nine with text.
- `references/pipeline.md` §Extract: The final FILE in a PGPK can end immediately after a message's double NUL. Rounding the 255-byte sample MSDA to 128-byte alignment would add a byte.
- `references/pipeline.md` §Extract: A kana scan misses the all-kanji PS2 save title. Compare a fresh save's `PS2D+0xC0` with the ELF and check the separate line break at `PS2D+6`.
- `references/platform-ps2.md`: `pcsx2-headless` qa-2 sometimes dies with exit 1, both logs empty and no final.png: 2 of about 20
  runs, one on the original disc (frame 3600 of a tour), one on the rebuilt disc (4 s into the smoke). Cause unknown:
  no Windows crash event, no emulator running beside the second one. The boot route then passed 5 of 5 on each disc.
  Exit 1 with empty logs = rerun once; exit 3 (flat frame) or a repeat = a real failure.
- `references/platform-ps2.md`: `mkpsxiso` is unpacked to `tools/mkpsxiso/mkpsxiso-2.30-win64/`, with no `bin/` folder.
- `references/emulator-qa.md`: `scene_states.py` only retries on `DLL_INIT_FAILED` (`0xC0000142`), not on `pcsx2-headless` qa-2's occasional exit-1 empty-log startup flake (~2-5% of parallel runs); passing `--resume` lets a second invocation finish only the flaked scenes cleanly.
- `references/setup.md`: `when_idle.py` measures total CPU including other Idle-priority emulators, so it can stall indefinitely while Idle-priority emulators from other projects are sharing spare cores normally; check process priority classes before assuming Idle emulators are starved.
- `references/emulator-qa.md` — PS2 qa-2 can reuse `memcard1.ps2` in an existing output directory. For save creation tests give each attempt a new directory and inspect the written card. A second boot in the old directory took the load route.
- `references/platform-ps2.md` — zeroes after the icon title on disc can be mutable data in RAM. Test both the complete `icon.sys` payload at +0xC0 and byte split at +6 on a game-written card.
- `references/pipeline.md` — a proportional renderer can still centre by whole-cell count. Check each centred path with a long narrow English line and a short wide one.
- `references/translation.md`: `batches.py --selftest` breaks as soon as its ADAPTER is fitted to a game (the fixture has no `kind`, `bank`). Drop it when you copy the file.
- `references/translation.md`: the last Minor fixes after a story pass make its verdicts stale. Send all wording fixes first, then run the pass that has to stay current, and leave later Minors in `docs/polish.md`.
- `references/graphics.md` §Survey: survey standalone texture files too (`*.tx` here), not only the archives; an index built from the unpacked archives missed two.
- `references/graphics.md` §Edit: name redraws by the hash of the decoded pixels, not by file name. 3,241 textures here are 835 different ones, and several different ones share a name (`ETC.PNG`, `MENU_15.PNG`).
- `SKILL.md` §Ground rules (TSV edits): the Edit tool also drops a tab at the end of `new_string` in a `replace_all`: 16 labels lost their text column and drew nothing, and a "was it redrawn" check passed because the area had been cleared. `gfx.py` now fails on a row with a style and no text.
- `references/pipeline.md` §Checks (`jp_left.py`): with `--sjis --slots`, `spaced_runs()` still scans the whole file outside `--slots`, flagging stride-sampled bytes inside unreferenced data tables (here the reverted Japanese font-test pages 19001–19004). Exclude only those exact data spans with `--range`.
- `references/emulator-qa.md` (`pool.py`): `run_pool`'s `run(name)` callback must return an `int` exit code (`0` for ok), not a tuple; returning `(0, "ok")` made `code == 0` always false, skipped writing every marker, and retried all 86 jobs serially.
- `references/emulator-qa.md` (`qa_gate.py`): `qa_gate.py init --build` snapshots `git ls-files`; adding new tracked scripts under `tools/` after `init` makes `qa_gate.py check` treat the snapshot as stale until `init` is re-run after `git add`.
- `SKILL.md` §Ground rules (PowerShell 5.1): `Set-Content -Encoding UTF8` writes a UTF-8 BOM (`\ufeff`), which breaks the first ID in a `vqa.py` chunk TSV (`NO VERDICT: \ufeff...`); always write TSV/chunk files with Python or the file-write tool.
- `references/pipeline.md` §Release (`patchaudit.py`): recompressing whole LZ blocks from scratch after editing one small texture inside a large `.pak`/`.lz` archive changes the LZ bitstream for the untouched 3D models/assets and caused 29.6 MB carry in `patchaudit.py`; copying unchanged LZ flag groups verbatim (`tools/lz.py` `patch_lzb`/`patch_lzw`) dropped carry to 7.0 MB and the xdelta3 patch from 22.0 MB to 5.8 MB.
