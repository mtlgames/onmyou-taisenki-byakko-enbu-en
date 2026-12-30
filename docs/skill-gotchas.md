# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: emulators run at idle priority; with other projects holding the CPU at 100%, emu.py got 0 s of
  CPU and ended with exit 124 ("the emulator froze" or "starved"). Waiting for a gap in the load first
  (`tools/when_idle.py`) fixed it with no change to the disc or the route.
- `references/platform-ps2.md`: `dumpsxiso`/`mkpsxiso` 2.30 rebuild of this PS2 CD (no edits) is the right size but
  not identical: 157 sectors differ, mostly in the subheader (and so EDC/ECC) of dummy and end-of-area sectors.
- `references/platform-ps2.md`: `mkpsxiso` is unpacked to `tools/mkpsxiso/mkpsxiso-2.30-win64/`, with no `bin/` folder.
