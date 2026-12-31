"""insert.py: stage the English build (ELF VWF/title patch, MSDA script, redrawn EBTX/LGTX textures)."""
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

import datadat
import ebtx
import gamepak
import gfx
import lgtx
import lz
import marker
import msda

ROOT = Path(__file__).resolve().parents[1]
ELF_BASE = 0x3FFF80


def _put(buf, off, data, by, orig, log):
    """Apply a write to `buf` while logging (offset, expected orig bytes, new bytes, writer) for romdiff.py."""
    end = off + len(data)
    want_orig = orig[off:end]
    if buf[off:end] != want_orig:
        raise ValueError(f"{by} at {off:#x}: buffer already modified before write")
    log.append(f"{off:X} {want_orig.hex()} {data.hex()} {by}")
    buf[off:end] = data


def elf_title_lines():
    rows = json.loads((ROOT / "script/elf.json").read_text(encoding="utf-8"))
    row = next(r for r in rows if r["id"] == "elf_1ec4d0")
    lines = tuple(row["en"].splitlines())
    if len(lines) != 2:
        raise ValueError(f"elf_1ec4d0 must have 2 lines, got {lines!r}")
    return row["jp"], lines


def patch_elf(orig_elf, widths_bytes):
    """Patch SLPS_204.17 with the relocated English save title and tools/asm/vwf.asm, returning (bytes, writes_log)."""
    _, lines = elf_title_lines()
    title, split = marker.icon_data(lines)
    buf = bytearray(orig_elf)
    log = []

    # 1. Clear old 24-byte title slot and place fullwidth English title in 64-byte alignment padding before BSS.
    old_pos = 0x1EC4D0
    expected_old = "陰陽大戦記白虎演舞".encode("cp932").ljust(56, b"\0")
    if orig_elf[old_pos:old_pos + 56] != expected_old:
        raise ValueError("unexpected original title slot in SLPS_204.17")
    _put(buf, old_pos, bytes(24), "patch_title:clear_old", orig_elf, log)

    new_pos = 0x225C40
    if orig_elf[new_pos:new_pos + 64] != bytes(64):
        raise ValueError("expected zero ELF alignment padding at 0x225C40")
    _put(buf, new_pos, title.ljust(64, b"\0"), "patch_title:new_title", orig_elf, log)

    for addr, old, new in (
        (0x52EEA0, 0x3C04005F, 0x3C040062),
        (0x52EEA8, 0x2484C450, 0x24845BC0),
        (0x52EED0, 0x3C05005F, 0x3C050062),
        (0x52EEDC, 0x24A5C450, 0x24A55BC0),
    ):
        pos = addr - ELF_BASE
        if struct.unpack_from("<I", orig_elf, pos)[0] != old:
            raise ValueError(f"unexpected title reference at {addr:#x}")
        _put(buf, pos, struct.pack("<I", new), f"patch_title:ref_{addr:#x}", orig_elf, log)

    for addr in (0x52EEB8, 0x52EEE4):
        pos = addr - ELF_BASE
        if orig_elf[pos:pos + 4] != b"\x0a\x00\x03\x24":
            raise ValueError(f"unexpected title break instruction at {addr:#x}")
        _put(buf, pos, bytes([split]), f"patch_title:split_{addr:#x}", orig_elf, log)

    # 2. Assemble tools/asm/vwf.asm onto a clean copy of orig_elf to extract exact spans, then apply via _put.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "tree").mkdir()
        (td / "tree/SLPS_204.17").write_bytes(orig_elf)
        (td / "widths.bin").write_bytes(widths_bytes)
        subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/vwf.asm"], cwd=td, check=True)
        asm_elf = (td / "tree/SLPS_204.17").read_bytes()

    if len(asm_elf) != len(orig_elf):
        raise ValueError("vwf.asm changed ELF size")
    i = 0
    n = len(orig_elf)
    while i < n:
        if asm_elf[i] != orig_elf[i]:
            j = i
            while j < n and asm_elf[j] != orig_elf[j]:
                j += 1
            _put(buf, i, asm_elf[i:j], f"vwf.asm:{i + ELF_BASE:#x}", orig_elf, log)
            i = j
        else:
            i += 1

    return bytes(buf), log


def make_bank(bank, export):
    """Build an English MSDA bank from script/<bank>.json. Non-text rows (incl. font-test) stay verbatim."""
    pages = {}
    written_text = 0
    rows = marker.script(bank)
    for row in rows:
        mid = row["msg"]
        if row["kind"] == "text":
            en = row.get("en", "")
            if not en.strip():
                raise ValueError(f"{row['id']}: missing English text")
            box = marker.group(bank, mid)
            value = en
            export.append((row["id"], box, re.sub(r"@[^@]*@", "", row["jp"]), re.sub(r"@[^@]*@", "", value)))
            written_text += 1
        else:
            value = row["jp"]
        pages.setdefault(mid, []).append(msda.encode(value))
    expected_text = sum(1 for r in rows if r["kind"] == "text")
    if written_text != expected_text:
        raise ValueError(f"{bank}: wrote {written_text} text rows, expected {expected_text}")
    return msda.pack(list(pages.items()), 1 if bank == "sample" else 128)


def _tex_hash(img):
    return hashlib.sha1(repr(img.size).encode() + img.tobytes()).hexdigest()[:12]


def _patch_textures_in_leaf(blob, en_paths):
    """Replace any redrawn EBTX/LGTX textures inside a leaf buffer. Returns (bytes, patched_count)."""
    out = None
    count = 0
    for at in ebtx.find_all(blob):
        info, img = ebtx.decode_ebtx(blob, at)
        key = _tex_hash(img)
        path = en_paths.get(key)
        if path is not None:
            if out is None:
                out = bytearray(blob)
            en_img = Image.open(path).convert("RGBA")
            encoded = ebtx.encode_ebtx(blob, en_img, at)
            if len(encoded) != info["size"]:
                raise ValueError(f"EBTX {info['name']} size changed ({len(encoded)} != {info['size']})")
            out[at:at + len(encoded)] = encoded
            count += 1
    for at in lgtx.find_all(blob):
        info, img = lgtx.decode_lgtx(blob, at)
        key = _tex_hash(img)
        path = en_paths.get(key)
        if path is not None:
            if out is None:
                out = bytearray(blob)
            en_img = Image.open(path).convert("RGBA")
            lgtx.encode_lgtx_into(out, at, en_img)
            count += 1
    return (bytes(out) if out is not None else blob), count


def _patch_container(data, en_paths, alignment=None):
    """Recursively patch textures inside PAK/LZ/PGPK containers, recompressing only changed LZ blocks."""
    magic = data[:4]
    if alignment:
        parts = gamepak.unpack_pak(data)
        new_parts, changed, total = [], False, 0
        for part in parts:
            new_part, c = _patch_container(part, en_paths)
            new_parts.append(new_part)
            total += c
            if new_part is not part and new_part != part:
                changed = True
        return (gamepak.pack_pak(new_parts, alignment) if changed else data), total

    if magic in lz.MAGICS:
        decode = lz.MAGICS[magic]
        raw, _ = decode(data)
        nested = None if raw[:4] in (b"PGPK", b"CMS2") else 128
        rebuilt, total = _patch_container(raw, en_paths, nested)
        if not total and rebuilt == raw:
            return data, 0
        patch = lz.patch_lzb if magic == b"LZB1" else lz.patch_lzw
        return patch(data, rebuilt), total

    if magic == b"PGPK":
        prefix, files = gamepak.unpack_pgpk(data)
        new_files, changed, total = [], False, 0
        for f in files:
            new_f, c = _patch_textures_in_leaf(f, en_paths)
            new_files.append(new_f)
            total += c
            if c:
                changed = True
        return (gamepak.pack_pgpk(prefix, new_files) if changed else data), total

    if magic == b"\x03\0\0\0" and data[16:20] == b"\x30\0\0\0":
        return _patch_container(data, en_paths, 16)

    return _patch_textures_in_leaf(data, en_paths)


def _patch_dd_entry(job):
    name, blob, en_paths = job
    alignment = (16 if name.startswith("DATA/SOUND/") else 128) if name.endswith(".pak") else None
    patched, count = _patch_container(blob, en_paths, alignment)
    return name, patched, count


def ensure_graphics(src_data_dat):
    """Ensure build/gfx/en/<hash>.png and build/gfx/index.tsv are up to date (redraws on missing PNG or changed inputs)."""
    if not gfx.INDEX.exists():
        if not (ROOT / "work/unpacked/index.tsv").exists():
            datadat_out = ROOT / "work/data"
            if not (datadat_out / "DATA").exists():
                subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/datadat.py"),
                                "extract", str(src_data_dat), str(datadat_out)], check=True)
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/unpack.py"),
                            str(datadat_out / "DATA"), str(ROOT / "work/unpacked")], check=True)
        gfx.scan()
    jobs = gfx.by_texture(gfx.groups())
    stamp = gfx.OUT / "draw.sha256"
    want = gfx.inputs_hash()
    missing = [k for k in jobs if not (gfx.EN / f"{k}.png").is_file()]
    stale = not stamp.is_file() or stamp.read_text(encoding="ascii").strip() != want
    if missing or stale:
        gfx.draw([])
    en_paths = {k: str(gfx.EN / f"{k}.png") for k in jobs}
    # Map every redrawn copy in index.tsv to its DATA.DAT entry name
    affected = set()
    expected_copies = 0
    for row in gfx.index():
        if row["hash"] in en_paths:
            expected_copies += 1
            src = row["source"]
            if not src.endswith(".bin"):
                raise ValueError(f"redrawn texture in loose file (not handled in DATA.DAT): {src}")
            affected.add("DATA/" + src[:-11])
    return en_paths, affected, expected_copies


def stage(src, dst):
    """Stage the patched English disc tree into `dst` from unpacked original `src`."""
    tree = dst / "tree"
    tree.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "layout.xml", dst / "layout.xml")
    for file in (src / "tree").iterdir():
        if file.is_dir():
            shutil.copytree(file, tree / file.name, dirs_exist_ok=True)
        elif file.name not in ("DATA.DAT", "SLPS_204.17"):
            shutil.copyfile(file, tree / file.name)

    data_path = src / "tree" / "DATA.DAT"
    en_paths, affected_gfx, expected_copies = ensure_graphics(data_path)

    orig_data = data_path.read_bytes()
    dd_map = {name: orig_data[off:off + size] for name, off, size, *_ in datadat.entries(orig_data)}

    # 1. Patch DATA/common.lz (font + main/prototype MSDA + redrawn textures)
    common_parts = gamepak.unpack_pak(lz.decompress_lzb(dd_map["DATA/common.lz"])[0])
    common_parts[1], widths = marker.extend_font(common_parts[1])
    widths_bytes = bytes(widths.values())
    (dst / "widths.bin").write_bytes(widths_bytes)

    elf_jp, elf_lines = elf_title_lines()
    export = [("elf_1ec4d0", "icon", elf_jp, "\n".join(elf_lines))]

    pre, files = gamepak.unpack_pgpk(common_parts[0])
    files[3] = make_bank("prototype", export)
    files[4] = make_bank("main", export)
    common_parts[0] = gamepak.pack_pgpk(pre, files)

    patched_copies = 0
    for i, part in enumerate(common_parts):
        common_parts[i], c = _patch_container(part, en_paths)
        patched_copies += c
    replacements = {"DATA/common.lz": lz.patch_lzb(dd_map["DATA/common.lz"], gamepak.pack_pak(common_parts))}

    # 2. Patch DATA/sample.pak (sample MSDA + redrawn textures)
    sample_pak_parts = gamepak.unpack_pak(dd_map["DATA/sample.pak"])
    if len(sample_pak_parts) != 1:
        raise ValueError("unexpected DATA/sample.pak structure")
    pre, files = gamepak.unpack_pgpk(lz.decompress_lzw(sample_pak_parts[0])[0])
    files[15] = make_bank("sample", export)
    sample_pgpk, c = _patch_container(gamepak.pack_pgpk(pre, files), en_paths)
    patched_copies += c
    replacements["DATA/sample.pak"] = gamepak.pack_pak([lz.patch_lzw(sample_pak_parts[0], sample_pgpk)])

    # 3. Patch all other DATA.DAT entries containing redrawn textures in parallel
    other_gfx = sorted(affected_gfx - {"DATA/common.lz", "DATA/sample.pak"})
    jobs = [(name, dd_map[name], en_paths) for name in other_gfx]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name, patched, c in pool.map(_patch_dd_entry, jobs):
            if not c:
                raise ValueError(f"{name}: expected redrawn textures, patched 0")
            replacements[name] = patched
            patched_copies += c

    if patched_copies != expected_copies:
        raise ValueError(f"patched {patched_copies} texture copies, expected {expected_copies}")

    (tree / "DATA.DAT").write_bytes(datadat.repack(orig_data, replacements))

    # 4. Patch SLPS_204.17 and record exact write log for romdiff.py
    orig_elf = (src / "tree" / "SLPS_204.17").read_bytes()
    patched_elf, elf_writes = patch_elf(orig_elf, widths_bytes)
    (tree / "SLPS_204.17").write_bytes(patched_elf)
    writes_text = "\n".join(elf_writes) + "\n"
    (dst / "elf_writes.txt").write_text(writes_text, encoding="ascii", newline="\n")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build/elf_writes.txt").write_text(writes_text, encoding="ascii", newline="\n")

    # 5. Export English text TSVs (for boxes.py), strings.tsv (for textcover.py / qa_gate.py), and widths
    for unused, name in ((False, "text.tsv"), (True, "unused.tsv")):
        with (dst / name).open("w", encoding="utf-8", newline="\n") as out:
            print("id\tgroup\tjp\ten", file=out)
            for row in export:
                if (row[1] == "unused") == unused:
                    print("\t".join(s.replace("\n", r"\n") for s in row), file=out)
    write_strings_tsv(ROOT / "build/strings.tsv")
    (dst / "widths.tsv").write_text("".join(f"{c}\t{w}\n" for c, w in widths.items()),
                                    encoding="utf-8", newline="\n")

    print(f"English staged: {len(export)} text rows, {patched_copies} texture copies "
          f"({len(en_paths)} unique) across {len(replacements)} DATA.DAT entries, {len(elf_writes)} ELF writes")


def string_code(row):
    """Hex code logged by warp.lua for textcover.py: msg ID for page 1, (0x1000000 | msg<<4 | page) for page >= 2."""
    mid = row["msg"]
    page = row["page"]
    return mid if page <= 1 else (0x1000000 | (mid << 4) | page)


def write_strings_tsv(path=ROOT / "build/strings.tsv"):
    """Write id<TAB>hex_code for all active translated rows (main MSDA text + elf_1ec4d0)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# id\thex_id\n", "elf_1ec4d0\tFF000001\n"]
    for row in marker.script("main"):
        if row["kind"] == "text":
            lines.append(f"{row['id']}\t{string_code(row):X}\n")
    path.write_text("".join(lines), encoding="utf-8", newline="\n")
    return path
