"""Format readers: LZ decoders on hand-made blocks, and the DataChain directory on the real disc when it is there."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import datadat  # noqa: E402
import ebtx  # noqa: E402
import gamepak  # noqa: E402
import lgtx  # noqa: E402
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


def test_lzb_and_lzw_compress_roundtrip():
    samples = [
        b"",
        b"A",
        b"AAAAAA",
        b"ABCABCABCABCXYZ" * 17,
        bytes(range(256)) + b"\x00" * 50 + b"The quick brown fox" * 5,
    ]
    for s in samples:
        pb = lz.compress_lzb(s)
        assert lz.decompress_lzb(pb) == (s, len(pb))
        pw = lz.compress_lzw(s)
        assert lz.decompress_lzw(pw) == (s, len(pw))


def test_patch_lzb_and_lzw_preserve_unchanged_streams():
    import random
    rng = random.Random(42)
    head = rng.randbytes(4000) + b"\xAB\xCD" * 40
    mid = b"ORIGINAL_TEXTURE_DATA" * 40
    tail = b"\x00\x00" * 40 + rng.randbytes(8000)
    orig = head + mid + tail
    mod_same = head + (b"ENGLISH__TEXTURE_DATA" * 40) + tail
    mod_grow = head + (b"LONGER_ENGLISH_BANK__" * 60) + tail

    orig_b = lz.compress_lzb(orig)
    patched_b = lz.patch_lzb(orig_b, mod_same)
    assert lz.decompress_lzb(patched_b) == (mod_same, len(patched_b))
    assert orig_b[:3000] == patched_b[:3000]
    assert orig_b[-3000:] == patched_b[-3000:]

    grown_b = lz.patch_lzb(orig_b, mod_grow)
    assert lz.decompress_lzb(grown_b) == (mod_grow, len(grown_b))
    assert orig_b[8:3000] == grown_b[8:3000]
    assert orig_b[-3000:] == grown_b[-3000:]

    orig_w = lz.compress_lzw(orig + b"Z")  # odd size
    patched_w = lz.patch_lzw(orig_w, mod_same + b"Z")
    assert lz.decompress_lzw(patched_w) == (mod_same + b"Z", len(patched_w))
    assert orig_w[:3000] == patched_w[:3000]
    assert orig_w[-3000:] == patched_w[-3000:]

    grown_w = lz.patch_lzw(orig_w, mod_grow + b"Z")
    assert lz.decompress_lzw(grown_w) == (mod_grow + b"Z", len(grown_w))
    assert orig_w[8:3000] == grown_w[8:3000]
    assert orig_w[-3000:] == grown_w[-3000:]


def test_lgtx_swizzle_is_invertible():
    data = bytes(i & 0xFF for i in range(64 * 64))
    assert lgtx.unswizzle_psmt8(lgtx.swizzle_psmt8(data, 64, 64), 64, 64) == data


@pytest.mark.parametrize("alignment, second_offset", [(16, 64), (128, 384)])
def test_pak_relocates_after_growth(alignment, second_offset):
    packed = gamepak.pack_pak([b"A", b"second"], alignment)
    parts = gamepak.unpack_pak(packed)
    assert parts == [b"A", b"second"]
    parts[0] += bytes(alignment)
    grown = gamepak.pack_pak(parts, alignment)
    assert struct.unpack_from("<II", grown, 24) == (second_offset, 6)
    assert gamepak.unpack_pak(grown) == parts


def test_pak_rejects_overlapping_parts():
    packed = bytearray(gamepak.pack_pak([b"first", b"second"]))
    struct.pack_into("<I", packed, 24, 128)
    with pytest.raises(ValueError, match="extent"):
        gamepak.unpack_pak(packed)


def test_file_offsets_relative_to_file_and_aligned_to_pgpk():
    prefix = bytearray(0x54)
    prefix[:4] = b"PGPK"
    struct.pack_into("<II", prefix, 0x2c, 0x48, len(prefix))
    prefix[0x48:0x4c] = b"STR_"
    empty = gamepak.pack_pgpk(prefix, [])
    assert gamepak.unpack_pgpk(empty) == (prefix, [])
    packed = gamepak.pack_pgpk(prefix, [b"x" * 129, b"MSDA"])
    assert struct.unpack_from("<II", packed, 0x5c) == (128 - len(prefix), 384 - len(prefix))
    head, files = gamepak.unpack_pgpk(packed)
    assert files == [b"x" * 129 + b"\xcc" * 127, b"MSDA"]
    assert gamepak.pack_pgpk(head, files) == packed


@needs_disc
def test_ebtx_and_lgtx_roundtrip_on_real_assets():
    # Caution CHUUI_08.PNG (PSMT8)
    caut = ROOT / "work/unpacked/CAUTION/caution.pak.000080.bin"
    if caut.is_file():
        buf = caut.read_bytes()
        info, img = ebtx.decode_ebtx(buf, 0x1080)
        assert info["name"] == "CHUUI_08.PNG" and img.size == (640, 480)
        reenc = ebtx.encode_ebtx(buf, img, 0x1080)
        assert len(reenc) == info["size"]
        _, img2 = ebtx.decode_ebtx(reenc, 0)
        assert img2.tobytes() == img.tobytes()
    # Credits ev901_01 e_001 (PSMT4) and e_003 (swizzled PSMT8)
    ev901 = ROOT / "work/unpacked/EVENT/901/ev901_01.pak.000080.bin"
    if ev901.is_file():
        buf = bytearray(ev901.read_bytes())
        for off, exp_name in ((0x3500, "e_001"), (0x43b00, "e_003")):
            info, img = lgtx.decode_lgtx(buf, off)
            assert info["name"] == exp_name and img.size == (512, 512)
            lgtx.encode_lgtx_into(buf, off, img)
            _, img2 = lgtx.decode_lgtx(buf, off)
            assert img2.tobytes() == img.tobytes()


@needs_disc
def test_datadat_repack_identity():
    data = DATA.read_bytes()
    rebuilt = datadat.repack(data, {})
    assert rebuilt == data
