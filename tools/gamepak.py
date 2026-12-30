"""Read and rebuild the game's PAK and PGPK/FILE directories."""
import struct


def unpack_pak(data):
    count, = struct.unpack_from("<I", data)
    end = 16 + count * 8
    if not count or end > len(data) or any(data[4:16]):
        raise ValueError("invalid PAK header")
    parts = []
    for offset, size in struct.iter_unpack("<II", data[16:end]):
        if offset < end or offset + size > len(data) or any(data[end:offset]):
            raise ValueError(f"invalid PAK extent or padding at {offset:#x}")
        end = offset + size
        parts.append(data[offset:end])
    if any(data[end:]):
        raise ValueError("nonzero PAK trailer")
    return parts


def pack_pak(parts, alignment=128):
    """Sound banks use 16-byte alignment, ordinary PAKs use 128."""
    out = bytearray(16 + len(parts) * 8)
    struct.pack_into("<I", out, 0, len(parts))
    out.extend(bytes(-len(out) % alignment))
    for i, part in enumerate(parts):
        struct.pack_into("<II", out, 16 + 8 * i, len(out), len(part))
        out.extend(part)
        out.extend(bytes(-len(out) % alignment))
    return bytes(out)


def unpack_pgpk(data):
    """Return the prefix before FILE and the files, each including any trailing pad."""
    strings, base = struct.unpack_from("<II", data, 0x2c)
    if (data[:4] != b"PGPK" or data[strings:strings + 4] != b"STR_"
            or data[base:base + 6] != b"FILE\0\0"):
        raise ValueError("invalid PGPK header")
    count, = struct.unpack_from("<H", data, base + 6)
    offsets = [base + x for x in struct.unpack_from(f"<{count}I", data, base + 8)]
    end = base + 8 + 4 * count
    offsets.append(len(data))
    if data[end:offsets[0]] != b"\xcc" * (-end % 128 if count else 0):
        raise ValueError("invalid FILE padding")
    files = []
    for start, stop in zip(offsets, offsets[1:]):
        if start < end or start >= stop or start % 128:
            raise ValueError(f"invalid FILE extent at {start:#x}")
        files.append(data[start:stop])
    return data[:base], files


def pack_pgpk(prefix, files):
    base = len(prefix)
    out = bytearray(prefix)
    struct.pack_into("<I", out, 0x30, base)
    out.extend(struct.pack("<4sHH", b"FILE", 0, len(files)))
    out.extend(bytes(4 * len(files)))
    for i, part in enumerate(files):
        out.extend(b"\xcc" * (-len(out) % 128))
        struct.pack_into("<I", out, base + 8 + 4 * i, len(out) - base)
        out.extend(part)
    return bytes(out)
