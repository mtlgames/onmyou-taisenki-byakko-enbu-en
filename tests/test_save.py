import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save  # noqa: E402


def test_xor_crypt_roundtrip():
    payload = bytes((i * 37 + 11) & 0xFF for i in range(save.PAYLOAD_SIZE))
    for seed in (0, 1, 42, 99, 12345):
        enc = save.xor_crypt(seed, payload)
        assert enc != payload
        assert save.xor_crypt(seed, enc) == payload


def test_pack_unpack_checksum():
    payload = bytearray(save.PAYLOAD_SIZE)
    save.apply_unlock_all(payload)
    save.set_shikigami_stats(payload, rank=8, exp=99999)
    blob = save.pack_save(payload, seed=77)
    assert len(blob) == save.SAVE_SIZE
    magic, csum, seed, out = save.unpack_save(blob)
    assert magic == save.SAVE_MAGIC
    assert seed == 77
    assert csum == save.calc_checksum(out)
    assert out == payload
    assert save.get_flag(out, 0x0B)
    assert save.get_flag(out, 0x15)
    assert save.get_flag(out, 0x1C)
    assert out[0] == 8
    assert struct.unpack_from("<I", out, 8)[0] == 99999


def test_ps2_ecc_known_values():
    # All-zero 128-byte chunk has 0 ECC; all-0xFF 128-byte chunk also has 0 ECC (even parity per byte).
    assert save.ecc_chunk(b"\x00" * 128) == b"\x00\x00\x00"
    assert save.ecc_chunk(b"\xFF" * 128) == b"\x00\x00\x00"
    # Single bit flip at byte 0 bit 0 -> parity=1, cp[1]=0x15 (bits 0,2,4), lp0=0x7F, lp1=0x00
    chunk = bytearray(128)
    chunk[0] = 1
    assert save.ecc_chunk(bytes(chunk)) == bytes((0x15, 0x7F, 0x00))
    # Page ECC is 16 bytes ending in 4x 0xFF
    pe = save.page_ecc(b"\x00" * 512)
    assert len(pe) == 16 and pe[12:] == b"\xFF\xFF\xFF\xFF"
