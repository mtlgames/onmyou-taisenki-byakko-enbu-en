"""Tests for English insertion: ELF patching, romdiff write log, branch safety, and MSDA banks."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import msda  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import romdiff  # noqa: E402

TREE = ROOT / "work/disc/tree"
BASE = insert.ELF_BASE


def _mips_swallowed_targets(elf, spans):
    """Return any external MIPS branch/jump within +-4 KB landing strictly inside an overwritten code span."""
    swallowed = []
    for lo, hi in spans:
        scan_lo = max(0x100000, (lo - 4096) & ~3)
        scan_hi = min(len(elf) + BASE - 4, (hi + 4096) & ~3)
        for pc in range(scan_lo, scan_hi, 4):
            if lo <= pc < hi:
                continue  # instructions inside the overwritten span itself are replaced
            off = pc - BASE
            if off < 0 or off + 4 > len(elf):
                continue
            word, = struct.unpack_from("<I", elf, off)
            op = word >> 26
            target = None
            if op in (2, 3):  # j, jal
                target = ((pc + 4) & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
            elif op in (4, 5, 6, 7, 20, 21, 22, 23):  # beq/bne/blez/bgtz (+ likely)
                imm = struct.unpack("<h", struct.pack("<H", word & 0xFFFF))[0]
                target = pc + 4 + (imm << 2)
            elif op == 1 and ((word >> 16) & 0x1F) in (0, 1, 2, 3, 16, 17, 18, 19):  # REGIMM
                imm = struct.unpack("<h", struct.pack("<H", word & 0xFFFF))[0]
                target = pc + 4 + (imm << 2)
            elif op == 17 and ((word >> 21) & 0x1F) == 8:  # BC1F/BC1T
                imm = struct.unpack("<h", struct.pack("<H", word & 0xFFFF))[0]
                target = pc + 4 + (imm << 2)
            if target is not None and lo < target < hi:
                swallowed.append((pc, target, (lo, hi)))
    return swallowed


def _asm_allowed_ranges(elf_len):
    """Assemble vwf.asm onto all-00 and all-FF buffers to derive its exact allowed byte spans."""
    mask = bytearray(elf_len)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "tree").mkdir()
        (td / "widths.bin").write_bytes(bytes(range(95)))
        for fill in (0x00, 0xFF):
            img = bytearray([fill]) * elf_len
            (td / "tree/SLPS_204.17").write_bytes(img)
            subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/vwf.asm"], cwd=td, check=True)
            out = (td / "tree/SLPS_204.17").read_bytes()
            for i, (a, b) in enumerate(zip(img, out)):
                if a != b:
                    mask[i] = 1
    ranges = []
    i = 0
    while i < elf_len:
        if mask[i]:
            j = i
            while j < elf_len and mask[j]:
                j += 1
            ranges.append(range(i, j))
            i = j
        else:
            i += 1
    return ranges


@pytest.mark.skipif(not (TREE / "SLPS_204.17").exists(), reason="disc not unpacked")
def test_elf_patch_romdiff_and_branches():
    orig_elf = (TREE / "SLPS_204.17").read_bytes()
    widths_bytes = bytes(batches.WIDTHS.values())
    assert len(widths_bytes) == 95

    patched_elf, writes_lines = insert.patch_elf(orig_elf, widths_bytes)
    assert len(patched_elf) == len(orig_elf)

    # 1. Verify every single write via romdiff.py --writes logic (zero unlogged diffs, zero overlaps)
    parsed = []
    for line in writes_lines:
        off, orig_hex, new_hex, by = line.split(None, 3)
        parsed.append((int(off, 16), bytes.fromhex(orig_hex), bytes.fromhex(new_hex), by))
    errs, ok = romdiff.check(orig_elf, patched_elf, [], parsed)
    assert errs == [], errs
    assert ok > 0

    # 2. Verify every diff also falls within the union of vwf.asm's 00/FF spans and patch_title's documented slots
    title_ranges = [
        range(0x1EC4D0, 0x1EC4D0 + 24),
        range(0x225C40, 0x225C40 + 64),
        *(range(a - BASE, a - BASE + 4) for a in (0x52EEA0, 0x52EEA8, 0x52EEB8, 0x52EED0, 0x52EEDC, 0x52EEE4)),
    ]
    allowed = _asm_allowed_ranges(len(orig_elf)) + title_ranges
    errs2, _ = romdiff.check(orig_elf, patched_elf, allowed, [])
    assert errs2 == [], errs2

    # 3. Verify no external MIPS branch/jump targets strictly inside any overwritten code span
    code_spans = [(r.start + BASE, r.stop + BASE) for r in allowed if r.start + BASE < 0x5C0000]
    assert _mips_swallowed_targets(orig_elf, code_spans) == []


def test_english_msda_banks():
    export = []
    for bank, expected_msgs, expected_text in (("main", 1669, 662), ("prototype", 33, 26), ("sample", 8, 7)):
        before = len(export)
        raw = insert.make_bank(bank, export)
        assert len(export) - before == expected_text
        unpacked = {(mid, i): text for mid, _, pages in msda.unpack(raw, 1 if bank == "sample" else 128)
                    for i, (_, text) in enumerate(pages, 1)}
        assert len({mid for mid, _ in unpacked}) == expected_msgs
        for row in marker.script(bank):
            got = unpacked.pop((row["msg"], row["page"]))
            if row["kind"] == "text":
                assert got == row["en"], row["id"]
            else:
                assert got == row["jp"], f"non-text row {row['id']} changed"
        assert not unpacked
    # Every active English line fits its measured box limit
    for eid, group, _, en in export:
        if group == "unused":
            continue
        budget, max_lines = marker.LIMITS[group]
        lines = batches.lines(en)
        assert len(lines) <= max_lines, f"{eid}: {len(lines)} > {max_lines}"
        for line in lines:
            w = sum(batches.WIDTHS[c] for c in line)
            assert w <= budget, f"{eid}: {w} > {budget} ({line!r})"
