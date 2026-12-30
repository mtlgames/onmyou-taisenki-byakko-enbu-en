"""imgdiff.py: which 2352-byte sectors of two raw disc images differ, as LBA runs, and in which sector fields.

    python -X utf8 tools/imgdiff.py ORIGINAL.bin BUILT.bin [--limit 30]

Exit 0 when identical, 1 when not."""
import argparse
import sys
from collections import Counter

SECTOR = 2352
CHUNK = 4096  # sectors per read
FIELDS = [(0, 12, "sync"), (12, 16, "header"), (16, 24, "subheader"), (24, 2072, "data"), (2072, 2076, "EDC"),
          (2076, 2352, "ECC")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("original")
    ap.add_argument("built")
    ap.add_argument("--limit", type=int, default=30)
    a = ap.parse_args()
    runs, fields, lba, total = [], Counter(), 0, 0
    with open(a.original, "rb") as fa, open(a.built, "rb") as fb:
        while True:
            x, y = fa.read(CHUNK * SECTOR), fb.read(CHUNK * SECTOR)
            if not x and not y:
                break
            if x != y:
                for i in range(0, max(len(x), len(y)), SECTOR):
                    s, t = x[i:i + SECTOR], y[i:i + SECTOR]
                    if s == t:
                        continue
                    n = lba + i // SECTOR
                    total += 1
                    what = tuple(name for lo, hi, name in FIELDS if s[lo:hi] != t[lo:hi])
                    fields[what] += 1
                    if runs and runs[-1][1] == n - 1 and runs[-1][2] == what:
                        runs[-1][1] = n
                    else:
                        runs.append([n, n, what])
            lba += CHUNK
    print(f"{total} sectors differ, {len(runs)} runs")
    for what, n in fields.most_common():
        print(f"  {n:7} {'+'.join(what)}")
    for lo, hi, what in runs[:a.limit]:
        print(f"LBA {lo}-{hi} ({hi - lo + 1}): {'+'.join(what)}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
