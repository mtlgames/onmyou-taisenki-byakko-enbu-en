"""datadat.py: the "DataChain" archive of DATA.DAT.

    python -X utf8 tools/datadat.py list DATA.DAT
    python -X utf8 tools/datadat.py extract DATA.DAT OUTDIR [--match TEXT]

Header: "DataChain", then at 0x18 the entry count. Directory from 0x800: 64-byte entries
{char name[48]; u32 offset; u32 size; u32 tag; u32 zero}."""
import argparse
import struct
from pathlib import Path

DIRECTORY = 0x800
ENTRY = struct.Struct("<48sIIII")


def entries(data):
    if data[:9] != b"DataChain":
        raise ValueError("not a DataChain archive")
    count = struct.unpack_from("<I", data, 0x18)[0]
    out = []
    for i in range(count):
        name, offset, size, tag, zero = ENTRY.unpack_from(data, DIRECTORY + i * ENTRY.size)
        out.append((name.split(b"\0")[0].decode("ascii"), offset, size, tag, zero))
    return out


def repack(orig_data, replacements):
    """Rebuild a DataChain archive replacing named entries (`{name: bytes}`).

    Preserves entry order, tags, 2048-byte alignment, and zero-filled gaps. Unmodified entries are copied verbatim."""
    rows = entries(orig_data)
    header = bytearray(orig_data[:DIRECTORY + len(rows) * ENTRY.size])
    # Preserve the header and any alignment padding up to the first entry's offset (0x9800 on DATA.DAT)
    first_off = min(off for _, off, _, _, _ in rows)
    out = bytearray(orig_data[:first_off])
    new_dir = bytearray(len(rows) * ENTRY.size)
    # Write files in original offset order so offsets remain monotonic
    indexed = sorted(enumerate(rows), key=lambda kv: kv[1][1])
    new_meta = {}
    for idx, (name, off, size, tag, zero) in indexed:
        if len(out) % 2048:
            out += bytes(2048 - (len(out) % 2048))
        new_off = len(out)
        blob = replacements[name] if name in replacements else orig_data[off:off + size]
        out += blob
        new_meta[idx] = (name, new_off, len(blob), tag, zero)
    for idx in range(len(rows)):
        name, new_off, new_sz, tag, zero = new_meta[idx]
        ENTRY.pack_into(new_dir, idx * ENTRY.size, name.encode("ascii"), new_off, new_sz, tag, zero)
    out[DIRECTORY:DIRECTORY + len(new_dir)] = new_dir
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["list", "extract"])
    ap.add_argument("archive")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--match", default="")
    a = ap.parse_args()
    data = Path(a.archive).read_bytes()
    rows = [e for e in entries(data) if a.match in e[0]]
    if a.command == "list":
        for name, offset, size, tag, zero in sorted(rows, key=lambda e: e[1]):
            print(f"{offset:9x} {size:9x} {tag:4x} {zero:x} {data[offset:offset + 8].hex()} {name}")
        return
    if not a.out:
        ap.error("extract needs OUTDIR")
    root = Path(a.out).resolve()
    for name, offset, size, _, _ in rows:
        path = (root / name).resolve()
        if root not in path.parents:
            raise ValueError(f"entry name leaves the output folder: {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data[offset:offset + size])
    print(f"{len(rows)} files -> {root}")


if __name__ == "__main__":
    main()
