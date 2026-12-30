"""Phase 3: rebuild the pinned disc from a fresh dump, exercising nested formats."""
import hashlib
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import datadat
import ebtx
import gamepak
import lgtx
import lz

sys.path.append(str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402

# A skipped decoder could otherwise pass the byte comparison by copying its input.
EXPECTED = Counter(PAK=486, LZW1=334, LZB1=222, PGPK=508, EBTX=932, LGTX=2309,
                   **{"FILE entries": 2079})


def textures(data, counts):
    """Roundtrip native pixels and CLUTs. RGBA would lose duplicate palette indices."""
    out = bytearray(data)
    for fmt, parse in ((ebtx, ebtx.parse_ebtx), (lgtx, lgtx.parse_lgtx)):
        for start in fmt.find_all(data):
            counts[fmt.__name__.upper()] += 1
            info = parse(data, start)
            w, h, psm = info["width"], info["height"], info["psm"]
            bits = {0: 32, 1: 24, 19: 8, 20: 4}[psm]
            for key, size in (("pix_spans", w * h * bits // 8),
                              ("clut_spans", {8: 1024, 4: 64}.get(bits, 0))):
                spans = info[key]
                payload = b"".join(data[s:s + n] for s, n in spans)
                if len(payload) != size:
                    raise ValueError(f"{info['name']} {key}: got {len(payload)}, expected {size}")
                if key == "pix_spans" and bits == 8 and info["pix_dpsm"] == 0:
                    pixels = lgtx.unswizzle_psmt8(payload, w, h)
                    payload = lgtx.swizzle_psmt8(pixels, w, h)
                for s, n in spans:
                    out[s:s + n] = bytes(n)
                fmt._write_spans(out, spans, payload)
    return bytes(out)


def rebuild(data, counts, alignment=None):
    magic = data[:4]
    if alignment:
        counts["PAK"] += 1
        parts = gamepak.unpack_pak(data)
        return gamepak.pack_pak([rebuild(part, counts) for part in parts], alignment)
    if magic in lz.MAGICS:
        counts[magic.decode()] += 1
        decode = lz.MAGICS[magic]
        raw, end = decode(data)
        # Some .lz files contain a PAK instead of a bare PGPK or CMS2.
        nested = None if raw[:4] in (b"PGPK", b"CMS2") else 128
        rebuilt = rebuild(raw, counts, nested)
        if raw != rebuilt:
            raise ValueError("unpacked contents changed")
        encode = lz.compress_lzb if magic == b"LZB1" else lz.compress_lzw
        packed = encode(rebuilt)
        if decode(packed) != (rebuilt, len(packed)):
            raise ValueError("recompression failed to roundtrip")
        # Different match choices are legal. Keep the original tokens
        # only after proving both the inner identity and the fresh encoding.
        if not 0 <= len(data) - end <= 2:
            raise ValueError(f"unexpected LZ end at {end} of {len(data)}")
        return data[:end] + bytes(len(data) - end)
    if magic == b"PGPK":
        counts["PGPK"] += 1
        prefix, files = gamepak.unpack_pgpk(data)
        counts["FILE entries"] += len(files)
        return gamepak.pack_pgpk(prefix, [textures(f, counts) for f in files])
    if magic == b"\x03\0\0\0" and data[16:20] == b"\x30\0\0\0":
        # Three-part sound banks also occur inside character/field PAKs.
        return rebuild(data, counts, 16)
    return textures(data, counts)


def entry(job):
    name, data = job
    counts = Counter()
    alignment = None
    if name.endswith(".pak"):
        alignment = 16 if name.startswith("DATA/SOUND/") else 128
    try:
        result = rebuild(data, counts, alignment)
        if result != data:
            raise ValueError("entry changed")
    except Exception as exc:
        raise ValueError(f"{name}: {exc}") from exc
    return name, result, counts


def archive(path):
    data = path.read_bytes()
    rows = datadat.entries(data)
    jobs = ((name, data[off:off + size]) for name, off, size, _, _ in rows)
    totals = Counter()
    entries = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name, result, counts in pool.map(entry, jobs):
            entries[name] = result
            totals.update(counts)
            if len(entries) % 100 == 0:
                print(f"{len(entries)}/{len(rows)} entries checked", flush=True)
    print(f"{len(entries)} entries: {dict(totals)}", flush=True)
    if len(entries) != 547 or len(rows) != len(entries) or totals != EXPECTED:
        raise ValueError(f"incomplete archive coverage, expected 547 entries and {EXPECTED}")
    rebuilt = datadat.repack(data, entries)
    if rebuilt != data:
        raise ValueError("DATA.DAT changed")
    path.write_bytes(rebuilt)


def compare(original, rebuilt):
    digest = hashlib.sha1()
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            a, b = src.read(1024 * 1024), dst.read(1024 * 1024)
            if a != b:
                start = src.tell() - len(a)
                i = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), min(len(a), len(b)))
                raise ValueError(f"disc differs at {start + i:#x}, LBA {(start + i) // 2352}")
            if not a:
                break
            digest.update(b)
    print(f"Identical: {rebuilt.stat().st_size:,} bytes, sha1 {digest.hexdigest()}")


def main():
    build.check_rom.check()
    work = build.ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="identity-") as tmp:
        disc = Path(tmp)
        build.unpack(disc)
        archive(disc / "tree" / "DATA.DAT")
        out = disc / "identity.bin"
        build.pack(disc, out)
        compare(build.ROM, out)


if __name__ == "__main__":
    main()
