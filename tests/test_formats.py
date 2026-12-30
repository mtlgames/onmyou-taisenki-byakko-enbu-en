"""Format readers: LZ decoders on hand-made blocks, and the DataChain directory on the real disc when it is there."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import datadat  # noqa: E402
import lz  # noqa: E402

DATA = ROOT / "work" / "disc" / "tree" / "DATA.DAT"
needs_disc = pytest.mark.skipif(not DATA.is_file(), reason="disc not unpacked (run build.py)")


def test_lzb_literals_and_overlapping_match():
    # literal A, then length 3+2 at distance 1
    block = b"LZB1" + struct.pack("<I", 6) + bytes([0b01, 0x41, 0x02, 0x01])
    assert lz.decompress_lzb(block) == (b"AAAAAA", len(block))


def test_lzw_words():
    # literal word AB, then (1 + 2) words at distance 1 word
    block = b"LZW1" + struct.pack("<I", 8) + struct.pack("<H", 0b01) + b"AB" + struct.pack("<H", 1 << 4 | 1)
    assert lz.decompress_lzw(block) == (b"ABABABAB", len(block))


def test_lzw_odd_size_drops_the_padding_byte():
    block = b"LZW1" + struct.pack("<I", 3) + struct.pack("<H", 0b11) + b"ABC\0"
    assert lz.decompress_lzw(block) == (b"ABC", len(block))


@pytest.mark.parametrize("block", [b"LZB1\x04\0\0\0\x00\x01\x05", b"LZW1\x04\0\0\0\0\0\x51\0"])
def test_bad_distance_is_an_error(block):
    assert [(at, out) for at, out, _ in lz.blocks(block)] == [(0, None)]


def test_datachain_refuses_other_files():
    with pytest.raises(ValueError):
        datadat.entries(b"EB2ChainDH" + bytes(0x1000))


@needs_disc
def test_datachain_directory():
    data = DATA.read_bytes()
    rows = sorted(datadat.entries(data), key=lambda e: e[1])
    assert len(rows) == 547
    assert all(offset % 2048 == 0 and zero == 0 for _, offset, _, _, zero in rows)
    assert all(a[1] + a[2] <= b[1] for a, b in zip(rows, rows[1:]))
    assert rows[-1][1] + rows[-1][2] == len(data)


@needs_disc
def test_real_blocks_end_at_the_file_end():
    data = DATA.read_bytes()
    files = {name: data[offset:offset + size] for name, offset, size, _, _ in datadat.entries(data)}
    for name in ("DATA/CHR/0000zzzz01.lz", "DATA/CHR/0101koge01.lz"):
        out, end = lz.decompress_lzw(files[name])
        assert end == len(files[name])
