# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 0. Setup in progress.
- **Done:**
  - Dump pinned in `rom.sha1`; tools fetched (see AGENTS.md); disc unpacked to `work/disc/tree`, DATA.DAT to
    `work/data/DATA`, every LZ block to `work/unpacked` (`index.tsv` lists them).
  - `emu.py --selfcheck` on the original disc: OK (boot, input, Lua).
  - `build.py` repacks the disc in seconds. Not identical yet: 157 sectors differ (`tools/imgdiff.py`), phase 3's job.
  - Head start on phase 1: archive directory and both LZ formats solved, `docs/re/disc.md`.
- **Next (phase 1, recon):**
  - Read `docs/re/disc.md`. The ELF has no Japanese strings, and the first notice screen is a texture, so expect mostly graphics
    text: decode `EBTX` (header in disc.md) to PNG, then survey every texture by name and look.
  - Prove it: change `chuui_08.png`'s pixels, repack, boot. Needs an LZB1 packer.
  - Find how event scenes show their dialogue (`HEj` / `CMS2` / `writ` parts), and what `CommonFont` draws.
  - Boot flow so far: "EyeToy not connected" notice, then either the autosave notice with a はい (Yes) button that the
    pad-driven cursor must reach (Circle), or the control-method menu (Start). Sheets: `work/qa/tour0`, `work/qa/tour1`.
- **Open bugs:** none.
- **Not checked:** keyboard input in an emulator window. This run is unattended, so only headless input was proven.
  The Qt build (`fetch_emu.py pcsx2`) isn't downloaded yet.
- **Waiting on the user:** nothing blocking. D1-D5 in `docs/decisions.md` are defaults copied from Zeroshiki; say so if
  any should differ.
