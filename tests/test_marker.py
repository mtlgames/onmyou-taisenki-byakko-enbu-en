"""The English font, MSDA marker insertion and memory card title."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gamepak  # noqa: E402
import lz  # noqa: E402
import marker  # noqa: E402
import msda  # noqa: E402

TREE = ROOT / "work/disc/tree"


def test_title():
    title, split = marker.icon_data(marker.TITLE)
    assert (split, len(title)) == (30, 52)
    assert title[:split].decode("cp932") == "Ｏｎｍｙｏｕ　Ｔａｉｓｅｎｋｉ"
    assert title[split:].decode("cp932") == "Ｂｙａｋｋｏ　Ｅｎｂｕ"
    for invalid in [("X" * 17, "B"), ("X" * 16, "Y" * 16), ("", "B"), ("X\n", "Y")]:
        with pytest.raises(ValueError):
            marker.icon_data(invalid)


@pytest.mark.skipif(not (TREE / "SLPS_204.17").exists(), reason="disc not unpacked")
def test_relocated_title():
    original = (TREE / "SLPS_204.17").read_bytes()
    elf = marker.patch_title(original, marker.TITLE)
    assert len(elf) == len(original)
    for a, b in [(0x52eea0, 0x52eea8), (0x52eed0, 0x52eedc)]:
        hi = struct.unpack_from("<H", elf, a - 0x3fff80)[0]
        lo = struct.unpack_from("<h", elf, b - 0x3fff80)[0]
        offset = (hi << 16) + lo - 0x3fff80
        assert elf[offset:offset+64].rstrip(b"\0") == marker.icon_data(marker.TITLE)[0]
    assert elf[0x1ec4e8:0x1ec508] == original[0x1ec4e8:0x1ec508]


@pytest.mark.skipif(not (TREE / "DATA.DAT").exists(), reason="disc not unpacked")
def test_full_font_and_pages():
    import datadat
    with (TREE / "DATA.DAT").open("rb") as f:
        entries = datadat.entries(f.read(0x9800))
        _, off, size, *_ = next(row for row in entries if row[0] == "DATA/common.lz")
        f.seek(off)
        original = gamepak.unpack_pak(lz.decompress_lzb(f.read(size))[0])[1]
    font, widths = marker.extend_font(original)
    assert len(widths) == 95 and set(widths) == set("".join(marker.TORTURE))
    assert widths["i"] < widths["m"] < widths["W"]
    start = 0x330
    for slot in (1, 2):
        n, = struct.unpack_from("<I", font, 16 + slot * 16)
        end = start + n * 8
        glyphs = list(marker.GLYPH.iter_unpack(font[start:end]))
        assert glyphs == sorted(glyphs)
        by_code = {code: font[pos:pos+512] for code, _, _, pos in glyphs}
        assert len(by_code) == n
        for ch in widths:
            code = int.from_bytes(ch.encode("cp932"), "big")
            assert len(by_code[code]) == 512
            if ch != " ":
                assert any(by_code[code]), ch
        start = end
    export = []
    raw = marker.make_bank("main", widths, export)
    messages = {mid: pages for mid, _, pages in msda.unpack(raw)}
    assert len(messages) == 1669
    assert len(export) == 662
    assert len(messages[10201]) == 4 and len(messages[10202]) == 3
    assert messages[10201][-1][1].startswith("[10201.4]")
    assert messages[10202][0][1].startswith("@CR@[10202.1]")
    for key, group, _, en in export:
        budget, lines = marker.LIMITS[group]
        assert len(en.splitlines()) == lines, key
        assert max(marker.width(s, widths) for s in en.splitlines()) <= budget, key
