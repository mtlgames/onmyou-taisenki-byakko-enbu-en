"""wrap.py: turn unwrapped English into the hard-wrapped lines this engine needs (it never wraps by itself).

    python -X utf8 tools/wrap.py SRC.tsv .. work/tl/fix_name.tsv     rows for `batches.py fix`
    python -X utf8 tools/wrap.py SRC.tsv .. --batches                work/tl/bNNN.out.tsv for every existing batch

Several SRC files: a later row for the same id wins. SRC: id<TAB>English, the id short (12001, 10201_2, prototype_2000) or in full (main_12001_1). A backslash and n is a
break that must stay; everything else is wrapped to the box in tools/marker.py LIMITS, in as few lines as fit and as
even as possible. @CR@ is added where the Japanese has it. A line that can't fit is left for `batches.py check`."""
import re
import sys
from functools import lru_cache
from pathlib import Path

import batches
import marker


def wrap(text, limit, room, entry):
    words = [w.replace("\0", " ") for w in re.sub(r"\b(slot|Player) (\d)", "\\1\0\\2", text).split(" ")]
    size = [batches.width(w, entry) for w in words]
    gap = batches.width(" ", entry)

    @lru_cache(None)
    def best(i, left):
        """Least uneven way to set words[i:] on `left` lines, as (cost, breaks)."""
        w, out = -gap, (float("inf"), ())
        for j in range(i, len(words)):
            w += gap + size[j]
            if w > limit:
                break
            if j == len(words) - 1:
                return min(out, ((limit - w) ** 2, (len(words),))) if left == 1 else out
            if left > 1:
                cost, rest = best(j + 1, left - 1)
                out = min(out, (cost + (limit - w) ** 2, (j + 1, *rest)))
        return out

    for n in range(1, room + 1):
        cost, breaks = best(0, n)
        if breaks:
            return [" ".join(words[a:b]) for a, b in zip((0, *breaks), breaks)]
    return [text]


def full_id(key):
    if not key[0].isdigit() and key.count("_") == 2 or key.startswith("elf"):
        return key
    bank, _, rest = key.partition("_") if not key[0].isdigit() else ("main", "", key)
    return f"{bank}_{rest}" if "_" in rest else f"{bank}_{rest}_1"


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    entries, out = batches.index(), {}
    for line in [row for src in argv[:-1] for row in Path(src).read_text(encoding="utf-8").splitlines()]:
        if not line or line.startswith("#"):
            continue
        key, tab, text = line.partition("\t")
        key = full_id(key)
        if not tab or key not in entries:
            sys.exit(f"no tab or unknown id: {line!r}")
        e = entries[key]
        limit, room = marker.LIMITS.get(e["box"], (10 ** 6, 1))
        rows = [r for part in text.split("\\n") for r in wrap(part, limit, room, e)]
        text = "\\n".join(rows)
        if "@CR@" in e["jp"]:  # after the blank first line, where 50501 and 50502 have it
            text = " \\n@CR@" + text[3:] if text.startswith(" \\n") else "@CR@" + text
        out[key] = text
    if argv[-1] != "--batches":
        Path(argv[-1]).write_text("".join(f"{k}\t{v}\n" for k, v in out.items()), encoding="utf-8", newline="\n")
        return
    for path in batches.existing():
        ids = [r[0] for r in batches.read_tsv(path)]
        missing = [i for i in ids if i not in out]
        if missing:
            print(f"{path.stem}: no English for {len(missing)}: {missing[:8]}")
        path.with_suffix(".out.tsv").write_text("".join(f"{i}\t{out[i]}\n" for i in ids if i in out),
                                                encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
