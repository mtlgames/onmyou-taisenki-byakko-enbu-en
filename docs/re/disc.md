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

## Identity test

`python -X utf8 tools/identity.py` checks the pinned BIN, extracts to a temporary directory in `work/`, rebuilds all 547 DataChain entries, writes the reconstructed archive into the extracted tree and runs the same disc packer as `build.py`. The final comparison covers every byte of the raw 311,219-sector track, including the ISO directories, ELF, audio, movies and XA overhead. The CUE refers to the new BIN filename. This test runs separately from the quick pre-commit suite.

- The first dummy run spans LBAs 25–97306. The last movie ends just before LBA 285468, leaving 25,751 sectors, including 150 postgap sectors. Fresh `dumpsxiso` 2.30 output can list only 150. The packer normalizes the final count in a separate `rebuild.xml`.
- At LBAs 51225, 76826, 81946, 87066, 92186, 97306 and 151 sectors from the end, the original XA submode is `0x89`. The first two and last of these have payload byte `0x1a` at offset 24. The final 150 sectors are zero after the 16-byte header. `restore_padding` restores the subheader through ECC only at these known padding positions, requiring an ordinary blank sector or the exact original contents. It keeps the generated sector addresses if the data grows.
- `tools/gamepak.py` rewrites 486 PAK directories (including 39 inside LZ blocks and 50 embedded sound banks) and 508 PGPK/FILE directories with 2,079 entries. FILE offsets are relative to FILE itself, with starts aligned to 128 bytes from PGPK. Entries include trailing padding. The PGPK prefix retains the widget and string tables.
- The test unpacks and writes back 932 EBTX and 2,309 LGTX native pixel and palette transfers, including a swizzle roundtrip for PSMT8 uploaded as PSMCT32. Native indices preserve duplicate palette entries. This does not test edited PNG quantization or prove that every image appears in gameplay.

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
- **Verified**: the game's own decompressor accepted a recompressed `common.lz` on cold boot (`work/qa/poc/run2`). The identity test recompresses all 222 LZB1 and 334 LZW1 blocks and checks decoded bytes and exact consumption. Greedy match choices can differ from the original encoder. After verifying the rebuilt contents, unchanged blocks keep the original tokens and regenerate zero to two trailing padding bytes.

## Containers
- **`.pak` (verified)**: u32 part count at `0x00`, then from `0x10` one `u32 offset, u32 size` per part. Parts and file ends are 128-byte aligned except for `DATA/SOUND` and embedded sound banks (16-byte alignment).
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
