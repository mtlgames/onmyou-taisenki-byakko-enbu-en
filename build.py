"""build.py: rebuild the disc image.

    python -X utf8 build.py [--out build/onmyou_byakko_en.bin]

Checks the dump against rom.sha1, unpacks it once into work/disc/ (dumpsxiso), then packs work/disc/tree with
mkpsxiso. Writes the .bin and a .cue beside it and prints the image's SHA-1. No translation edits yet: the output is
the original disc, repacked."""
import argparse
import hashlib
import subprocess
import sys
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


def unpack():
    """dumpsxiso writes the -x path into layout.xml as given, so it stays relative to work/disc/."""
    if (DISC / "layout.xml").is_file():
        return
    DISC.mkdir(parents=True, exist_ok=True)
    run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(ROM)], DISC)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "onmyou_byakko_en.bin")
    a = ap.parse_args()
    out = a.out.resolve()
    check_rom.check()
    unpack()
    out.parent.mkdir(parents=True, exist_ok=True)
    run([tool("mkpsxiso"), "-y", "-o", str(out), "-c", str(out.with_suffix(".cue")), "layout.xml"], DISC)
    with open(out, "rb") as f:
        sha1 = hashlib.file_digest(f, "sha1").hexdigest()
    original = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.startswith("#"))
    print(f"{out}\n{out.stat().st_size:,} bytes, sha1 {sha1}" +
          (" (identical to the original)" if sha1 == original else " (differs from the original)"))


if __name__ == "__main__":
    main()
