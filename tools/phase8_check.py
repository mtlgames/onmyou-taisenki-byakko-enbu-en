"""phase8_check.py: exits 0 when every Phase 8 emulator QA gate passes on the current English build.

Checks (SKILL.md Phase 8 done-when):
1. tools/check.py (unit tests + batches.py lint);
2. tools/phase6_check.py (script lint, 0 unread lines, 9/9 current story-pass verdicts, gfx.py check);
3. boxes.py verifies work/en/text.tsv against docs/boxes.tsv;
4. qa_gate.py check work/qa/manifest.tsv work/qa/verdicts --polish docs/polish.md (0 issues, 0 stale, build hash current);
5. textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv (all 662 MSDA strings reached, 0 failing);
6. inkbox.py --tol 2 --vert on centred boxes (gp_mg_tally and gp_results);
7. Stress saves (work/saves/stress_*.ps2) valid and their menu sheets present in work/qa/manifest.tsv;
8. Cold-boot smoke test passes on build/onmyou_byakko_en.cue (via tools/when_idle.py)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def run(cmd, label):
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    print(f"== {label}: {'ok' if r.returncode == 0 else f'FAILED ({r.returncode})'}", flush=True)
    if r.stdout.strip():
        lines = r.stdout.strip().splitlines()
        print("\n".join(lines[-40:] if r.returncode else lines[-8:]), flush=True)
    if r.returncode:
        sys.exit(r.returncode)


def check_stress_saves():
    manifest = (ROOT / "work/qa/manifest.tsv").read_text(encoding="utf-8")
    for name in ("stress_max.ps2", "stress_mid.ps2", "stress_min.ps2"):
        p = ROOT / "work/saves" / name
        if not p.is_file():
            sys.exit(f"missing stress save {p}")
        run([*PY, "tools/debug/save.py", "info", str(p)], f"save.py info ({name})")
    for sid in ("stress/stress_max_status", "stress/stress_max_status_crop",
                "stress/stress_mid_status", "stress/stress_min_status",
                "stress/stress_max_shikigami", "stress/stress_max_stage", "stress/stress_max_stage_crop",
                "stress/stress_min_stage", "stress/stress_min_stage_crop",
                "stress/stress_max_audio", "stress/stress_max_adjust"):
        if f"{sid}\t" not in manifest:
            sys.exit(f"stress sheet missing from manifest: {sid}")
    print("== stress saves & sheets: ok", flush=True)


def main():
    run([*PY, "tools/check.py"], "tools/check.py")
    run([*PY, "tools/phase6_check.py"], "tools/phase6_check.py")
    run([*PY, str(Path(SCRIPTS) / "boxes.py"), "work/en/text.tsv", "docs/boxes.tsv"], "boxes.py")
    run([*PY, str(Path(SCRIPTS) / "qa_gate.py"), "check", "work/qa/manifest.tsv", "work/qa/verdicts",
         "--polish", "docs/polish.md"], "qa_gate.py check")
    run([*PY, str(Path(SCRIPTS) / "textcover.py"), "work/qa/cover", "build/strings.tsv",
         "--waive", "docs/text_unshown.tsv"], "textcover.py")
    run([*PY, str(Path(SCRIPTS) / "inkbox.py"), "work/qa/raw/gp_mg_tally/f001650.png",
         "66,120,466,38", "--ink", "240,240,240", "--diff", "50", "--tol", "2", "--vert"],
        "inkbox.py (gp_mg_tally)")
    run([*PY, str(Path(SCRIPTS) / "inkbox.py"), "work/qa/raw/gp_results/final.png",
         "154,50,288,38", "--ink", "240,240,240", "--diff", "50", "--tol", "2", "--vert"],
        "inkbox.py (gp_results)")
    check_stress_saves()
    run([*PY, "tools/when_idle.py", "--max-wait", "1800", "--",
         *PY, str(Path(SCRIPTS) / "emu.py"), "build/onmyou_byakko_en.cue",
         "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
        "cold-boot smoke")
    print("phase 8 check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
