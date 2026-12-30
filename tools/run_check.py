"""run_check.py: run one phase's check from docs/status.json exactly as written, through git's sh as the harness does.

    python -X utf8 tools/run_check.py PHASE

Exits with the check's own code; exit 2 when the phase has no check."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

phase = int(sys.argv[1])
phases = json.loads((ROOT / "docs" / "status.json").read_text(encoding="utf-8"))["phases"]
check = next(p["check"] for p in phases if p["phase"] == phase)
if not check:
    print(f"phase {phase} has no check")
    sys.exit(2)
sh = "sh"
if os.name == "nt":
    sh = subprocess.run(["git", "var", "GIT_SHELL_PATH"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
print(check, flush=True)
sys.exit(subprocess.run([sh, "-c", check.replace("$SKILL", Path(SKILL).as_posix())], cwd=ROOT).returncode)
