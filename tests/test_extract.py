"""Script extraction and coverage checks, including malformed banks without a disc."""
import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
import msda  # noqa: E402


def example():
    # The second message starts at an odd address. The first contains an empty page.
    return (struct.pack("<4sIII", b"MSDA", 65536, 2, 0)
            + struct.pack("<IBBHI", 1, 2, 1, 0xCCCC, 40)
            + struct.pack("<IBBHI", 3, 1, 1, 0xCCCC, 45)
            + b"ab\0\0\0" + "　……！\n ".encode("cp932") + b"\0\0")


def test_msda_pages_offsets_and_alignment():
    raw = example()
    expected = [(1, 24, [(40, "ab"), (43, "")]), (3, 36, [(45, "　……！\n ")])]
    assert msda.unpack(raw, 1) == expected
    padded = raw.ljust(128, b"\xcc")
    assert msda.unpack(padded) == expected
    assert msda.pack([(1, [b"ab", b""]), (3, ["　……！\n ".encode("cp932")])]) == padded


@pytest.mark.parametrize("index,value,error", [
    (0, 0, "header"), (8, 200, "directory"), (20, 0, "invalid MSDA entry"),
    (28, 1, "invalid MSDA entry"), (36, 46, "gap"), (36, 41, "overlap"),
    (44, 1, "entry terminator"), (120, 0, "trailer"),
])
def test_reject_broken_bank(index, value, error):
    bank = bytearray(example().ljust(128, b"\xcc"))
    bank[index] = value
    with pytest.raises(ValueError, match=error):
        msda.unpack(bank)


def test_exact_end_and_extra_data():
    with pytest.raises(ValueError, match="page terminator"):
        msda.unpack(example()[:-2], 1)
    with pytest.raises(ValueError, match="entry terminator"):
        msda.unpack(example()[:-1], 1)
    with pytest.raises(ValueError, match="trailer"):
        msda.unpack(example() + b"\xcc", 1)


def test_tags_unknown_byte_and_missing_ruby():
    text = "@CR@@RP0.05@@RB-0093001@@RP@状況"
    payload = text.encode("cp932") + b"\x01!"
    bank = msda.pack([(3001, [b"abc"]), (40031, [payload])])
    rows = extract.bank_rows("main", bank, 128)
    assert rows[0]["kind"] == "ruby"
    assert rows[1]["jp"] == text + "[01]!"
    with pytest.raises(ValueError, match="missing ruby"):
        extract.bank_rows("main", msda.pack([(40031, [payload])]), 128)


def test_dump_and_check_protect_edits(tmp_path):
    docs = {"sample": extract.bank_rows("sample", example(), 1)}
    extract.dump(docs, tmp_path, "vi")
    path = tmp_path / "sample.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["vi"] = "Edited"
    path.write_text(json.dumps(rows), encoding="utf-8")
    extract.check(docs, tmp_path, "vi")
    with pytest.raises(FileExistsError):
        extract.dump(docs, tmp_path, "vi")
    rows[0]["jp"] = "changed"
    path.write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(ValueError, match="source field jp"):
        extract.check(docs, tmp_path, "vi")
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="expected 3 rows"):
        extract.check(docs, tmp_path, "vi")


def test_reject_missed_bank():
    with pytest.raises(ValueError, match="unaccounted MSDA"):
        extract.inspect_entry(("other", b"prefix" + example()))
