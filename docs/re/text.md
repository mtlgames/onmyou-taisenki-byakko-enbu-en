# Text engine, encoding, pointers and font

All findings below are **verified** from disassembly of `SLPS_204.17` (`vaddr = file_off - 0x80 + 0x400000`), direct parsing of `DATA/common.lz`, and an in-game cold-boot test (`work/qa/poc/run2/sheet.png`).

## Where all text lives
Every runtime-drawn text string in the game lives inside **`DATA/common.lz`** (`part[0]` -> `PGPK common` -> `FILE` sub-archive at `0x12A0C`), stored in two **`MSDA`** message banks. No other `MSDA` bank exists anywhere in `DATA.DAT` (verified across all 556 unpacked LZ blocks and raw files).

| Bank | `common.lz` unpacked offset | Size | Entries | Contents |
|---|---|---|---|---|
| **MSDA Bank 0** (`FILE[3]`) | `0x179380..0x179900` | 1,408 B | 33 | IDs `1..6` (ruby), `2000..4002` (early/prototype menu & minigame lines, several tagged `開発中`; keep or translate if any IDs are referenced) |
| **MSDA Bank 1** (`FILE[4]`) | `0x179900..0x195080` | 112,512 B | 1,669 | **Main game script**: 991 ruby entries (IDs `3000..7999`) + **678 translatable entries** (IDs `10000..50504`) |

### MSDA Bank 1 ID ranges (678 non-ruby entries)
| ID range | Count | What |
|---|---|---|
| `3000..7999` | 991 | Furigana/ruby strings referenced by `@RBxxxxYYYY@` (dropped in English per glossary) |
| `10000..10999` | 73 | Opening narration, prologue & tutorial dialogue (includes the 2 multi-page entries: `10201` has 4 pages, `10202` has 3 pages) |
| `12000..12999` | 44 | Chapter 1: Heart Fukumaden (`心の伏魔殿`) event subtitles |
| `13000..13999` | 52 | Chapter 2: Technique Fukumaden (`技の伏魔殿`) event subtitles |
| `14000..14999` | 39 | Chapter 3: Body Fukumaden (`体の伏魔殿`) event subtitles |
| `15000..15999` | 53 | Chapter 4: Ultimate Fukumaden (`極の伏魔殿`) & ending subtitles |
| `19001..19004` | 4 | Developer font test strings (ASCII, fullwidth, kana, kanji) |
| `20000..20999` | 99 | Main menu & mode descriptions (`■` placeholders on unused IDs) |
| `21000..21999` | 27 | Special move (`必殺技`) descriptions |
| `30000..30999` | 35 | EyeToy camera / controller / calibration & option prompts (`30101..30103` = boot "EyeToy not connected" notice) |
| `35000..35999` | 99 | Card (`闘神符`) effect descriptions |
| `36001` | 1 | Continue prompt (`コンティニューしますか？`) |
| `38001` | 1 | Pause menu help text |
| `40000..40999` | 132 | Autosave (`40001`), Memory Card save/load/error dialogs, room & stage names |
| `50000..50504` | 19 | Minigame instructions (`封印突破`, `罠回避`, `葉切り`) & Seal Battle (`印勝負`) help |

### Other text strings on disc
- **ELF `SLPS_204.17` `0x1EC3B0` (`va 0x5EC330`)**: `ＮＯ　ＴＩＴＬＥ` (Shift-JIS fallback `icon.sys` save title). Real save directory is `BISLPS-20416OET` (`0x1EC310`). No Japanese dialogue exists in the ELF (**verified**).
- **ELF `SLPS_204.17` `0x1C3D00` (`va 0x5C3C80`)**: 192-entry half-width (`0x20..0xDF`) -> full-width Shift-JIS fallback table, used by `0x48487C` only when `0x4823B0` fails to find a single-byte glyph in `FONT`.
- **Non-display Japanese**: `DATA/BATTLE/oet_AC_deta.csv` (stat spreadsheet) and `CHR/0302ogre*.lz`, `0303wnyu*.lz`, `0304doro*.lz`, `3122bbxb01.lz` (short Maya model user-property comments ending in `;`). Verify in phase 5/8 that none of these are rendered; treat as non-text unless proven otherwise.

## `MSDA` binary & pointer format (verified: `0x47E610..0x47E900`)
- **Header (16 bytes)**:
  - `+0x00`: `b"MSDA"`
  - `+0x04`: `u32 version` (`0x00010000`)
  - `+0x08`: `u32 count`
  - `+0x0C`: `u32 table_ptr` (`0` on disc; `0x47E710` patches to `bank_addr + 0x10` on load)
- **Pointer table (`count` × 12 bytes at `+0x10`, sorted ascending by `id`)**:
  - `+0x00`: `u32 id` (binary searched by `0x47E6F0` -> `0x47E900`)
  - `+0x04`: `u8 page_count` (`1` for 1,667 entries; `4` for `10201`, `3` for `10202`; read by `0x47E610` / `0x47E6D0`)
  - `+0x05`: `u8 flag` (`1` everywhere; read by `0x47E6B0`)
  - `+0x06`: `u16 pad` (`0xCCCC`)
  - `+0x08`: `u32 str_offset` (relative to `MSDA` start; `0x47E764..0x47E778` adds `bank_addr` on load)
- **String pool**:
  - Each entry holds `page_count` NUL-terminated **Shift-JIS (`cp932`)** strings followed by an extra `0x00` terminator (double-NUL at end of entry; final entry padded to 128-byte alignment with `0xCC`).
- **Growth / relocation**: Both `MSDA` banks sit inside `PGPK common`'s `FILE` sub-archive (`0x12A0C`). When rebuilding `MSDA` in phases 5–7, update `FILE` relative offsets for `file[4..7]` (and `PGPK` / `common.lz` part sizes if `common.lz` grows). `DATA.DAT` repacks cleanly with arbitrary file growth (verified).

## Control codes (verified: `0x4840D0..0x4848DC`)
The parser at `0x4846F0` scans bytes sequentially:
- `0x00`: end of page/string.
- `0x0A` (`\n`): newline.
- `@...@` (`0x40` delimiter, max 14 chars inside `@`, handled by `0x484460` and `0x4840D0`):
  - `@CR@`: center-align text (278 uses in Bank 1; keep in English where lines are centered, e.g., event subtitles and headings).
  - `@RBxxxxYYYY@` (10 chars inside `@`): draw ruby/furigana from MSDA ID `YYYY` (4 digits) with signed pixel x-offset `xxxx` (e.g. `0000`, `-001`, `0005`). **Drop in English** (2,366 uses in Bank 1; 6 in Bank 0).
  - `@RP<float>f@` / `@RP@` (e.g. `@RP0.6f@` ... `@RP@`): set / reset ruby pitch/scale (3,411 uses in Bank 1). **Drop in English**.
  - Supported by code (`0x4840D0..0x484500`) but **0 uses** in `MSDA`: `@RC@` / `@RCrrrgggbbbaaa@` (text color), `@SPnnnn@` (char spacing), `@MSnnnn@` (typing speed), `@WTnn@` (wait frames), `@WKnn@` (work buffer substitution).

## Font (`common.lz` `part[1]`, `FONT`, verified: `0x47E7A0`, `0x4823B0`, PoC cold boot)
- Size: `714,256` bytes (`0xAE610`), magic `FONT` at `+0x00`.
- `+0x10..0xAF`: 10 font-slot descriptors of 16 bytes (`u32 glyph_count, u32 pad, u8 w0, w1, h0, h1, u32 table_ptr`). Two slots are populated:
  - **Slot 1**: `940` glyphs, 32×32 4bpp antialiased (`512` bytes/glyph), glyph table at `+0x330` (8 bytes/entry: `u16 code, u8 advance_width, u8 pad, u32 bitmap_off`).
  - **Slot 2**: `432` glyphs, 32×32 4bpp antialiased, glyph table at `+0x2090`.
- `+0xF0..0x12F`: 16-entry RGBA32 CLUT (white with PS2 alpha ramp `0x00..0x80`).
- **Built-in proportional VWF ASCII**:
  - Both slots already contain **proportional ASCII (`0x20`–`0x7E`)** with per-character pixel advance widths (e.g., `i=6, l=6, '=6, .=6, space=12, a=17, m=23, W=31`).
  - Missing ASCII codes: `@` (`0x40`, control delimiter), `[` (`0x5B`), `]` (`0x5D`), and `\` (`0x5C`, in Slot 1 only). Avoid `[` / `]` in English text or add glyphs to `FONT` in phase 5 if needed.
  - **Verified in-game**: Replacing `MSDA` ID `30101` with plain ASCII (`"EyeToy Camera NOT connected!\nVWF ASCII TEST OK!"`) rendered in crisp, proportional antialiased VWF ASCII on cold boot (`work/qa/poc/run2/f001200.png`) with zero ELF patches!

## Key ELF addresses (for Phase 2 debug tool & Phase 5 box measurement)
- `0x44CCF0`: Create/attach `FontWidget` (`$a0 = msg_id`, `$a1 = widget_name` e.g. `"ScenarioMessage"`, `$a2 = pos/rect`, `$a3 = mode`) — 36 callers across the ELF.
- `0x458620`: `FontWidget::setMessageId($a0 = widget, $a1 = msg_id)` -> calls `0x45BF50` (`lookup`).
- `0x47E6F0`: `MSDA` binary-search lookup (`$a0 = bank_ptr`, `$a1 = msg_id`) -> returns 12-byte entry pointer.
- `0x4823B0`: `FONT` glyph lookup by 16-bit code (`0x0020..0x007E` ASCII or little-endian Shift-JIS).
- `0x4846F0`: Text string pre-processor (`@TAG@` parsing, ASCII fallback via `0x5C3C80`, line measurement).
- `0x68EB30`: Global array of loaded `MSDA` bank pointers.
