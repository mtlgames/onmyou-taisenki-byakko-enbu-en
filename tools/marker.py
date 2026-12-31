"""Build the phase 5 marker disc and export the text as drawn, in FONT units."""
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

import datadat
import gamepak
import lz
import msda

ROOT = Path(__file__).resolve().parents[1]
TITLE = ("Onmyou Taisenki", "Byakko Enbu")
GLYPH = struct.Struct("<HBBI")
# The @ byte opens a control. Render a literal at-sign with the game's CP932 glyph.
TORTURE = (' !"#$%&\'()*+,-./0123456789', ':;<=>?＠ABCDEFGHIJKLMNOP',
           'QRSTUVWXYZ[\\]^_\x60abcdefgh', 'ijklmnopqrstuvwxyz{|}~  End')
# (advance budget, lines) for pre-wrapped text. Use the same limits for translations.
LIMITS = {
    "subtitle": (740, 2), "intro": (740, 1), "tutorial": (555, 3),
    "help": (620, 3), "profile": (540, 3), "eyetoy": (520, 2),
    "choice": (550, 1), "save": (725, 6), "save_short": (550, 2),
    "save_label": (405, 1), "slot": (280, 2),
    "unlock": (620, 2), "result_title": (380, 1), "result": (460, 1),
    "room": (460, 1), "minigame": (520, 8), "battle_help": (700, 9),
    "score_title": (400, 1), "score": (345, 1), "unit": (76, 1),
    "icon": (15, 2),
}


def group(bank, mid):
    if bank == "elf":
        return "icon"
    if bank != "main":
        return "unused"
    if mid < 10100:
        return "intro"
    if mid in (10201, 10202):
        return "tutorial"
    if mid < 19000:
        return "subtitle"
    if 20300 <= mid < 20400:
        return "profile"
    if 30100 <= mid < 30200:
        return "eyetoy"
    if mid == 36001:
        return "choice"
    if mid < 40000:
        return "help"
    if mid in (40059, 40064, 40065):
        return "save_label"
    if mid in (40062, 40063):
        return "slot"
    if mid < 40100:
        return "save"
    if mid < 40200:
        return "save_short"
    if mid < 40211:
        return "unlock"
    if mid < 40221:
        return "result_title"
    if mid == 40281:
        return "score"
    if mid < 40300:
        return "result"
    if mid < 50000:
        return "room"
    if mid >= 50500:
        return "battle_help"
    if mid % 100 == 1:
        return "minigame"
    if mid == 50006:
        return "unit"
    return "score" if mid % 100 else "score_title"


def extend_font(font):
    """Insert sorted entries in both glyph tables. Keep all original Japanese glyphs."""
    if font[:4] != b"FONT" or len(font) != 714256:
        raise ValueError("unexpected FONT")
    header = bytearray(font[:0x330])
    tables = []
    widths = {}
    for slot, base in enumerate((0x330, 0x2090), 1):
        count, = struct.unpack_from("<I", header, 16 + slot * 16)
        table = {code: (w, font[b:b + 512]) for code, w, _, b in
                 GLYPH.iter_unpack(font[base:base + count * 8])}
        for char in "[]":
            # Low nibble first. Match the weight and baseline of the parentheses.
            tile = bytearray(512)
            for y in range(2, 31):
                for x in range(10):
                    if y < 6 or y >= 27 or (x < 4 if char == "[" else x >= 6):
                        tile[y * 16 + x // 2] |= 15 << (4 * (x % 2))
            table[ord(char)] = 11, tile
        if 92 not in table:
            w, slash = table[47]
            tile = bytearray(512)
            for y in range(32):
                for x in range(w):
                    p = y * 32 + w - 1 - x
                    tile[y * 16 + x // 2] |= ((slash[p // 2] >> (4 * (p % 2))) & 15) << (4 * (x % 2))
            table[92] = w, tile
        struct.pack_into("<I", header, 16 + slot * 16, len(table))
        tables.append(table)
        for c in range(32, 127):
            char = "＠" if c == 64 else chr(c)
            # The engine draws space as 0.3 cells and adds 3 screen units
            # per glyph (5 FONT units at the standard 19/32 scale).
            advance = 10 if c == 32 else table[0x8197 if c == 64 else c][0]
            widths[char] = max(widths.get(char, 0), advance + 5)
    start = (len(header) + sum(map(len, tables)) * 8 + 15) & ~15
    pixels = bytearray()
    for table in tables:
        for code, (w, tile) in sorted(table.items()):
            header.extend(GLYPH.pack(code, w, 0xcc, start + len(pixels)))
            pixels.extend(tile)
    return bytes(header).ljust(start, b"\0") + pixels, widths


def width(line, widths):
    return sum(widths[c] for c in line)


def ruler(prefix, limit, widths):
    text = prefix
    sample = " The quick brown fox jumps over the lazy dog." if prefix.startswith("[") else " Little lilies lift in still light. "
    for c in sample * 3:
        if width(text + c + "!", widths) > limit:
            break
        text += c
    while width(text + "i!", widths) <= limit:
        text += "i"
    return text + "!"


def tag_id(box, mid):
    """The id a marker shows. [50006] is wider than the unit column, so that one row shows its last digit."""
    return str(mid)[-1] if box == "unit" else str(mid)


def marker(row, box, widths):
    mid = row["msg"]
    limit, lines = (480, 2) if box == "unused" else LIMITS[box]
    page = "." + str(row["page"]) if mid in (10201, 10202) else ""
    tag = f"[{tag_id(box, mid)}{page}]"
    center = "@CR@" if "@CR@" in row["jp"] else ""
    if mid == 40001:
        return "\n".join([ruler(tag, limit, widths), *TITLE, *(ruler(str(i), limit, widths) for i in range(4, lines + 1))])
    return center + "\n".join(ruler(tag if not n else str(n+1), limit, widths) for n in range(lines))


def script(bank):
    return json.loads((ROOT / "script" / f"{bank}.json").read_text(encoding="utf8"))


def make_bank(bank, widths, export):
    pages = {}
    for row in script(bank):
        mid = row["msg"]
        value = row["jp"]
        if row["kind"] == "text":
            box = group(bank, mid)
            value = marker(row, box, widths)
            export.append((row["id"], box, re.sub(r"@[^@]*@", "", row["jp"]), value.removeprefix("@CR@")))
        elif bank == "main" and row["kind"] == "font-test":
            value = TORTURE[mid - 19001]
        pages.setdefault(mid, []).append(msda.encode(value))
    return msda.pack(list(pages.items()), 1 if bank == "sample" else 128)


def icon_data(lines):
    first, second = lines
    if not all(line and line.isascii() and line.isprintable() and len(line) <= 16 for line in lines):
        raise ValueError("invalid PS2 title line")
    title = "".join(chr(ord(c) + 0xfee0) if c != " " else "　" for c in first + second).encode("cp932")
    if len(title) > 62:
        raise ValueError("title exceeds ELF slot")
    return title, len(first) * 2


def patch_title(elf, lines):
    title, split = icon_data(lines)
    data = bytearray(elf)
    pos = 0x1ec4d0
    if data[pos:pos + 56] != "陰陽大戦記白虎演舞".encode("cp932").ljust(56, b"\0"):
        raise ValueError("unexpected title slot")
    # The apparent padding after the 24-byte title slot is live data in RAM.
    # Use the final 64 bytes of initialized segment padding before BSS instead.
    data[pos:pos + 24] = bytes(24)
    if data[0x225c40:0x225c80] != bytes(64):
        raise ValueError("expected ELF alignment padding")
    data[0x225c40:0x225c80] = title.ljust(64, b"\0")
    for addr, old, new in ((0x52eea0, 0x3c04005f, 0x3c040062), (0x52eea8, 0x2484c450, 0x24845bc0),
                           (0x52eed0, 0x3c05005f, 0x3c050062), (0x52eedc, 0x24a5c450, 0x24a55bc0)):
        pos = addr - 0x400000 + 128
        if struct.unpack_from("<I", data, pos)[0] != old:
            raise ValueError("unexpected title reference")
        struct.pack_into("<I", data, pos, new)
    for addr in (0x52eeb8, 0x52eee4):
        pos = addr - 0x400000 + 128
        if data[pos:pos + 4] != b"\x0a\x00\x03\x24":
            raise ValueError("unexpected title break instruction")
        data[pos] = split
    return bytes(data)


def stage(src, dst):
    tree = dst / "tree"
    tree.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "layout.xml", dst / "layout.xml")
    for file in (src / "tree").iterdir():
        if file.is_dir():
            shutil.copytree(file, tree / file.name, dirs_exist_ok=True)
        elif file.name not in ("DATA.DAT", "SLPS_204.17"):
            shutil.copyfile(file, tree / file.name)
    elf = (src / "tree" / "SLPS_204.17").read_bytes()
    (tree / "SLPS_204.17").write_bytes(patch_title(elf, TITLE))
    data = (src / "tree" / "DATA.DAT").read_bytes()
    blobs = {name: data[offset:offset + size] for name, offset, size, *_ in datadat.entries(data)
             if name in ("DATA/common.lz", "DATA/sample.pak")}
    common = gamepak.unpack_pak(lz.decompress_lzb(blobs["DATA/common.lz"])[0])
    common[1], widths = extend_font(common[1])
    (dst / "widths.bin").write_bytes(bytes(widths.values()))
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/vwf.asm"], cwd=dst, check=True)
    export = [("elf_1ec4d0", "icon", script("elf")[1]["jp"], "\n".join(TITLE))]
    pre, files = gamepak.unpack_pgpk(common[0])
    files[3] = make_bank("prototype", widths, export)
    files[4] = make_bank("main", widths, export)
    common[0] = gamepak.pack_pgpk(pre, files)
    blobs["DATA/common.lz"] = lz.compress_lzb(gamepak.pack_pak(common))
    pre, files = gamepak.unpack_pgpk(lz.decompress_lzw(blobs["DATA/sample.pak"], 128)[0])
    files[15] = make_bank("sample", widths, export)
    blobs["DATA/sample.pak"] = gamepak.pack_pak([lz.compress_lzw(gamepak.pack_pgpk(pre, files))])
    (tree / "DATA.DAT").write_bytes(datadat.repack(data, blobs))
    for unused, name in ((False, "text.tsv"), (True, "unused.tsv")):
        with (dst / name).open("w", encoding="utf8", newline="\n") as out:
            print("id\tgroup\tjp\ten", file=out)
            for row in export:
                if (row[1] == "unused") == unused:
                    print("\t".join(s.replace("\n", r"\n") for s in row), file=out)
    (dst / "widths.tsv").write_text("".join(f"{c}\t{w}\n" for c, w in widths.items()), encoding="utf8")
    print(f"{len(export)} marker rows, {len(widths)} printable characters")
