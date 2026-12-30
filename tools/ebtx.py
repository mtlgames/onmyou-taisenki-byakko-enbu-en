"""ebtx.py: decoder and re-encoder for the game's EBTX (PS2 GS GIF-packet) textures.

    python -X utf8 tools/ebtx.py list FILE...
    python -X utf8 tools/ebtx.py dump SRC OUTDIR [--dedupe]

Header (0x80 bytes):
  0x00: "EBTX"
  0x04: char name[44] (NUL-padded)
  0x30: u32 flags (0=indexed, 1=direct, 4=swizzled PSMT8, 5=direct split, 8=indexed)
  0x34: u32 qwc (payload qword count; total block size = 0x80 + qwc * 16)
  0x38: u32 psm (0x00=PSMCT32, 0x01=PSMCT24, 0x13=PSMT8, 0x14=PSMT4)
  0x3c: u32 cpsm (0x00=PSMCT32 CLUT, 0xFFFFFFFF=none)
  0x40: u32 width, u32 height, u32 tw, u32 th
  0x50: u32 has_clut, u32 pix_off (0x80), u32 clut_off (0 if no CLUT)

Payload at pix_off and clut_off: PS2 GS GIFtag packets (BITBLTBUF/TRXPOS/TRXREG/TRXDIR + IMAGE transfers)."""
import argparse
import hashlib
import struct
import sys
from pathlib import Path

from PIL import Image

PSMCT32 = 0x00
PSMCT24 = 0x01
PSMT8 = 0x13
PSMT4 = 0x14

HEADER = struct.Struct("<4s44sIIIIIIIIIII")


def _ps2_a_to_u8(a):
    return 255 if a >= 0x80 else (a * 255 + 64) // 128


def _u8_to_ps2_a(a):
    return (a * 128 + 127) // 255


def _csm1_index(i):
    """PS2 GS CSM1 256-entry CLUT swizzle (involutive: swaps blocks of 8 at bits 3 and 4)."""
    if (i & 0x18) in (0x08, 0x10):
        return i ^ 0x18
    return i


def _parse_gif_transfer(buf, start, limit):
    """Parse one GS upload sequence (A+D setup + 1..N IMAGE GIFtags).
    Returns (dpsm, rrw, rrh, [(data_start, data_len), ...], end_off)."""
    p = start
    dpsm = None
    rrw = rrh = 0
    spans = []
    while p + 16 <= limit:
        lo, hi = struct.unpack_from("<QQ", buf, p)
        nloop = lo & 0x7FFF
        eop = (lo >> 15) & 1
        flg = (lo >> 58) & 3
        nreg = (lo >> 60) & 0xF
        if nreg == 0:
            nreg = 16
        p += 16
        if flg == 0:  # PACKED (A+D)
            for _ in range(nloop * nreg):
                d_lo, d_hi = struct.unpack_from("<QQ", buf, p)
                reg = d_hi & 0xFF
                if reg == 0x50:  # BITBLTBUF
                    dpsm = (d_lo >> 56) & 0x3F
                elif reg == 0x52:  # TRXREG
                    rrw = d_lo & 0xFFF
                    rrh = (d_lo >> 32) & 0xFFF
                elif reg == 0x3F:  # TEXFLUSH -> end of texture
                    return dpsm, rrw, rrh, spans, p + 16
                p += 16
            if eop and spans:
                break
        elif flg == 2:  # IMAGE
            byte_len = nloop * 16
            spans.append((p, byte_len))
            p += byte_len
            if eop:
                break
        else:
            raise ValueError(f"unexpected GIF flg={flg} at {p - 16:#x}")
    return dpsm, rrw, rrh, spans, p


def _unswizzle_psmt8_32x32(raw):
    """Unswizzle a 32x32 PSMT8 texture uploaded as 16x16 PSMCT32 (GS page/block layout)."""
    # For 32x32 PSMT8 uploaded via 16x16 PSMCT32 (dbw=1):
    # PS2 GS PSMCT32 block layout vs PSMT8 block layout for 1 block (16x16x32b = 1024B = 32x32x8b):
    out = bytearray(32 * 32)
    for y in range(32):
        for x in range(32):
            block_location = (y & ~0xF) * 32 + (x & ~0xF) * 2
            swap_selector = (((y + 2) >> 2) & 0x1) * 4
            pos_y = (((y & ~3) >> 1) + (y & 1)) & 0x7
            column_location = pos_y * 32 * 2 + ((x + swap_selector) & 0x7) * 4
            byte_num = ((y >> 1) & 1) + ((x >> 2) & 2)
            swiz = block_location + column_location + byte_num
            if swiz < len(raw):
                out[y * 32 + x] = raw[swiz]
    return bytes(out)


def parse_ebtx(buf, start=0):
    """Parse an EBTX header and GIF packet spans at `start`. Returns dict."""
    magic, name_raw, flags, qwc, psm, cpsm, w, h, tw, th, has_clut, pix_off, clut_off = HEADER.unpack_from(buf, start)
    if magic != b"EBTX":
        raise ValueError(f"not EBTX at {start:#x}")
    z = name_raw.find(0)
    name = (name_raw[:z] if z >= 0 else name_raw).decode("latin1")
    total_size = 0x80 + qwc * 16
    limit = start + total_size
    pix_limit = start + clut_off if (has_clut and clut_off) else limit
    pix_dpsm, pix_rrw, pix_rrh, pix_spans, _ = _parse_gif_transfer(buf, start + pix_off, pix_limit)
    clut_spans = []
    if has_clut and clut_off:
        _, _, _, clut_spans, _ = _parse_gif_transfer(buf, start + clut_off, limit)
    return {
        "offset": start,
        "size": total_size,
        "name": name,
        "flags": flags,
        "qwc": qwc,
        "psm": psm,
        "cpsm": cpsm,
        "width": w,
        "height": h,
        "tw": tw,
        "th": th,
        "has_clut": has_clut,
        "pix_off": pix_off,
        "clut_off": clut_off,
        "pix_dpsm": pix_dpsm,
        "pix_rrw": pix_rrw,
        "pix_rrh": pix_rrh,
        "pix_spans": pix_spans,
        "clut_spans": clut_spans,
    }


def decode_ebtx(buf, start=0):
    """Decode an EBTX block at `start` into (info_dict, PIL.Image RGBA)."""
    info = parse_ebtx(buf, start)
    w, h, psm = info["width"], info["height"], info["psm"]
    pix = b"".join(buf[s:s + n] for s, n in info["pix_spans"])

    if psm == PSMCT32:
        rgba = bytearray(w * h * 4)
        for i in range(w * h):
            o = i * 4
            rgba[o] = pix[o]
            rgba[o + 1] = pix[o + 1]
            rgba[o + 2] = pix[o + 2]
            rgba[o + 3] = _ps2_a_to_u8(pix[o + 3])
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))

    if psm == PSMCT24:
        rgb = pix[:w * h * 3]
        return info, Image.frombytes("RGB", (w, h), rgb).convert("RGBA")

    clut_raw = b"".join(buf[s:s + n] for s, n in info["clut_spans"])
    if psm == PSMT8:
        pal = [None] * 256
        for i in range(256):
            o = _csm1_index(i) * 4
            pal[i] = (clut_raw[o], clut_raw[o + 1], clut_raw[o + 2], _ps2_a_to_u8(clut_raw[o + 3]))
        if info["pix_dpsm"] == PSMCT32 and w == 32 and h == 32:
            indices = _unswizzle_psmt8_32x32(pix)
        else:
            indices = pix[:w * h]
        rgba = bytearray(w * h * 4)
        for i, idx in enumerate(indices):
            r, g, b, a = pal[idx]
            o = i * 4
            rgba[o] = r
            rgba[o + 1] = g
            rgba[o + 2] = b
            rgba[o + 3] = a
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))

    if psm == PSMT4:
        pal = []
        for i in range(16):
            o = i * 4
            pal.append((clut_raw[o], clut_raw[o + 1], clut_raw[o + 2], _ps2_a_to_u8(clut_raw[o + 3])))
        rgba = bytearray(w * h * 4)
        # PS2 PSMT4: low nibble = even pixel, high nibble = odd pixel
        npix = w * h
        for i in range(0, npix, 2):
            byte = pix[i >> 1]
            r0, g0, b0, a0 = pal[byte & 0x0F]
            o0 = i * 4
            rgba[o0] = r0
            rgba[o0 + 1] = g0
            rgba[o0 + 2] = b0
            rgba[o0 + 3] = a0
            if i + 1 < npix:
                r1, g1, b1, a1 = pal[byte >> 4]
                o1 = o0 + 4
                rgba[o1] = r1
                rgba[o1 + 1] = g1
                rgba[o1 + 2] = b1
                rgba[o1 + 3] = a1
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))

    raise ValueError(f"unsupported EBTX psm={psm:#x}")


def _write_spans(out, spans, payload):
    pos = 0
    for s, n in spans:
        chunk = payload[pos:pos + n]
        if len(chunk) < n:
            chunk = chunk.ljust(n, b"\x00")
        out[s:s + n] = chunk
        pos += n


def encode_ebtx(orig_buf, img, start=0):
    """Re-encode PIL.Image into an EBTX block matching `orig_buf[start:]`'s format and size.
    Returns bytes of the single EBTX block (length == info['size'])."""
    info = parse_ebtx(orig_buf, start)
    w, h, psm = info["width"], info["height"], info["psm"]
    if img.size != (w, h):
        raise ValueError(f"image size {img.size} != EBTX size {(w, h)}")
    img = img.convert("RGBA")
    out = bytearray(orig_buf[start:start + info["size"]])
    rel_pix_spans = [(s - start, n) for s, n in info["pix_spans"]]
    rel_clut_spans = [(s - start, n) for s, n in info["clut_spans"]]

    if psm == PSMCT32:
        raw = img.tobytes()
        pix = bytearray(w * h * 4)
        for i in range(w * h):
            o = i * 4
            pix[o] = raw[o]
            pix[o + 1] = raw[o + 1]
            pix[o + 2] = raw[o + 2]
            pix[o + 3] = _u8_to_ps2_a(raw[o + 3])
        _write_spans(out, rel_pix_spans, bytes(pix))
        return bytes(out)

    if psm == PSMCT24:
        rgb = img.convert("RGB").tobytes()
        _write_spans(out, rel_pix_spans, rgb)
        return bytes(out)

    if psm in (PSMT8, PSMT4):
        if info["pix_dpsm"] == PSMCT32:
            raise NotImplementedError("swizzled PSMT8 re-encode not yet implemented")
        max_colors = 256 if psm == PSMT8 else 16
        # Check if image uses <= max_colors exact RGBA values; else quantize with FASTOCTREE
        raw = img.tobytes()
        pixels = [raw[i:i + 4] for i in range(0, len(raw), 4)]
        uniq = list(dict.fromkeys(pixels))
        if len(uniq) <= max_colors:
            pal_map = {c: idx for idx, c in enumerate(uniq)}
            indices = bytes(pal_map[c] for c in pixels)
            pal_rgba = [tuple(c) for c in uniq] + [(0, 0, 0, 0)] * (max_colors - len(uniq))
        else:
            q = img.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
            indices = q.tobytes()
            # PIL's FASTOCTREE palette on RGBA stores 4 bytes/entry in q.getpalette('RGBA')
            pal_bytes = q.getpalette("RGBA")
            pal_rgba = [
                (pal_bytes[i * 4], pal_bytes[i * 4 + 1], pal_bytes[i * 4 + 2], pal_bytes[i * 4 + 3])
                for i in range(max_colors)
            ]
        clut = bytearray(max_colors * 4)
        for i, (r, g, b, a) in enumerate(pal_rgba):
            dst = _csm1_index(i) * 4 if psm == PSMT8 else i * 4
            clut[dst] = r
            clut[dst + 1] = g
            clut[dst + 2] = b
            clut[dst + 3] = _u8_to_ps2_a(a)
        if psm == PSMT8:
            pix_bytes = indices
        else:
            pix_bytes = bytearray((w * h + 1) // 2)
            for i in range(0, w * h, 2):
                lo = indices[i] & 0x0F
                hi = (indices[i + 1] & 0x0F) if i + 1 < w * h else 0
                pix_bytes[i >> 1] = lo | (hi << 4)
            pix_bytes = bytes(pix_bytes)
        _write_spans(out, rel_pix_spans, pix_bytes)
        _write_spans(out, rel_clut_spans, bytes(clut))
        return bytes(out)

    raise ValueError(f"unsupported EBTX psm={psm:#x}")


def find_all(buf):
    """Yield offset of every valid EBTX block in `buf`."""
    at = 0
    n = len(buf)
    while True:
        h = buf.find(b"EBTX", at)
        if h < 0 or h + 0x80 > n:
            return
        name_raw = buf[h + 4:h + 48]
        z = name_raw.find(0)
        if z > 0:
            try:
                _, _, _, qwc, psm, _, w, hgt, _, _, _, pix_off, _ = HEADER.unpack_from(buf, h)
                if psm in (PSMCT32, PSMCT24, PSMT8, PSMT4) and 0 < w <= 2048 and 0 < hgt <= 2048 and pix_off == 0x80:
                    if h + 0x80 + qwc * 16 <= n:
                        yield h
                        at = h + 0x80 + qwc * 16
                        continue
            except struct.error:
                pass
        at = h + 4


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_ls = sub.add_parser("list")
    p_ls.add_argument("files", nargs="+", type=Path)
    p_dp = sub.add_parser("dump")
    p_dp.add_argument("src", type=Path)
    p_dp.add_argument("out", type=Path)
    p_dp.add_argument("--dedupe", action="store_true")
    a = ap.parse_args()

    if a.cmd == "list":
        for f in a.files:
            buf = f.read_bytes()
            for off in find_all(buf):
                info = parse_ebtx(buf, off)
                print(f"{f} +{off:#x}: {info['name']} {info['width']}x{info['height']} psm={info['psm']:#x} size={info['size']}")
        return

    a.out.mkdir(parents=True, exist_ok=True)
    files = [a.src] if a.src.is_file() else sorted(p for p in a.src.rglob("*") if p.is_file())
    seen = {}
    rows = []
    failed = 0
    for f in files:
        buf = f.read_bytes()
        rel = f.name if a.src.is_file() else f.relative_to(a.src).as_posix()
        for off in find_all(buf):
            try:
                info, img = decode_ebtx(buf, off)
            except Exception as e:
                print(f"FAIL {rel} +{off:#x}: {e}", file=sys.stderr)
                failed += 1
                continue
            phash = hashlib.sha1(img.tobytes()).hexdigest()[:12]
            dup_of = seen.get(phash, "")
            out_rel = ""
            if not (a.dedupe and dup_of):
                safe_src = rel.replace("/", "__").replace(".000080.bin", "").replace(".000000.bin", "")
                out_name = f"{safe_src}__{off:06x}__{Path(info['name']).stem}.png"
                if a.dedupe:
                    seen[phash] = out_name
                out_rel = out_name
                img.save(a.out / out_name)
            rows.append((rel, f"{off:#x}", info["name"], info["width"], info["height"],
                         f"{info['psm']:#x}", info["flags"], phash, dup_of or out_rel))
    tsv = "source\toffset\tname\tw\th\tpsm\tflags\thash\tpng\n"
    tsv += "".join("\t".join(map(str, r)) + "\n" for r in rows)
    (a.out / "index.tsv").write_text(tsv, encoding="utf-8", newline="\n")
    print(f"decoded {len(rows)} EBTX ({len(seen) if a.dedupe else len(rows)} PNGs written, {failed} failed)")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
