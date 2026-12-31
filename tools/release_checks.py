"""release_checks.py: repo-specific jp_left and debug_off gates called by tools/release.py.

    python -X utf8 tools/release_checks.py jp-left
    python -X utf8 tools/release_checks.py debug-off
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import datadat  # noqa: E402
import gamepak  # noqa: E402
import lz  # noqa: E402
import marker  # noqa: E402
import msda  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
ORIG_TREE = ROOT / "work/disc/tree"
EN_STAGE = ROOT / "work/en"
EN_TREE = EN_STAGE / "tree"


def _run(cmd, label):
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"{label} failed (exit {r.returncode}):\n{r.stdout}")
    print(f"  {label}: ok", flush=True)


def _extract_msda_banks():
    data = (EN_TREE / "DATA.DAT").read_bytes()
    entries = {n: data[o:o + s] for n, o, s, *_ in datadat.entries(data)}
    common = gamepak.unpack_pak(lz.decompress_lzb(entries["DATA/common.lz"])[0])
    _, common_files = gamepak.unpack_pgpk(common[0])
    sample_pak = gamepak.unpack_pak(entries["DATA/sample.pak"])[0]
    _, sample_files = gamepak.unpack_pgpk(lz.decompress_lzw(sample_pak)[0])
    return (
        ("main", common_files[4]),
        ("prototype", common_files[3]),
        ("sample", sample_files[15]),
    )


def cmd_jp_left():
    EN_STAGE.mkdir(parents=True, exist_ok=True)
    for bank, raw in _extract_msda_banks():
        pages = {
            (mid, i): (slot, off, text)
            for mid, slot, parts in msda.unpack(raw, 1 if bank == "sample" else 128)
            for i, (off, text) in enumerate(parts, 1)
        }
        slots, ft_spans = [], []
        for row in marker.script(bank):
            slot, off, val = pages.pop((row["msg"], row["page"]))
            if row["kind"] == "text":
                if val != row["en"]:
                    sys.exit(f"{row['id']}: built {bank} MSDA != script EN")
                slots.append(f"{slot:x} {off:x}\n")
            elif row["kind"] == "font-test":
                ft_spans.append((off, off + len(msda.encode(val)) + 2))
        if pages:
            sys.exit(f"{bank}: unexpected extra pages in built MSDA")
        msda_path = EN_STAGE / f"{bank}.msda"
        msda_path.write_bytes(raw)
        slots_path = msda_path.with_suffix(".slots")
        slots_path.write_text("".join(slots), encoding="ascii")
        range_args = []
        if ft_spans:
            lo, hi = min(a for a, _ in ft_spans), max(b for _, b in ft_spans)
            if lo > 0:
                range_args += ["--range", f"0-{lo - 1:x}"]
            if hi < len(raw):
                range_args += ["--range", f"{hi:x}-{len(raw) - 1:x}"]
        _run([*PY, str(Path(SCRIPTS) / "jp_left.py"), str(msda_path),
              "--sjis", "--kanji-runs", "--min", "2", "--slots", str(slots_path), *range_args],
             f"jp_left ({bank} MSDA)")

    # Scan ELF data/string sections (past .text) for any remaining Japanese Shift-JIS strings
    _run([*PY, str(Path(SCRIPTS) / "jp_left.py"), str(EN_TREE / "SLPS_204.17"),
          "--sjis", "--range", "1a0000-225e30"], "jp_left (SLPS_204.17 data)")
    return 0


def cmd_debug_off():
    writes = ROOT / "build/elf_writes.txt"
    if not writes.is_file():
        sys.exit("missing build/elf_writes.txt (run build.py first)")
    for i, line in enumerate(writes.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        label = parts[3] if len(parts) >= 4 else ""
        if not (label.startswith("patch_title:") or label.startswith("vwf.asm:")):
            sys.exit(f"build/elf_writes.txt:{i}: unexpected write label {label!r}")
    _run([*PY, str(Path(SCRIPTS) / "romdiff.py"),
          str(ORIG_TREE / "SLPS_204.17"), str(EN_TREE / "SLPS_204.17"),
          "--writes", str(writes)], "romdiff (SLPS_204.17)")
    # Verify built main MSDA is real English, not phase-5 marker strings
    main_raw = dict(_extract_msda_banks())["main"]
    for mid, _, parts in msda.unpack(main_raw, 128):
        if mid == 10001:
            txt = parts[0][1]
            if txt.startswith("[10001]") or "quick brown fox" in txt.lower():
                sys.exit(f"marker text found in built MSDA id 10001: {txt!r}")
            break
    print("  debug_off: ok (no debug hooks compiled into SLPS_204.17; no marker text)", flush=True)
    return 0


def main(argv=None):
    cmd = (argv or sys.argv[1:])[:1]
    if cmd == ["jp-left"]:
        return cmd_jp_left()
    if cmd == ["debug-off"]:
        return cmd_debug_off()
    sys.exit("usage: python -X utf8 tools/release_checks.py jp-left|debug-off")


if __name__ == "__main__":
    sys.exit(main())
