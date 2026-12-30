"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it; exit code gates commits.

The steps don't depend on each other, so they run at the same time; each step's output is printed whole."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

steps = [PY + ["-m", "pytest", "-q", str(ROOT / "tests")]]
for name, args in (("lint.py", []), ("batches.py", ["check"])):
    tool = ROOT / "tools" / name
    if tool.exists():
        steps.append(PY + [str(tool), *args])


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")


with ThreadPoolExecutor(len(steps)) as pool:
    results = list(pool.map(run, steps))
for cmd, r in zip(steps, results):
    print(f"== {' '.join(Path(c).name for c in cmd[3:])}: exit {r.returncode}")
    print(r.stdout, end="")
if any(r.returncode for r in results):
    sys.exit(1)
print("check ok")
