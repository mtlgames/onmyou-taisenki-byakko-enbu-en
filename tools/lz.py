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
