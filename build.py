"""build.py: rebuild the disc image.

    python -X utf8 build.py [--marker | --original] [--out build/onmyou_byakko_en.bin]

Checks the dump against rom.sha1, unpacks it once into work/disc/ (dumpsxiso), stages the English patch
(text, font, VWF assembly, save title, redrawn graphics) into work/en/, then packs with mkpsxiso.
--marker stages the phase 5 measurement disc; --original repacks the unmodified dump."""
import argparse
import hashlib
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402

ROM = ROOT / "rom" / "Onmyou Taisenki - Byakko Enbu (Japan).bin"
DISC = ROOT / "work" / "disc"


def tool(name):
    hits = sorted((ROOT / "tools" / "mkpsxiso").rglob(name + ".exe")) or sorted(
        (ROOT / "tools" / "mkpsxiso").rglob(name))
    if not hits:
        sys.exit(f"{name} missing: python -X utf8 \"$(python tools/skill.py)/scripts/fetch_emu.py\" mkpsxiso")
    return str(hits[0])


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{r.stdout[-2000:]}")


def unpack(disc=DISC):
    """Keep the tree path relative to layout.xml, including in isolated test builds."""
    if (disc / "layout.xml").is_file():
        return
    disc.mkdir(parents=True, exist_ok=True)
    run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(ROM)], disc)


def restore_padding(out):
    """Restore XA area boundaries lost when dumpsxiso coalesces the two dummy runs.

    Mode 2 checksums exclude the sync/address header. Keep the new addresses even
    when a file has grown and the trailing dummy area has moved.
    """
    sector = 2352
    leading = (51225, 76826, 81946, 87066, 92186, 97306)
    size = out.stat().st_size
    if size % sector or size // sector <= leading[-1] + 151:
        raise ValueError(f"unexpected CD image size {size}")
    with ROM.open("rb") as src, out.open("r+b") as dst:
        # LBA 26 is an ordinary blank data sector in this pinned dump.
        src.seek(26 * sector + 16)
        blank = src.read(sector - 16)
        for lba in (*leading, *range(-151, 0)):
            origin = 2 if lba < 0 else 0
            src.seek(lba * sector + 16, origin)
            dst.seek(lba * sector + 16, origin)
            original = src.read(sector - 16)
            current = dst.read(sector - 16)
            if current == original:
                continue
            if current != blank:
                raise ValueError(f"expected dummy sector at LBA {lba}, refusing to overwrite")
            dst.seek(lba * sector + 16, origin)
            dst.write(original)


def pack(disc, out):
    if out.exists() and out.samefile(ROM):
        raise ValueError("output must not be the input dump")
    # dumpsxiso 2.30 can report just the 150-sector postgap after DEMO2.PSS,
    # dropping the preceding 25,601 sectors. Keep the extracted layout intact.
    layout = ET.parse(disc / "layout.xml")
    gaps = layout.findall("./track/directory_tree/dir/dummy")
    if ([gap.get("sectors") for gap in gaps] not in (["97282", "150"], ["97282", "25751"])
            or any(gap.get("type") != "8" for gap in gaps)):
        raise ValueError("unexpected dummy areas in disc layout")
    gaps[-1].set("sectors", "25751")
    layout.write(disc / "rebuild.xml", encoding="utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    run([tool("mkpsxiso"), "-y", "-o", str(out), "-c", str(out.with_suffix(".cue")), "rebuild.xml"], disc)
    restore_padding(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--marker", action="store_true")
    mode.add_argument("--original", action="store_true")
    a = ap.parse_args()
    name = "marker.bin" if a.marker else "onmyou_byakko_en.bin"
    out = (a.out or ROOT / "build" / name).resolve()
    check_rom.check()
    unpack()
    disc = DISC
    if a.marker:
        import marker
        disc = ROOT / "work" / "marker"
        marker.stage(DISC, disc)
    elif not a.original:
        import insert
        disc = ROOT / "work" / "en"
        insert.stage(DISC, disc)
    pack(disc, out)
    with open(out, "rb") as f:
        sha1 = hashlib.file_digest(f, "sha1").hexdigest()
    original = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.startswith("#"))
    print(f"{out}\n{out.stat().st_size:,} bytes, sha1 {sha1}" +
          (" (identical to the original)" if sha1 == original else " (differs from the original)"))


if __name__ == "__main__":
    main()
