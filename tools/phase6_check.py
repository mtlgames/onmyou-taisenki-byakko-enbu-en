"""phase6_check.py: exits 0 when the script and the graphics are translated and reviewed (docs/status.json, phase 6).

- batches.py lint: every line has English, control codes, glossary, widths;
- every line was read by the reviewer (batches.py pairs --rest finds none);
- the story pass has a current ok/fixed verdict for each chapter, as the script reads now;
- gfx.py check: each texture of the disc is redrawn, or listed as without text or kept.

Needs work/unpacked (tools/unpack.py) and the review records in work/qa/story."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
STORY = "work/qa/story"
GATE = Path(SCRIPTS) / "qa_gate.py"


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def lint():
    return run("tools/batches.py", "lint")


def reviewed():
    code, out = run("tools/batches.py", "pairs", "--rest", "--out", "build/phase6_rest.txt")
    return code or not re.search(r"^0 different texts ", out, re.M), out


def story():
    for step in (("tools/batches.py", "chapters"), (GATE, "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt")):
        code, out = run(*step)
        if code:
            return code, out
    return run(GATE, "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts")


def script():
    first = story()  # the unread lines are those outside the chapters it writes
    return [("story pass", *first), ("reviewer", *reviewed())]


def main():
    with ThreadPoolExecutor(3) as pool:
        a, b, c = pool.submit(lint), pool.submit(script), pool.submit(run, "tools/gfx.py", "check")
        results = [("script lint", *a.result()), *b.result(), ("graphics", *c.result())]
    for name, code, out in results:
        print(f"== {name}: {'FAILED' if code else 'ok'}\n{out.strip()}")
    return 1 if any(code for _, code, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
