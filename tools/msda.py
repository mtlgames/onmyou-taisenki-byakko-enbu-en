"""On-disc MSDA message tables. Each message owns one or more NUL-ended pages."""
import struct
from functools import lru_cache

from tbl import Table

HEADER = struct.Struct("<4sIII")
ENTRY = struct.Struct("<IBBHI")


@lru_cache(maxsize=1)
def jp_table():
    """Generate the canonical Shift-JIS table from Windows CP932, keeping ASCII @ tags literal."""
    lines = ["00={end}", "0A={nl}"]
    for code in range(0x20, 0xFD00):
        if code > 255 and not (0x81 <= code >> 8 <= 0x9F or 0xE0 <= code >> 8 <= 0xFC):
            continue
        raw = code.to_bytes(1 if code <= 255 else 2, "big")
        try:
            char = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if char.encode("cp932") == raw:
            lines.append(f"{raw.hex()}={char}")
    return Table(lines)


def decode(raw):
    """Decode an exact payload, excluding its delimiter. No stripping or normalization."""
    text, used = jp_table().decode(raw, length=len(raw))
    text = text.replace("{nl}", "\n")
    if used != len(raw) or encode(text) != raw:
        raise ValueError(f"page failed byte roundtrip: {text!r}")
    return text


def encode(text):
    return jp_table().encode(text.replace("\n", "{nl}"))


def unpack(bank, alignment=128):
    """Return (message ID, pointer slot, [(page offset, JP), ...]) in table order."""
    magic, version, count, table = HEADER.unpack_from(bank)
    cursor = HEADER.size + count * ENTRY.size
    if (magic, version, table) != (b"MSDA", 0x10000, 0) or not count or cursor > len(bank):
        raise ValueError("invalid MSDA header or directory length")
    messages = []
    for i in range(count):
        base = HEADER.size + ENTRY.size * i
        mid, n, flag, pad, offset = ENTRY.unpack_from(bank, base)
        if not n or flag != 1 or pad != 0xCCCC or (messages and mid <= messages[-1][0]):
            raise ValueError(f"invalid MSDA entry at {base:#x}")
        if offset != cursor:
            raise ValueError(f"ID {mid}: pointer {offset:#x}, expected {cursor:#x} (gap or overlap)")
        pages = []
        for _ in range(n):
            end = bank.find(b"\0", cursor)
            if end == -1:
                raise ValueError(f"ID {mid}: missing page terminator")
            pages.append((cursor, decode(bank[cursor:end])))
            cursor = end + 1
        if bank[cursor:cursor + 1] != b"\0":
            raise ValueError(f"ID {mid}: missing entry terminator")
        cursor += 1
        messages.append((mid, base + 8, pages))
    if bank[cursor:] != b"\xcc" * (-cursor % alignment):
        raise ValueError(f"unexpected MSDA trailer at {cursor:#x}")
    return messages


def pack(messages, alignment=128):
    """Recompute every pointer from ordered (message ID, list of encoded pages) pairs."""
    out = bytearray(HEADER.pack(b"MSDA", 0x10000, len(messages), 0))
    out.extend(bytes(ENTRY.size * len(messages)))
    previous = -1
    for i, (mid, pages) in enumerate(messages):
        if mid <= previous or not pages or any(b"\0" in page for page in pages):
            raise ValueError(f"invalid MSDA message {mid}")
        ENTRY.pack_into(out, HEADER.size + i * ENTRY.size, mid, len(pages), 1, 0xCCCC, len(out))
        for page in pages:
            out.extend(page)
            out.append(0)
        out.append(0)
        previous = mid
    out.extend(b"\xcc" * (-len(out) % alignment))
    return bytes(out)
