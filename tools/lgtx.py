"""lgtx.py: decoder and re-encoder for LGTX (SKM3-embedded PS2 GS) textures.

    python -X utf8 tools/lgtx.py list FILE...
    python -X utf8 tools/lgtx.py dump FILE OUTDIR

Header (starts with "LGTX"):
  +0x08: char name[36] (NUL-padded)
  +0x38: u8 has_clut, u8 psm (0x00=PSMCT32, 0x01=PSMCT24, 0x13=PSMT8, 0x14=PSMT4), u8 cpsm
  +0x3c: u16 width, u16 height
  +0x60: BITBLTBUF register (dpsm at bits 56..61; PSMT8 with dpsm==0 is PS2 GS-swizzled)
  +0x7c: u32 pix_pkt_off (GIF upload packet relative to LGTX start)
  +0x15c: u32 clut_pkt_off (CLUT GIF upload packet relative to LGTX start, when has_clut != 0)"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image

PSMCT32 = 0x00
PSMCT24 = 0x01
PSMT8 = 0x13
PSMT4 = 0x14


def _ps2_a_to_u8(a):
    return 255 if a >= 0x80 else (a * 255 + 64) // 128


def _u8_to_ps2_a(a):
    return (a * 128 + 127) // 255


def _csm1_index(i):
    return i ^ 0x18 if (i & 0x18) in (0x08, 0x10) else i


def unswizzle_psmt8(raw, w, h):
    """Inverse PS2 GS PSMT8 -> PSMCT32 swizzle."""
    out = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            block_loc = (y & ~0xF) * w + (x & ~0xF) * 2
            swap = (((y + 2) >> 2) & 0x1) * 4
            pos_y = (((y & ~3) >> 1) + (y & 1)) & 0x7
            col_loc = pos_y * w * 2 + ((x + swap) & 0x7) * 4
            byte_num = ((y >> 1) & 1) + ((x >> 2) & 2)
            swiz = block_loc + col_loc + byte_num
            if swiz < len(raw):
                out[y * w + x] = raw[swiz]
    return bytes(out)


def swizzle_psmt8(indices, w, h):
    """Forward PS2 GS PSMT8 -> PSMCT32 swizzle."""
    out = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            block_loc = (y & ~0xF) * w + (x & ~0xF) * 2
            swap = (((y + 2) >> 2) & 0x1) * 4
            pos_y = (((y & ~3) >> 1) + (y & 1)) & 0x7
            col_loc = pos_y * w * 2 + ((x + swap) & 0x7) * 4
            byte_num = ((y >> 1) & 1) + ((x >> 2) & 2)
            swiz = block_loc + col_loc + byte_num
            if swiz < len(out):
                out[swiz] = indices[y * w + x]
    return bytes(out)


def _gif_spans(buf, start):
    """Return ([(data_off, data_len), ...], end_off) for an LGTX GIF upload packet."""
    p = start
    spans = []
    n = len(buf)
    while p + 16 <= n:
        lo, hi = struct.unpack_from("<QQ", buf, p)
        nloop = lo & 0x7FFF
        eop = (lo >> 15) & 1
        flg = (lo >> 58) & 3
        nreg = (lo >> 60) & 0xF or 16
        p += 16
        if flg == 0:
            stop = False
            for _ in range(nloop * nreg):
                _, d_hi = struct.unpack_from("<QQ", buf, p)
                if (d_hi & 0xFF) == 0x3F:
                    stop = True
                p += 16
            if stop or (eop and spans):
                break
        elif flg == 2:
            spans.append((p, nloop * 16))
            p += nloop * 16
            if eop:
                break
        else:
            break
    return spans, p


def parse_lgtx(buf, start=0):
    if buf[start:start + 4] != b"LGTX":
        raise ValueError(f"not LGTX at {start:#x}")
    name = buf[start + 8:start + 44].split(b"\0")[0].decode("latin1", errors="replace")
    has_clut, psm, cpsm = buf[start + 0x38], buf[start + 0x39], buf[start + 0x3A]
    w, h = struct.unpack_from("<HH", buf, start + 0x3C)
    pix_dpsm = (struct.unpack_from("<Q", buf, start + 0x60)[0] >> 56) & 0x3F
    pix_pkt_off = struct.unpack_from("<I", buf, start + 0x7C)[0]
    clut_pkt_off = struct.unpack_from("<I", buf, start + 0x15C)[0] if has_clut else 0
    pix_spans, pix_end = _gif_spans(buf, start + pix_pkt_off)
    clut_spans, clut_end = (_gif_spans(buf, start + clut_pkt_off) if (has_clut and clut_pkt_off) else ([], pix_end))
    return {
        "offset": start,
        "end": max(pix_end, clut_end),
        "name": name,
        "width": w,
        "height": h,
        "psm": psm,
        "cpsm": cpsm,
        "has_clut": has_clut,
        "pix_dpsm": pix_dpsm,
        "pix_spans": pix_spans,
        "clut_spans": clut_spans,
    }


def decode_lgtx(buf, start=0):
    info = parse_lgtx(buf, start)
    w, h, psm = info["width"], info["height"], info["psm"]
    pix = b"".join(buf[s:s + n] for s, n in info["pix_spans"])
    if psm == PSMCT32:
        rgba = bytearray(w * h * 4)
        for i in range(w * h):
            o = i * 4
            rgba[o:o + 3] = pix[o:o + 3]
            rgba[o + 3] = _ps2_a_to_u8(pix[o + 3])
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))
    if psm == PSMCT24:
        return info, Image.frombytes("RGB", (w, h), pix[:w * h * 3]).convert("RGBA")
    clut = b"".join(buf[s:s + n] for s, n in info["clut_spans"])
    if psm == PSMT8:
        pal = [None] * 256
        for i in range(256):
            o = _csm1_index(i) * 4
            pal[i] = (clut[o], clut[o + 1], clut[o + 2], _ps2_a_to_u8(clut[o + 3]))
        indices = unswizzle_psmt8(pix, w, h) if info["pix_dpsm"] == PSMCT32 else pix[:w * h]
        rgba = bytearray(w * h * 4)
        for i, idx in enumerate(indices):
            o = i * 4
            rgba[o:o + 4] = bytes(pal[idx])
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))
    if psm == PSMT4:
        pal = [(clut[i * 4], clut[i * 4 + 1], clut[i * 4 + 2], _ps2_a_to_u8(clut[i * 4 + 3])) for i in range(16)]
        rgba = bytearray(w * h * 4)
        for i in range(0, w * h, 2):
            b = pix[i >> 1]
            o = i * 4
            rgba[o:o + 4] = bytes(pal[b & 0xF])
            if i + 1 < w * h:
                rgba[o + 4:o + 8] = bytes(pal[b >> 4])
        return info, Image.frombytes("RGBA", (w, h), bytes(rgba))
    raise ValueError(f"unsupported LGTX psm={psm:#x}")


def _write_spans(out, spans, payload):
    pos = 0
    for s, n in spans:
        chunk = payload[pos:pos + n]
        if len(chunk) < n:
            chunk = chunk.ljust(n, b"\x00")
        out[s:s + n] = chunk
        pos += n


def encode_lgtx_into(buf, start, img):
    """Patch PIL.Image `img` in-place into bytearray `buf` at LGTX offset `start`."""
    info = parse_lgtx(buf, start)
    w, h, psm = info["width"], info["height"], info["psm"]
    if img.size != (w, h):
        raise ValueError(f"image size {img.size} != LGTX size {(w, h)}")
    img = img.convert("RGBA")

    if psm == PSMCT32:
        raw = img.tobytes()
        pix = bytearray(w * h * 4)
        for i in range(w * h):
            o = i * 4
            pix[o:o + 3] = raw[o:o + 3]
            pix[o + 3] = _u8_to_ps2_a(raw[o + 3])
        _write_spans(buf, info["pix_spans"], bytes(pix))
        return
    if psm == PSMCT24:
        _write_spans(buf, info["pix_spans"], img.convert("RGB").tobytes())
        return
    if psm in (PSMT8, PSMT4):
        max_colors = 256 if psm == PSMT8 else 16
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
            pix_bytes = swizzle_psmt8(indices, w, h) if info["pix_dpsm"] == PSMCT32 else indices
        else:
            pix_bytes = bytearray((w * h + 1) // 2)
            for i in range(0, w * h, 2):
                lo = indices[i] & 0xF
                hi = (indices[i + 1] & 0xF) if i + 1 < w * h else 0
                pix_bytes[i >> 1] = lo | (hi << 4)
            pix_bytes = bytes(pix_bytes)
        _write_spans(buf, info["pix_spans"], pix_bytes)
        _write_spans(buf, info["clut_spans"], bytes(clut))
        return
    raise ValueError(f"unsupported LGTX psm={psm:#x}")


def find_all(buf):
    """Yield offset of every valid LGTX block in `buf`."""
    at = 0
    n = len(buf)
    while True:
        h = buf.find(b"LGTX", at)
        if h < 0 or h + 0x160 > n:
            return
        if buf[h + 0x39] in (PSMCT32, PSMCT24, PSMT8, PSMT4):
            w, hgt = struct.unpack_from("<HH", buf, h + 0x3C)
            if 0 < w <= 2048 and 0 < hgt <= 2048:
                yield h
        at = h + 4


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_ls = sub.add_parser("list")
    p_ls.add_argument("files", nargs="+", type=Path)
    p_dp = sub.add_parser("dump")
    p_dp.add_argument("file", type=Path)
    p_dp.add_argument("out", type=Path)
    a = ap.parse_args()
    if a.cmd == "list":
        for f in a.files:
            buf = f.read_bytes()
            for off in find_all(buf):
                info = parse_lgtx(buf, off)
                print(f"{f} +{off:#x}: {info['name']} {info['width']}x{info['height']} psm={info['psm']:#x} dpsm={info['pix_dpsm']:#x}")
        return
    a.out.mkdir(parents=True, exist_ok=True)
    buf = a.file.read_bytes()
    n = 0
    for off in find_all(buf):
        info, img = decode_lgtx(buf, off)
        img.save(a.out / f"{a.file.stem}__{off:06x}__{info['name']}.png")
        n += 1
    print(f"decoded {n} LGTX -> {a.out}")


if __name__ == "__main__":
    sys.exit(main())
