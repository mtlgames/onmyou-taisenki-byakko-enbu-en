"""review.py: send batches, story chapters or graphics to the review agent (docs/decisions.md D18), six at a time.

    python -X utf8 tools/review.py batch b001 b002 ..     work/review/bNNN.txt (pairs) -> work/review/bNNN.report.md
    python -X utf8 tools/review.py rest                   the lines no reviewer has seen -> work/review/rest.report.md
    python -X utf8 tools/review.py story [NAME ..]        chapters without a current verdict -> work/qa/story/reports/,
                                                          verdicts filed, Minor findings appended to docs/polish.md
    python -X utf8 tools/review.py gfx [GROUP ..]         gfx.py sheets, Japanese beside English
                                                          -> work/review/gfx_GROUP.report.md

The reviewer can't open files, so the brief, the references and the text all go into the prompt."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-sonnet-5-6"
PY = [sys.executable, "-X", "utf8"]
STORY = ROOT / "work/qa/story"
ZOOM = {"moves": "0.5", "title": "1", "effects": "1.5"}  # sheets of the other groups are at zoom 1


def run(*args, **kw):
    return subprocess.run([*PY, *map(str, args)], cwd=ROOT, text=True, encoding="utf-8", **kw)


def review(brief, text, report, images=()):
    refs = ["glossary.md"] if images else ["docs/synopsis.md", "docs/style-reference.md", "glossary.md"]
    docs = [ROOT / "docs" / brief, *(ROOT / r for r in refs), text]
    prompt = "\n\n".join(f"===== {p.relative_to(ROOT).as_posix()} =====\n{p.read_text(encoding='utf-8')}" for p in docs)
    prompt += "\n\nFollow the brief at the top and return the report."
    report.parent.mkdir(parents=True, exist_ok=True)
    flags = [a for i in images for a in ("--image", i)]
    r = run(Path(SCRIPTS) / "review_agent.py", AGENT, "--out", report, *flags, input=prompt, capture_output=True)
    print(f"{text.stem}: exit {r.returncode}", (r.stdout + r.stderr)[-300:] if r.returncode else "", flush=True)
    return r.returncode


def sheets(group):
    """The group's sheet in parts of 1000 px that overlap by 200: an agent sees a taller image scaled down."""
    run("tools/gfx.py", "sheet", group, "--zoom", ZOOM.get(group, "1"), check=True, capture_output=True)
    sheet, out = Image.open(ROOT / f"build/gfx/sheet_{group}.png"), []
    for i, y in enumerate(range(0, max(1, sheet.height - 200), 800)):
        out.append(ROOT / f"build/gfx/part_{group}_{i}.png")
        sheet.crop((0, y, sheet.width, min(sheet.height, y + 1000))).save(out[-1])
    return out


def main(argv):
    if not argv or argv[0] not in ("batch", "rest", "story", "gfx"):
        sys.exit(__doc__)
    jobs, folder = [], ROOT / "work/review"
    if argv[0] == "story":
        run("tools/batches.py", "chapters", check=True)
        run(Path(SCRIPTS) / "qa_gate.py", "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt", check=True)
        todo = run(Path(SCRIPTS) / "qa_gate.py", "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", "1",
                   check=True, capture_output=True).stdout
        for path in sorted((STORY / "chapters").glob("*.txt")):
            if path.stem in argv[1:] or not argv[1:] and path.name in todo:
                jobs.append(("story-reviewer-brief.md", path, STORY / "reports" / f"{path.stem}.md"))
    elif argv[0] == "gfx":
        for group in argv[1:] or sorted(p.stem for p in (ROOT / "gfx").glob("*.tsv") if p.stem != "inventory"):
            jobs.append(("gfx-reviewer-brief.md", ROOT / f"gfx/{group}.tsv", folder / f"gfx_{group}.report.md", sheets(group)))
    else:
        for name in argv[1:] or ["rest"]:
            args = ["--rest"] if name == "rest" else [name]
            run("tools/batches.py", "pairs", *args, "--out", f"work/review/{name}.txt", check=True)
            jobs.append(("reviewer-brief.md", folder / f"{name}.txt", folder / f"{name}.report.md"))
    with ThreadPoolExecutor(6) as pool:  # each job only waits on the network
        failed = sum(map(bool, pool.map(lambda j: review(*j), jobs)))
    if argv[0] == "story":
        for _, path, report in jobs:
            if report.exists():
                run(Path(SCRIPTS) / "qa_gate.py", "verdict", report, STORY / "verdicts" / f"{path.stem}.tsv",
                    "--polish", "docs/polish.md")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
