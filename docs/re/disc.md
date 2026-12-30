# Disc, archive and compression

First look, taken during phase 0. Phase 1 starts from here.

## Disc
PS2 CD-ROM, one MODE2/2352 track, `SYSTEM.CNF` -> `cdrom0:\SLPS_204.17;1`, VER 1.01.

| File | LBA | Size | What |
|---|---|---|---|
| SLPS_204.17 | 97688 | 2,252,336 | ELF |
| DATA.DAT | 98788 | 218,116,096 | main archive (below) |
| BGM.DAT | 205290 | 126,449,664 | `EB2ChainDH` archive of `.adm2` audio; directory at 0x800, same 64-byte rows (guess) |
| MOVIE/DEMO.PSS, DEMO1.PSS, DEMO2.PSS | 267033.. | 11-14 MB each | MPEG-2 movies |
| MODULES/*.IRX | 97308.. | | IOP drivers, `EYETOY.IRX` among them: the game can use the EyeToy camera |

## DATA.DAT (verified: tests/test_formats.py)
`DataChain` magic, u32 entry count (547) at 0x18, directory at 0x800. Each row is 64 bytes:
`char name[48]; u32 offset; u32 size; u32 tag; u32 zero`. Offsets are 2048-aligned, no two files overlap, and the
gaps between files are all zero. Reader: `tools/datadat.py`.

## Compression (verified: every block unpacks to its header size; whole-file blocks end at the file end)
Reader: `tools/lz.py`; all blocks at once: `tools/unpack.py`. No packer yet.
- `LZB1`, u32 unpacked size, then flag bytes (LSB first): 1 = literal byte, 0 = two bytes b0 b1, length
  `(b0 & 15) + 3`, distance `(b0 >> 4) << 8 | b1`.
- `LZW1`: the same on 16-bit words: length `(w & 15) + 2` words, distance `w >> 4` words. An odd header size drops
  the last word's high byte (`sample.pak`).

## Containers
- `.pak` (verified on the event, menu and caution paks): u32 part count, then from 0x10 one `u32 offset, u32 size` per
  part; parts are 128-byte aligned.
- Event paks (299): `evNNN.pak` = `HEj` part + LZ part; `evNNN_NN.pak` = LZ part + `CMS2` part + 32-byte `writ` part.
- Unpacked blocks start with `PGPK` + 32-byte name and hold `PGWG` (menu widgets), `PGGD`, `PGET`, `SKM3`, and
  `EBTX` textures. An `EBTX` header has the source file's name (`chuui_08.png`).
- `DATA/BATTLE/*.csv` are plain Shift-JIS CSV: battle stats with shikigami names and design notes. Whether any of it
  is drawn on screen is unknown.

## Where the text is
- The ELF has no kana text in Shift-JIS, EUC-JP, UTF-8 or UTF-16 (scan); only a full-width character table at
  0x1C3D00. The unpacked menu blocks have no Shift-JIS either.
- The first notice screen (autosave warning, with furigana) comes from the caution pak, whose textures are
  `chuui_07.png`, `chuui_08.png` and `title_bg1-4.png`. **Guess:** most on-screen text is pre-rendered textures, so this project
  is mainly graphics work. Still to prove: poison `chuui_08.png` and boot; survey every `EBTX`; find what the
  `FontWidget` / `CommonFont` strings in the ELF draw; find how event scenes show their dialogue (voice only, or
  textures).
