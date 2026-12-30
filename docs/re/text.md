# Text engine, encoding, pointers and font

Sources include disassembly of `SLPS_204.17` (`vaddr = file_off - 0x80 + 0x400000`), a fresh extraction of the original disc and an in-game cold-boot test (`work/qa/poc/run2/sheet.png`). These notes describe the original. See [marker.md](marker.md) for bank visibility, the English font patch and the 24-byte runtime limit on the original title slot.

## Where all text lives
The two common banks are in **`DATA/common.lz`** (`part[0]` -> `PGPK common` -> `FILE` sub-archive at `0x12A0C`). **`DATA/sample.pak`** has a third bank in its LZW1 block at `0x80`. Offsets below are relative to each expanded block, with exclusive ends.

| Bank | Unpacked offset | Size | Entries | Contents |
|---|---|---|---|---|
| **MSDA Bank 0** (`FILE[3]`) | `0x179380..0x179900` | 1,408 B | 33 | IDs `1..6` (ruby), `2000..4002` (early/prototype menu & minigame lines, several tagged `開発中`; keep or translate if any IDs are referenced) |
| **MSDA Bank 1** (`FILE[4]`) | `0x179900..0x195080` | 112,512 B | 1,669 | Main script, 991 ruby entries and 678 other entries including font tests and placeholders |
| **Sample** (`FILE[15]`) | `0x48E900..0x48E9FF` | 255 B | 8 | Sample display text, a fullwidth alphabet test and six minigame messages |

### Extraction and coverage

`python -X utf8 tools/extract.py check` checks the SHA-1 and unpacks the original BIN into a fresh temporary directory. It walks all 547 DataChain files, searches their raw regions and 556 expanded blocks for MSDA magic, and matches each bank to its PGPK FILE extent. It checks every pointer against a running cursor, resolves all ruby references within their bank, rebuilds all three banks and compares the committed source fields with the fresh dump. The initial unmasked CP932 scan for kana runs and names also covered the ELF, raw DataChain files and expanded blocks. That scan was a discovery aid. The automated check covers known formats and ranges, and cannot prove the absence of text built by code or drawn as graphics.

| Bank | Header + directory | Page payloads | Page + entry NULs | CC padding | Total bytes |
|---|---:|---:|---:|---:|---:|
| prototype | 412 | 920 | 66 | 10 | 1,408 |
| main | 20,044 | 89,029 | 3,343 | 96 | 112,512 |
| sample | 112 | 127 | 16 | 0 | 255 |

`python -X utf8 tools/extract.py dump --out work/fresh --lang en` creates a reference copy and refuses to overwrite files. The five JSON files in `script/` use a target field named by language. Keep edits to that field, `box`, `max`, `status`, `notes` and optional `dup`. Box measurements start unset. The source fields stay pinned.

- Each MSDA page has a stable `bank_message_page` ID. `msg` is decimal, `page` starts at 1, `ptr` is the bank-relative offset of the u32 pointer slot for the whole message, and `offset` is the bank-relative start of that page. Do not merge IDs across banks. `tools/msda.py` generates the table from canonical CP932 mappings for the vendored `tools/tbl.py`. All pages roundtrip with zero unknown byte escapes. JP keeps literal controls, newlines and blanks, excluding the NULs.
- `kind=text` covers 662 main pages, 26 prototype pages, 7 sample pages and the ELF save title. The 12 `dup` links identify repeated tutorial and interface lines for translation reuse by ID. Allow per-ID overrides. Keep identical dialogue in separate scenes independent.
- Other MSDA rows start as data. These include 997 ruby readings, the four main font tests plus sample 101, 17 single-square main placeholders and the empty prototype 2999. All are still part of the byte check. The marker pass should verify which groups actually render. The current viewer targets the main bank.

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
- **ELF `SLPS_204.17` `0x1EC4D0` (VA `0x5EC450`)** holds the actual `icon.sys` title `陰陽大戦記白虎演舞`. It matches `work/saves/base.ps2` at `PS2D+0xC0`. Code at `0x52EEA0` checks length <64 and `0x52EED0` copies the string. The ELF has only 56 contiguous bytes including its NUL before the next nonzero data. Check capacity separately from the destination limit. The second line starts at byte 10 (`PS2D+6`, set at `0x52EEB8` and `0x52EEE4`). Adjust the break for English and check a newly written save. Keep the save directory `BISLPS-20416OET` unchanged. `script/elf.json` also records the already-English fallback `ＮＯ　ＴＩＴＬＥ` at `0x1EC3B0` (VA `0x5EC330`).
- **ELF `SLPS_204.17` `0x1C3D00` (`va 0x5C3C80`)**: 192-entry half-width (`0x20..0xDF`) -> full-width Shift-JIS fallback table, used by `0x48487C` only when `0x4823B0` fails to find a single-byte glyph in `FONT`.
- **Probable metadata** in `script/metadata.json` includes 712 non-ASCII fields of `DATA/BATTLE/oet_AC_deta.csv` (stats, headers, names and planning notes) and 43 `caption=...;` properties (13 ACTIONFIELD, 30 CHR). Each slot is [archive path, LZ block offset or null for raw, byte offset within the expanded block or raw file]. The ELF names the CSV but contains no literal `caption` key. Check for display in phases 5 and 8 before changing any of these values.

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
  - Each entry holds `page_count` NUL-terminated **Shift-JIS (`cp932`)** strings followed by an extra `0x00` terminator. The two common banks use `0xCC` to align the end to 128 bytes. The sample bank ends at the last NUL, so use `alignment=1`.
- **Growth / relocation**: Rebuild common `FILE` relative offsets for `file[4..7]` (and `PGPK` / `common.lz` part sizes if `common.lz` grows). Sample is the last file in its own PGPK. `DATA.DAT` repacks cleanly with arbitrary file growth (verified).

## Control codes (verified: `0x4840D0..0x4848DC`)
The parser at `0x4846F0` scans bytes sequentially:
- `0x00`: end of page/string.
- `0x0A` (`\n`): newline.
- `@...@` (`0x40` delimiter, max 14 chars inside `@`, handled by `0x484460` and `0x4840D0`):
  - `@CR@`: center-align text (278 uses in Bank 1; keep in English where lines are centered, e.g., event subtitles and headings).
  - `@RBxxxxYYYY@` (10 chars inside `@`): draw ruby/furigana from MSDA ID `YYYY` (4 digits) with signed pixel x-offset `xxxx` (e.g. `0000`, `-001`, `0005`). **Drop in English** (2,366 uses in Bank 1; 6 in Bank 0).
  - `@RP<float>f@` / `@RP@` (e.g. `@RP0.6f@` ... `@RP@`): set / reset ruby pitch/scale (3,411 uses in Bank 1, one in Bank 0). **Drop in English**. Include the exceptional `@RP0.05@` without an f in 40031.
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
- `0x4823B0`: CP932 lead-byte check. The FONT table stores numeric codes such as `0x8197` in little-endian order.
- `0x4846F0`: Text string pre-processor (`@TAG@` parsing, ASCII fallback via `0x5C3C80`, line measurement).
- `0x68EB30`: Global array of loaded `MSDA` bank pointers.
