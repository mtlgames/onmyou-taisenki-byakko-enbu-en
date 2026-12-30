"""unpack.py: decompress every LZ block of the extracted DATA.DAT files (recon aid).

    python -X utf8 tools/unpack.py work/data/DATA work/unpacked [--jobs 4]

Writes OUT/<path>.<offset>.bin per block and OUT/index.tsv (file, offset, end, file size, unpacked size, magic, name).
Exit 1 if any block fails."""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lz


def one(job):
    source, rel, out = job
    data = Path(source).read_bytes()
    rows = []
    for at, unpacked, end in lz.blocks(data):
        if unpacked is None:
            rows.append((rel, at, "FAILED " + end, len(data), 0, "", ""))
            continue
        target = Path(out) / f"{rel}.{at:06x}.bin"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(unpacked)
        name = unpacked[4:36].split(b"\0")[0].decode("latin1") if unpacked[:4] == b"PGPK" else ""
        rows.append((rel, at, end, len(data), len(unpacked), unpacked[:4].decode("latin1"), name))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    src = Path(a.src)
    files = sorted((p for p in src.rglob("*") if p.is_file()), key=lambda p: -p.stat().st_size)
    jobs = [(str(p), p.relative_to(src).as_posix(), a.out) for p in files]
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = sorted(r for rs in pool.map(one, jobs) for r in rs)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    text = "file\toffset\tend\tfile_size\tunpacked\tmagic\tname\n"
    text += "".join("\t".join(map(str, r)) + "\n" for r in rows)
    (Path(a.out) / "index.tsv").write_text(text, encoding="utf-8", newline="\n")
    failed = [r for r in rows if str(r[2]).startswith("FAILED")]
    print(f"{len(files)} files, {len(rows)} blocks, {len(failed)} failed, {sum(r[4] for r in rows):,} bytes unpacked")
    for r in failed[:10]:
        print("  ", *r[:3])
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
