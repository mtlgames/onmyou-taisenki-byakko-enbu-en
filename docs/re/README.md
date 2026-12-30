# Reverse-engineering notes

One file per subsystem (disc/containers, text/font engine, graphics/textures). Every finding is marked with how far it
is proven, so a later session does not build on a guess:

- **verified** — proven by disassembly + decoded known data, a roundtrip test, or a cold-boot emulator test.
- **guess** — inferred from byte patterns; promote to verified before code depends on it.

Addresses are for the dump in `rom.sha1` (`SLPS_204.17` loaded at `0x00400000` from file offset `0x80`).

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc layout, ELF map & free space, DataChain archive, LZB1/LZW1 compression, `.pak`/`PGPK`/`FILE`/event containers, movies | verified (archive, LZ, ELF map, PoC boot); BGM.DAT guessed |
| [text.md](text.md) | `MSDA` message banks, pointer table, Shift-JIS + proportional VWF ASCII `FONT`, `@TAG@` control codes, ELF text/save strings | verified (disasm + PoC cold boot) |
| [marker.md](marker.md) | English font additions, centering, title relocation, box measurements and exclusions | verified on the marker disc, viewer-only coverage flagged |
| [graphics.md](graphics.md) | `EBTX` and `LGTX` (SKM3) texture formats, swizzling/CSM1 CLUT, complete Japanese graphics-text survey (including credits) | verified (all 914 EBTX + credits LGTX decoded; PoC cold boot) |
| [debug.md](debug.md) | `g_SceneManager`, all 18 scenes & 9 sub-menus, event/minigame/battle hooks, string viewer, save RAM | verified (40 scenes + 2 edited saves + string viewer in `pcsx2-headless`) |
