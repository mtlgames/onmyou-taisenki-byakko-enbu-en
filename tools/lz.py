"""lz.py: the game's LZ blocks, magic LZB1.

    python -X utf8 tools/lz.py FILE...      # decompress every LZB1 block found, report size and bytes consumed

Header: 4-byte magic, u32 unpacked size. Then groups of one flag byte (LSB first) and 8 items:
bit 1 = literal byte; bit 0 = match, two bytes b0 b1: length (b0 & 15) + 3, distance (b0 >> 4) << 8 | b1."""
import struct
import sys
from pathlib import Path


def decompress_lzb(data, start=0):
    """Return (unpacked bytes, offset just past the packed data)."""
    if data[start:start + 4] != b"LZB1":
        raise ValueError(f"no LZB1 magic at {start:#x}")
    size = struct.unpack_from("<I", data, start + 4)[0]
    out, p = bytearray(), start + 8
    while len(out) < size:
        flags = data[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                out.append(data[p])
                p += 1
                continue
            b0, b1 = data[p], data[p + 1]
            p += 2
            length, distance = (b0 & 15) + 3, (b0 >> 4) << 8 | b1
            if not 0 < distance <= len(out):
                raise ValueError(f"bad distance {distance} at {p - 2:#x}, {len(out):#x} bytes out")
            if distance >= length:
                at = len(out) - distance
                out += out[at:at + length]
            else:
                for _ in range(length):
                    out.append(out[-distance])
    if len(out) != size:
        raise ValueError(f"unpacked {len(out):#x} bytes, header says {size:#x}")
    return bytes(out), p


def decompress_lzw(data, start=0):
    """LZW1: the same scheme on 16-bit words. Return (unpacked bytes, offset just past the packed data)."""
    if data[start:start + 4] != b"LZW1":
        raise ValueError(f"no LZW1 magic at {start:#x}")
    size = struct.unpack_from("<I", data, start + 4)[0]
    out, p = bytearray(), start + 8
    while len(out) < size:
        flags = data[p] | data[p + 1] << 8
        p += 2
        for bit in range(16):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                out += data[p:p + 2]
                p += 2
                continue
            word = data[p] | data[p + 1] << 8
            p += 2
            length, distance = ((word & 15) + 2) * 2, (word >> 4) * 2
            if not 0 < distance <= len(out):
                raise ValueError(f"bad distance {distance} at {p - 2:#x}, {len(out):#x} bytes out")
            if distance >= length:
                at = len(out) - distance
                out += out[at:at + length]
            else:
                for _ in range(length):
                    out.append(out[-distance])
    if len(out) != size + (size & 1):  # an odd size: the last word's high byte is padding (sample.pak)
        raise ValueError(f"unpacked {len(out):#x} bytes, header says {size:#x}")
    return bytes(out[:size]), p


def compress_lzb(data):
    """Pack `data` as an LZB1 block using greedy longest-nearest matching (window 4095, len 3..18)."""
    n = len(data)
    out = bytearray(b"LZB1" + struct.pack("<I", n))
    recent = {}
    pos = 0
    while pos < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if pos >= n:
                break
            best_len = 0
            best_dist = 0
            if pos + 3 <= n:
                key = data[pos:pos + 3]
                cand = recent.get(key)
                if cand:
                    win_start = pos - 4095
                    max_len = min(18, n - pos)
                    for hit in reversed(cand):
                        if hit < win_start:
                            break
                        ml = 3
                        while ml < max_len and data[hit + ml] == data[pos + ml]:
                            ml += 1
                        if ml > best_len:
                            best_len = ml
                            best_dist = pos - hit
                            if best_len == max_len:
                                break
            if best_len >= 3:
                b0 = ((best_dist >> 8) << 4) | (best_len - 3)
                b1 = best_dist & 0xFF
                out.append(b0)
                out.append(b1)
                for p in range(pos, min(pos + best_len, n - 2)):
                    k = data[p:p + 3]
                    lst = recent.get(k)
                    if lst is None:
                        recent[k] = [p]
                    else:
                        if len(lst) >= 64:
                            del lst[:32]
                        lst.append(p)
                pos += best_len
            else:
                flags |= 1 << bit
                out.append(data[pos])
                if pos + 2 < n:
                    k = data[pos:pos + 3]
                    lst = recent.get(k)
                    if lst is None:
                        recent[k] = [pos]
                    else:
                        if len(lst) >= 64:
                            del lst[:32]
                        lst.append(pos)
                pos += 1
        out[flag_pos] = flags
    return bytes(out)


def compress_lzw(data):
    """Pack `data` as an LZW1 block (16-bit word LZ: window 4095 words, len 2..17 words)."""
    n = len(data)
    padded = data + (b"\x00" if n & 1 else b"")
    nwords = len(padded) // 2
    words = [padded[i * 2:i * 2 + 2] for i in range(nwords)]
    out = bytearray(b"LZW1" + struct.pack("<I", n))
    # Hash table from 2-word (4-byte) key to recent word indices for speed
    recent = {}
    pos = 0
    while pos < nwords:
        flag_pos = len(out)
        out += b"\x00\x00"
        flags = 0
        for bit in range(16):
            if pos >= nwords:
                break
            best_len = 0
            best_dist = 0
            if pos + 2 <= nwords:
                key = padded[pos * 2:pos * 2 + 4]
                cand = recent.get(key)
                if cand:
                    win_start = pos - 4095
                    max_len = min(17, nwords - pos)
                    for hit in reversed(cand):
                        if hit < win_start:
                            break
                        ml = 2
                        while ml < max_len and words[hit + ml] == words[pos + ml]:
                            ml += 1
                        if ml > best_len:
                            best_len = ml
                            best_dist = pos - hit
                            if best_len == max_len:
                                break
            if best_len >= 2:
                word = (best_dist << 4) | (best_len - 2)
                out += struct.pack("<H", word)
                for p in range(pos, min(pos + best_len, nwords - 1)):
                    k = padded[p * 2:p * 2 + 4]
                    lst = recent.get(k)
                    if lst is None:
                        recent[k] = [p]
                    else:
                        if len(lst) >= 64:
                            del lst[:32]
                        lst.append(p)
                pos += best_len
            else:
                flags |= 1 << bit
                out += words[pos]
                if pos + 1 < nwords:
                    k = padded[pos * 2:pos * 2 + 4]
                    lst = recent.get(k)
                    if lst is None:
                        recent[k] = [pos]
                    else:
                        if len(lst) >= 64:
                            del lst[:32]
                        lst.append(pos)
                pos += 1
        struct.pack_into("<H", out, flag_pos, flags)
    return bytes(out)


MAGICS = {b"LZB1": decompress_lzb, b"LZW1": decompress_lzw}


def _scan_lzb(data):
    """Decompress an LZB1 block while recording (comp_start, comp_end, out_start, out_end, min_ref) per flag group."""
    if data[:4] != b"LZB1":
        raise ValueError("no LZB1 magic")
    size = struct.unpack_from("<I", data, 4)[0]
    out, p, groups = bytearray(), 8, []
    while len(out) < size:
        cs, os_ = p, len(out)
        min_ref = os_
        flags = data[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                out.append(data[p])
                p += 1
                continue
            b0, b1 = data[p], data[p + 1]
            p += 2
            length, distance = (b0 & 15) + 3, (b0 >> 4) << 8 | b1
            at = len(out) - distance
            if at < min_ref:
                min_ref = at
            if distance >= length:
                out += out[at:at + length]
            else:
                for _ in range(length):
                    out.append(out[-distance])
        groups.append((cs, p, os_, len(out), min_ref))
    return bytes(out), groups


def _scan_lzw(data):
    """Decompress an LZW1 block while recording (comp_start, comp_end, out_start, out_end, min_ref) in 16-bit words."""
    if data[:4] != b"LZW1":
        raise ValueError("no LZW1 magic")
    size = struct.unpack_from("<I", data, 4)[0]
    nwords = (size + 1) // 2
    out, p, groups = bytearray(), 8, []
    while len(out) < nwords * 2:
        cs, os_ = p, len(out) // 2
        min_ref = os_
        flags = data[p] | data[p + 1] << 8
        p += 2
        for bit in range(16):
            if len(out) >= nwords * 2:
                break
            if flags >> bit & 1:
                out += data[p:p + 2]
                p += 2
                continue
            word = data[p] | data[p + 1] << 8
            p += 2
            length, distance = ((word & 15) + 2), (word >> 4)
            at = (len(out) // 2) - distance
            if at < min_ref:
                min_ref = at
            if distance >= length:
                out += out[at * 2:(at + length) * 2]
            else:
                for _ in range(length):
                    src = len(out) - distance * 2
                    out += out[src:src + 2]
        groups.append((cs, p, os_, len(out) // 2, min_ref))
    return bytes(out), groups


def _pick_reusable(orig_buf, new_buf, groups, unit_size):
    """Return monotonically ordered reusable groups as (comp_start, comp_end, new_os, new_oe) in unit coords."""
    orig_n = len(orig_buf) // unit_size
    new_n = len(new_buf) // unit_size
    delta = new_n - orig_n
    reusable = []
    # 1. Exact offset matches (shift = 0)
    last_end = 0
    zero_groups = []
    for cs, ce, os_, oe, mr in groups:
        if oe <= new_n and orig_buf[mr * unit_size:oe * unit_size] == new_buf[mr * unit_size:oe * unit_size]:
            zero_groups.append((cs, ce, os_, oe))
    if delta == 0:
        return zero_groups
    # 2. For size-changed blocks (e.g. common.lz), keep shift=0 prefix groups and shift=delta suffix groups.
    # Find the earliest group that matches at shift=delta (after the growth point).
    delta_groups = []
    for cs, ce, os_, oe, mr in groups:
        nmr, nos, noe = mr + delta, os_ + delta, oe + delta
        if 0 <= nmr and noe <= new_n and orig_buf[mr * unit_size:oe * unit_size] == new_buf[nmr * unit_size:noe * unit_size]:
            delta_groups.append((cs, ce, nos, noe))
    # Split cleanly: take shift=0 groups before the first mismatch, then shift=delta groups after.
    first_diff = 0
    lim = min(orig_n, new_n)
    while first_diff < lim and orig_buf[first_diff * unit_size:(first_diff + 1) * unit_size] == new_buf[first_diff * unit_size:(first_diff + 1) * unit_size]:
        first_diff += 1
    for g in zero_groups:
        if g[3] <= first_diff:
            reusable.append(g)
            last_end = g[3]
    for g in delta_groups:
        if g[2] >= last_end:
            reusable.append(g)
            last_end = g[3]
    return reusable


def patch_lzb(orig_comp, new_raw):
    """Compress `new_raw` as LZB1 while copying unchanged flag groups verbatim from `orig_comp`."""
    orig_raw, groups = _scan_lzb(orig_comp)
    if new_raw == orig_raw:
        return orig_comp
    n = len(new_raw)
    reusable = _pick_reusable(orig_raw, new_raw, groups, 1)
    # Never reuse the final partial group unless it lands exactly at EOF with identical length
    while reusable and reusable[-1][3] == n and reusable[-1][1] == len(orig_comp) and n != len(orig_raw):
        reusable.pop()

    out = bytearray(b"LZB1" + struct.pack("<I", n))
    pos = 0
    idx = 0
    recent = {}
    indexed_to = 0

    def index_window(upto):
        nonlocal indexed_to
        start = max(indexed_to, upto - 4095)
        end = min(upto, n - 2)
        for p in range(start, end):
            k = new_raw[p:p + 3]
            lst = recent.get(k)
            if lst is None:
                recent[k] = [p]
            else:
                if len(lst) >= 64:
                    del lst[:32]
                lst.append(p)
        indexed_to = max(indexed_to, end)

    while pos < n:
        while idx < len(reusable) and reusable[idx][2] < pos:
            idx += 1
        if idx < len(reusable) and reusable[idx][2] == pos:
            # Copy contiguous reusable groups verbatim!
            while idx < len(reusable) and reusable[idx][2] == pos:
                cs, ce, _, oe = reusable[idx]
                # A trailing partial group (<8 items) can only be copied at EOF.
                if oe == n or ce < len(orig_comp):
                    out += orig_comp[cs:ce]
                    pos = oe
                    idx += 1
                else:
                    break
            continue

        # Find next reusable group we can land on cleanly at bit == 0 (needs target >= pos + 8)
        t_idx = idx
        while t_idx < len(reusable) and reusable[t_idx][2] < pos + 8:
            t_idx += 1
        target = reusable[t_idx][2] if t_idx < len(reusable) else n

        index_window(pos)
        while pos < target:
            # If we wrapped to bit == 0 and target is now too close (<8 bytes) without being EOF, advance target
            if t_idx < len(reusable) and target - pos < 8:
                while t_idx < len(reusable) and reusable[t_idx][2] < pos + 8:
                    t_idx += 1
                target = reusable[t_idx][2] if t_idx < len(reusable) else n
            flag_pos = len(out)
            out.append(0)
            flags = 0
            for bit in range(8):
                if pos >= n:
                    break
                bits_left = 8 - bit
                has_target = t_idx < len(reusable)
                rem = target - pos
                best_len = 0
                best_dist = 0
                if (not has_target or rem > bits_left) and pos + 3 <= n:
                    max_len = min(18, rem - (bits_left - 1)) if has_target else min(18, n - pos)
                    if max_len >= 3:
                        cand = recent.get(new_raw[pos:pos + 3])
                        if cand:
                            win_start = pos - 4095
                            for hit in reversed(cand):
                                if hit < win_start:
                                    break
                                ml = 3
                                while ml < max_len and new_raw[hit + ml] == new_raw[pos + ml]:
                                    ml += 1
                                if ml > best_len:
                                    best_len = ml
                                    best_dist = pos - hit
                                    if best_len == max_len:
                                        break
                if best_len >= 3:
                    out.append(((best_dist >> 8) << 4) | (best_len - 3))
                    out.append(best_dist & 0xFF)
                    index_window(pos + best_len)
                    pos += best_len
                else:
                    flags |= 1 << bit
                    out.append(new_raw[pos])
                    index_window(pos + 1)
                    pos += 1
            out[flag_pos] = flags
        idx = t_idx

    res = bytes(out)
    check, end = decompress_lzb(res)
    if check != new_raw or end != len(res):
        raise ValueError("patch_lzb self-check failed")
    return res


def patch_lzw(orig_comp, new_raw):
    """Compress `new_raw` as LZW1 while copying unchanged flag groups verbatim from `orig_comp`."""
    orig_padded, groups = _scan_lzw(orig_comp)
    n = len(new_raw)
    padded = new_raw + (b"\x00" if n & 1 else b"")
    orig_size = struct.unpack_from("<I", orig_comp, 4)[0]
    if n == orig_size and padded == orig_padded:
        return orig_comp
    nwords = len(padded) // 2
    reusable = _pick_reusable(orig_padded, padded, groups, 2)
    while reusable and reusable[-1][3] == nwords and reusable[-1][1] == len(orig_comp) and nwords != len(orig_padded) // 2:
        reusable.pop()

    out = bytearray(b"LZW1" + struct.pack("<I", n))
    pos = 0
    idx = 0
    recent = {}
    indexed_to = 0

    def index_window(upto):
        nonlocal indexed_to
        start = max(indexed_to, upto - 4095)
        end = min(upto, nwords - 1)
        for p in range(start, end):
            k = padded[p * 2:p * 2 + 4]
            lst = recent.get(k)
            if lst is None:
                recent[k] = [p]
            else:
                if len(lst) >= 64:
                    del lst[:32]
                lst.append(p)
        indexed_to = max(indexed_to, end)

    while pos < nwords:
        while idx < len(reusable) and reusable[idx][2] < pos:
            idx += 1
        if idx < len(reusable) and reusable[idx][2] == pos:
            while idx < len(reusable) and reusable[idx][2] == pos:
                cs, ce, _, oe = reusable[idx]
                if oe == nwords or ce < len(orig_comp):
                    out += orig_comp[cs:ce]
                    pos = oe
                    idx += 1
                else:
                    break
            continue

        t_idx = idx
        while t_idx < len(reusable) and reusable[t_idx][2] < pos + 16:
            t_idx += 1
        target = reusable[t_idx][2] if t_idx < len(reusable) else nwords

        index_window(pos)
        while pos < target:
            if t_idx < len(reusable) and target - pos < 16:
                while t_idx < len(reusable) and reusable[t_idx][2] < pos + 16:
                    t_idx += 1
                target = reusable[t_idx][2] if t_idx < len(reusable) else nwords
            flag_pos = len(out)
            out += b"\x00\x00"
            flags = 0
            for bit in range(16):
                if pos >= nwords:
                    break
                bits_left = 16 - bit
                has_target = t_idx < len(reusable)
                rem = target - pos
                best_len = 0
                best_dist = 0
                if (not has_target or rem > bits_left) and pos + 2 <= nwords:
                    max_len = min(17, rem - (bits_left - 1)) if has_target else min(17, nwords - pos)
                    if max_len >= 2:
                        cand = recent.get(padded[pos * 2:pos * 2 + 4])
                        if cand:
                            win_start = pos - 4095
                            for hit in reversed(cand):
                                if hit < win_start:
                                    break
                                ml = 2
                                while ml < max_len and padded[(hit + ml) * 2:(hit + ml) * 2 + 2] == padded[(pos + ml) * 2:(pos + ml) * 2 + 2]:
                                    ml += 1
                                if ml > best_len:
                                    best_len = ml
                                    best_dist = pos - hit
                                    if best_len == max_len:
                                        break
                if best_len >= 2:
                    out += struct.pack("<H", (best_dist << 4) | (best_len - 2))
                    index_window(pos + best_len)
                    pos += best_len
                else:
                    flags |= 1 << bit
                    out += padded[pos * 2:pos * 2 + 2]
                    index_window(pos + 1)
                    pos += 1
            struct.pack_into("<H", out, flag_pos, flags)
        idx = t_idx

    res = bytes(out)
    check, end = decompress_lzw(res)
    if check != new_raw or end != len(res):
        raise ValueError("patch_lzw self-check failed")
    return res


def blocks(data):
    """Yield (offset, unpacked bytes or None, end or error text) for every packed block in data."""
    at = 0
    while True:
        hits = [h for h in (data.find(m, at) for m in MAGICS) if h >= 0]
        if not hits:
            return
        at = min(hits)
        try:
            out, end = MAGICS[bytes(data[at:at + 4])](data, at)
            yield at, out, end
            at = end
        except (ValueError, IndexError, struct.error) as e:
            yield at, None, str(e)
            at += 4


def main(paths):
    failed = 0
    for path in paths:
        data = Path(path).read_bytes()
        for at, out, end in blocks(data):
            failed += out is None
            print(f"{path} {at:#x}: FAILED {end}" if out is None else
                  f"{path} {at:#x}: {len(out):#x} bytes, ends {end:#x} of {len(data):#x}, {out[:24]!r}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
