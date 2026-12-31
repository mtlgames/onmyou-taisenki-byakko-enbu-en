"""phase7_check.py: exits 0 when English insertion, fit, graphics re-import, polish and smoke all pass.

Checks (docs/status.json, phase 7):
1. docs/polish.md has zero unchecked items (`- [ ]`);
2. tools/phase6_check.py passes (script lint, 0 unread lines, current story-pass verdicts, gfx.py check);
3. tools/check.py passes (all unit tests incl. ELF romdiff/branch-safety + batches.py lint);
4. build.py builds build/onmyou_byakko_en.bin + .cue from work/disc -> work/en;
5. romdiff.py verifies work/en/tree/SLPS_204.17 against work/disc/tree/SLPS_204.17 with build/elf_writes.txt;
6. Leaf-level DATA.DAT audit:
   - only DATA/common.lz, DATA/sample.pak and the redrawn-graphics entries changed; all other entries byte-identical;
   - all 3 MSDA banks match script/*.json (non-text incl. font-test verbatim JP) and pass jp_left.py --slots;
   - all 530 redrawn texture copies (276 unique hashes) decode back pixel-identical to PS2-roundtripped build/gfx/en/;
   - all non-redrawn textures inside modified entries are byte-identical to original;
7. boxes.py verifies work/en/text.tsv against docs/boxes.tsv;
8. Cold-boot smoke test passes on build/onmyou_byakko_en.cue (via tools/when_idle.py)."""
import hashlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

import datadat
import ebtx
import gamepak
import gfx
import insert
import lgtx
import lz
import marker
import msda
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
ORIG_TREE = ROOT / "work/disc/tree"
EN_STAGE = ROOT / "work/en"
EN_TREE = EN_STAGE / "tree"


def run(cmd, label):
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       errors="replace")
    print(f"== {label}: {'ok' if r.returncode == 0 else f'FAILED ({r.returncode})'}", flush=True)
    if r.stdout.strip():
        lines = r.stdout.strip().splitlines()
        if r.returncode:
            print("\n".join(lines[-80:]), flush=True)
        else:
            print("\n".join(lines[-8:]), flush=True)
    if r.returncode:
        sys.exit(r.returncode)


def check_polish():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    unchecked = [f"L{i}: {l}" for i, l in enumerate(lines, 1) if l.lstrip().startswith("- [ ]")]
    if unchecked:
        print("== polish.md: FAILED")
        print("\n".join(unchecked[:30]))
        sys.exit(1)
    print(f"== polish.md: ok ({sum(l.lstrip().startswith('- [x]') for l in lines)} items ticked)")


def _expected_ps2_rgba(en_img, orig_blob, kind, at):
    """Roundtrip an EN image through the exact PS2 encoder/decoder to account for 7-bit GS alpha."""
    if kind == "EBTX":
        enc = ebtx.encode_ebtx(orig_blob, en_img, at)
        return ebtx.decode_ebtx(enc, 0)[1]
    buf = bytearray(orig_blob)
    lgtx.encode_lgtx_into(buf, at, en_img)
    return lgtx.decode_lgtx(bytes(buf), at)[1]


def _audit_pair(orig_blob, new_blob, en_paths, alignment=None, skip_leaves=()):
    """Compare original and built container trees leaf-by-leaf, verifying all redrawn and untouched textures."""
    magic = orig_blob[:4]
    if alignment:
        a_parts, b_parts = gamepak.unpack_pak(orig_blob), gamepak.unpack_pak(new_blob)
        if len(a_parts) != len(b_parts):
            raise ValueError(f"PAK part count changed ({len(a_parts)} -> {len(b_parts)})")
        redrawn = untouched = 0
        for i, (ap, bp) in enumerate(zip(a_parts, b_parts)):
            if i in skip_leaves:
                continue
            r, u = _audit_pair(ap, bp, en_paths)
            redrawn += r
            untouched += u
        return redrawn, untouched

    if magic in lz.MAGICS:
        if new_blob[:4] != magic:
            raise ValueError(f"LZ magic changed ({magic!r} -> {new_blob[:4]!r})")
        decode = lz.MAGICS[magic]
        a_raw, _ = decode(orig_blob)
        b_raw, _ = decode(new_blob)
        nested = None if a_raw[:4] in (b"PGPK", b"CMS2") else 128
        return _audit_pair(a_raw, b_raw, en_paths, nested, skip_leaves)

    if magic == b"PGPK":
        a_pre, a_files = gamepak.unpack_pgpk(orig_blob)
        b_pre, b_files = gamepak.unpack_pgpk(new_blob)
        if a_pre != b_pre or len(a_files) != len(b_files):
            raise ValueError("PGPK header or file count changed")
        redrawn = untouched = 0
        for i, (af, bf) in enumerate(zip(a_files, b_files)):
            if i in skip_leaves:
                continue
            r, u = _audit_pair(af, bf, en_paths)
            redrawn += r
            untouched += u
        return redrawn, untouched

    if magic == b"\x03\0\0\0" and orig_blob[16:20] == b"\x30\0\0\0":
        return _audit_pair(orig_blob, new_blob, en_paths, 16)

    # Leaf level: check every EBTX and LGTX, plus ensure all non-texture bytes are identical
    if len(orig_blob) != len(new_blob):
        raise ValueError(f"leaf size changed ({len(orig_blob)} -> {len(new_blob)})")
    a_mut = bytearray(orig_blob)
    redrawn = untouched = 0
    for kind, mod, decode in (("EBTX", ebtx, ebtx.decode_ebtx), ("LGTX", lgtx, lgtx.decode_lgtx)):
        a_offs = list(mod.find_all(orig_blob))
        b_offs = list(mod.find_all(new_blob))
        if a_offs != b_offs:
            raise ValueError(f"{kind} offsets changed")
        for at in a_offs:
            info, orig_img = decode(orig_blob, at)
            key = hashlib.sha1(repr(orig_img.size).encode() + orig_img.tobytes()).hexdigest()[:12]
            if key in en_paths:
                _, new_img = decode(new_blob, at)
                en_img = Image.open(en_paths[key]).convert("RGBA")
                want = _expected_ps2_rgba(en_img, orig_blob, kind, at)
                if new_img.tobytes() != want.tobytes():
                    raise ValueError(f"{kind} {info['name']} ({key}) pixel mismatch in built disc")
                # Copy patched span onto a_mut so we can assert all bytes outside redrawn textures are unchanged
                if kind == "EBTX":
                    a_mut[at:at + info["size"]] = new_blob[at:at + info["size"]]
                else:
                    for s, n in info["pix_spans"] + info["clut_spans"]:
                        a_mut[s:s + n] = new_blob[s:s + n]
                redrawn += 1
            else:
                untouched += 1
    if bytes(a_mut) != new_blob:
        raise ValueError("unexpected byte diff outside redrawn textures in leaf")
    return redrawn, untouched


def _audit_entry_job(job):
    name, orig_blob, new_blob, en_paths = job
    alignment = (16 if name.startswith("DATA/SOUND/") else 128) if name.endswith(".pak") else None
    return name, *_audit_pair(orig_blob, new_blob, en_paths, alignment)


def audit_data_dat():
    en_paths, affected_gfx, expected_copies = insert.ensure_graphics(ORIG_TREE / "DATA.DAT")
    orig_data = (ORIG_TREE / "DATA.DAT").read_bytes()
    new_data = (EN_TREE / "DATA.DAT").read_bytes()
    orig_entries = datadat.entries(orig_data)
    new_entries = datadat.entries(new_data)
    if len(orig_entries) != len(new_entries) or [e[0] for e in orig_entries] != [e[0] for e in new_entries]:
        raise ValueError("DATA.DAT entry list changed")

    orig_map = {n: orig_data[o:o + s] for n, o, s, *_ in orig_entries}
    new_map = {n: new_data[o:o + s] for n, o, s, *_ in new_entries}
    allowed_modified = affected_gfx | {"DATA/common.lz", "DATA/sample.pak"}

    for name in orig_map:
        if name not in allowed_modified and orig_map[name] != new_map[name]:
            raise ValueError(f"unexpected modification in DATA.DAT entry {name}")

    # Verify common.lz (font, main/prototype MSDA, and textures)
    orig_common = gamepak.unpack_pak(lz.decompress_lzb(orig_map["DATA/common.lz"])[0])
    new_common = gamepak.unpack_pak(lz.decompress_lzb(new_map["DATA/common.lz"])[0])
    if len(orig_common) != len(new_common):
        raise ValueError("common.lz PAK count changed")
    want_font, _ = marker.extend_font(orig_common[1])
    if new_common[1] != want_font:
        raise ValueError("built FONT does not match extend_font()")

    orig_pgpk_pre, orig_pgpk_files = gamepak.unpack_pgpk(orig_common[0])
    new_pgpk_pre, new_pgpk_files = gamepak.unpack_pgpk(new_common[0])
    if orig_pgpk_pre != new_pgpk_pre or len(orig_pgpk_files) != len(new_pgpk_files):
        raise ValueError("common.lz PGPK changed")

    # Verify sample.pak (sample MSDA + textures)
    orig_sample = gamepak.unpack_pak(orig_map["DATA/sample.pak"])[0]
    new_sample = gamepak.unpack_pak(new_map["DATA/sample.pak"])[0]
    _, new_sample_files = gamepak.unpack_pgpk(lz.decompress_lzw(new_sample)[0])

    # Check all 3 MSDA banks against script/*.json and jp_left.py --slots
    for bank, raw in (("main", new_pgpk_files[4]), ("prototype", new_pgpk_files[3]), ("sample", new_sample_files[15])):
        pages = {(mid, i): (slot, off, text) for mid, slot, parts in msda.unpack(raw, 1 if bank == "sample" else 128)
                 for i, (off, text) in enumerate(parts, 1)}
        slots, ft_spans = [], []
        for row in marker.script(bank):
            slot, off, val = pages.pop((row["msg"], row["page"]))
            if row["kind"] == "text":
                if val != row["en"]:
                    raise ValueError(f"{row['id']}: built MSDA != script EN")
                slots.append(f"{slot:x} {off:x}\n")
            else:
                if val != row["jp"]:
                    raise ValueError(f"{row['id']}: non-text MSDA changed")
                if row["kind"] == "font-test":
                    ft_spans.append((off, off + len(msda.encode(val)) + 2))
        if pages:
            raise ValueError(f"{bank}: extra unexpected pages")
        msda_path = EN_STAGE / f"{bank}.msda"
        msda_path.write_bytes(raw)
        slots_path = msda_path.with_suffix(".slots")
        slots_path.write_text("".join(slots), encoding="ascii")
        # jp_left.py's spaced_runs() ignores --slots; exclude only the reverted font-test glyph table (19001..19004).
        range_args = []
        if ft_spans:
            lo, hi = min(a for a, _ in ft_spans), max(b for _, b in ft_spans)
            if lo > 0:
                range_args += ["--range", f"0-{lo - 1:x}"]
            if hi < len(raw):
                range_args += ["--range", f"{hi:x}-{len(raw) - 1:x}"]
        run([*PY, str(Path(SCRIPTS) / "jp_left.py"), str(msda_path), "--sjis", "--kanji-runs", "--min", "2",
             "--slots", str(slots_path), *range_args], f"jp_left ({bank} MSDA)")

    # Audit textures in common.lz (skip part 1=FONT, and in part 0 skip files 3,4=MSDA)
    redrawn_total = untouched_total = 0
    for i, (af, bf) in enumerate(zip(orig_pgpk_files, new_pgpk_files)):
        if i in (3, 4):
            continue
        r, u = _audit_pair(af, bf, en_paths)
        redrawn_total += r
        untouched_total += u
    for i in range(2, len(orig_common)):
        r, u = _audit_pair(orig_common[i], new_common[i], en_paths)
        redrawn_total += r
        untouched_total += u

    # Audit textures in sample.pak (skip file 15=MSDA)
    r, u = _audit_pair(orig_sample, new_sample, en_paths, skip_leaves=(15,))
    redrawn_total += r
    untouched_total += u

    # Audit all other modified graphics entries in parallel
    other = sorted(affected_gfx - {"DATA/common.lz", "DATA/sample.pak"})
    jobs = [(name, orig_map[name], new_map[name], en_paths) for name in other]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name, r, u in pool.map(_audit_entry_job, jobs):
            redrawn_total += r
            untouched_total += u

    if redrawn_total != expected_copies:
        raise ValueError(f"verified {redrawn_total} redrawn textures in built DATA.DAT, expected {expected_copies}")
    print(f"== DATA.DAT leaf audit: ok ({len(allowed_modified)} modified entries, "
          f"{len(orig_map) - len(allowed_modified)} byte-identical, "
          f"{redrawn_total}/{expected_copies} redrawn textures verified pixel-exact, "
          f"{untouched_total} untouched textures intact)", flush=True)


def main():
    check_polish()
    run([*PY, "tools/phase6_check.py"], "phase6_check")
    run([*PY, "tools/check.py"], "tools/check.py")
    run([*PY, "build.py"], "build.py (English)")
    run([*PY, str(Path(SCRIPTS) / "romdiff.py"), str(ORIG_TREE / "SLPS_204.17"), str(EN_TREE / "SLPS_204.17"),
         "--writes", "build/elf_writes.txt"], "romdiff (SLPS_204.17)")
    audit_data_dat()
    run([*PY, str(Path(SCRIPTS) / "boxes.py"), str(EN_STAGE / "text.tsv"), "docs/boxes.tsv"], "boxes.py (English)")
    run([*PY, "tools/when_idle.py", "--max-wait", "1800", "--",
         *PY, str(Path(SCRIPTS) / "emu.py"), "build/onmyou_byakko_en.cue",
         "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"], "cold-boot smoke")
    print("phase 7 check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
