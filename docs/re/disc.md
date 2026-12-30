# Disc, ELF, archive and compression

## Disc (verified: `dumpsxiso`, `build.py`, PoC cold boot)
PS2 CD-ROM, one `MODE2/2352` track, `SYSTEM.CNF` -> `cdrom0:\SLPS_204.17;1`, VER 1.01.

| File | LBA | Size | What |
|---|---|---|---|
| `SLPS_204.17` | 97688 | 2,252,336 | Unpacked R5900 EE ELF |
| `DATA.DAT` | 98788 | 218,116,096 | `DataChain` main archive (547 files) |
| `BGM.DAT` | 205290 | 126,449,664 | `EB2ChainDH` archive of `.adm2` audio; 64-byte directory at `0x800` (**guess**) |
| `MOVIE/DEMO.PSS`, `DEMO1.PSS`, `DEMO2.PSS` | 267033.. | 11–14 MB each | Silent 512×448 MPEG-2 attract-mode gameplay clips (10–12 s each, no audio track; verified via `ffprobe` + `ffmpeg`) |
| `MODULES/*.IRX` | 97308.. | | IOP drivers (`PADMAN`, `MCMAN`, `USBD`, `EYETOY`, `MTXFILE`, `MTXADPCM`, `MTXSND`, etc.) |

No hardcoded disc LBAs exist in `SLPS_204.17` (**verified**: 0 hits for LBAs 97688, 98788, 205290, 267033; the ELF opens `\DATA.DAT;1`, `\BGM.DAT;1`, and `cdrom0:\MOVIE\DEMO*.PSS;1` via ISO9660 `sceCdSearchFile`, and a rebuilt disc with a grown `DATA.DAT` booted cleanly in `work/qa/poc/run2`).

## ELF (`SLPS_204.17`, verified)
- Entry point: `0x00400008`.
- `PH[0]`: `p_offset = 0x80`, `p_vaddr = 0x00400000`, `p_filesz = 0x225C00`, `p_memsz = 0x30F180` (`vaddr = file_off - 0x80 + 0x400000`).
- **Free space candidates** (zero runs >= `0x400` B inside `PH[0]`; **unverified** — prove with write/exec watch before using for code hooks):
  - file `0x1C6B5C` (`va 0x5C6ADC`, `0x1B4C` / 6,988 B)
  - file `0x1DA8B5` (`va 0x5DA835`, `0x17AB` / 6,059 B)
  - file `0x1E3FF1` (`va 0x5E3F71`, `0x52F` / 1,327 B)
  - Alternatively, `PH[0]` can be extended or unused debug routines repurposed if code hooks are ever needed. Because `FONT` already supports proportional VWF ASCII and `MSDA` lives in `DATA/common.lz`, code hooks may not even be needed for text.

## `DATA.DAT` (`DataChain`, verified: `tests/test_formats.py`)
- Magic `DataChain`, u32 entry count (`547`) at `0x18`, directory at `0x800`.
- Each entry is 64 bytes: `char name[48]; u32 offset; u32 size; u32 tag; u32 zero`.
- Offsets are 2048-byte aligned, non-overlapping, zero-padded gaps.
- Reader and repacker: `tools/datadat.py` (`datadat.repack(orig, {}) == orig` verified byte-identical in `tests/test_formats.py`; repacking with a grown `DATA/common.lz` booted in `work/qa/poc/run2`).

## Compression (`LZB1` / `LZW1`, verified: `tests/test_formats.py`, PoC cold boot)
Reader and packer: `tools/lz.py` (`compress_lzb`, `compress_lzw`).
- `LZB1`: 4-byte magic, u32 unpacked size, then flag bytes (LSB first): bit `1` = literal byte; bit `0` = 2-byte match `(b0, b1)` with `length = (b0 & 15) + 3` (`3..18`), `distance = ((b0 >> 4) << 8) | b1` (`1..4095`).
- `LZW1`: same on 16-bit LE words: 16-bit flag word (LSB first), `length = ((w & 15) + 2) * 2` bytes, `distance = (w >> 4) * 2` bytes. An odd unpacked size pads 1 zero byte on the last literal word (`sample.pak`).
- **Verified**: `compress_lzb` repacks 3.6 MB `common.lz` in ~13 s, decompresses byte-identical, and is accepted by the game's own decompressor on cold boot (`work/qa/poc/run2`). (Current greedy hash-table output is decompress-equal, not yet byte-identical to the original compressor; phase 3 will keep unmodified blocks verbatim or match original LZ output.)

## Containers
- **`.pak` (verified)**: u32 part count at `0x00`, then from `0x10` one `u32 offset, u32 size` per part; parts are 128-byte aligned.
- **`DATA/common.lz` (verified)**: `LZB1`-compressed `.pak` (3,632,512 bytes unpacked) with 5 parts:
  - `part[0]` (`0x000080`, `0x2BC060` B): `PGPK common` — 76 `PGWG` widgets, 107 `EBTX` textures, `PGET` effects, `FILE` sub-archive (8 entries: `SKM3`, table, `EFCT`, **`MSDA` Bank 0**, **`MSDA` Bank 1**, 3 `POS ` files), and 32 `LGTX` model textures.
  - `part[1]` (`0x2BC100`, `0x0AE610` B): `FONT` — the game's proportional VWF bitmap font (see [text.md](text.md)).
  - `part[2]` (`0x36A780`, `0x000960` B): `EBTX oet_inline.png` (32×32 swizzled `PSMT8`).
  - `part[3]` (`0x36B100`, `0x0099AC` B): `LS\x01\x02` (`SENO` index + `LPSY` data) — lip-sync mouth-shape timelines for 989 voiced scenario lines (`1000101`..`3142108`).
  - `part[4]` (`0x374B00`, `0x002228` B): 483-entry voice/event ID index table.
- **`PGPK` / `FILE` sub-archive (verified on `common.lz` and `caution.pak`)**:
  - `PGPK` + 32-byte name, holding `PGWG` (UI widgets), `PGGD`, `PGET`, `SKM3` (3D models with embedded `LGTP`/`LGTX` textures), `EBTX` (2D textures), and an optional `FILE\x00\x00` + `u16 count` + `u32 rel_offsets[count]` table (`common.lz` `0x12A0C`, 8 sub-files).
- **Event paks (299 files in `DATA/EVENT/NNN/`, verified)**:
  - `evNNN.pak`: `part[0]` = `HEj` event timeline/scene list (Maya `.scn` references, no text); `part[1]` = LZ-packed `PGPK` (contains summon calligraphy `*_TOUJYOU_*.PNG` and special-move cut-in `EBTX` textures).
  - `evNNN_NN.pak`: `part[0]` = LZ-packed `PGPK` (3D `SKM3` cutscenes; `EVENT/901/ev901_01..04.pak` hold the 9-page staff credits as `LGTX` textures on 3D planes); `part[1]` = `CMS2` camera animation; `part[2]` = 32-byte dummy stub (`written by t-yoshida\0...%s\dammy`).
- **Battle CSVs (`DATA/BATTLE/*.csv`, verified)**: plain Shift-JIS CSV (`oet_AC_deta.csv` 641 lines of shikigami stats/names; `oet_action_scale.csv` 428 lines of motion scale numbers). Names in `oet_AC_deta.csv` appear to be design/lookup metadata; HUD names come from `CHR/*/ETC.PNG` textures (see [graphics.md](graphics.md)).
