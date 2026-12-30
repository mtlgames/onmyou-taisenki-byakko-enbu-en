"""when_idle.py: wait until the machine has spare CPU, then run a command and exit with its code.

    python -X utf8 tools/when_idle.py [--below 85] [--max-wait 5400] -- COMMAND...

Emulators run at idle priority, so on a PC kept 100% busy by other projects emu.py gets no CPU and times out. Start
this as a background task: it samples the load every 10 s and starts COMMAND after three samples in a row under
--below percent. Exit 75 when the load never dropped within --max-wait seconds (Windows only)."""
import argparse
import ctypes
import subprocess
import sys
import time


def times():
    t = [ctypes.c_ulonglong() for _ in range(3)]
    ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, t))
    idle, kernel, user = (x.value for x in t)  # kernel time includes idle time
    return idle, kernel + user


def load(seconds):
    idle0, all0 = times()
    time.sleep(seconds)
    idle1, all1 = times()
    return 100 * (1 - (idle1 - idle0) / max(1, all1 - all0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--below", type=float, default=85)
    ap.add_argument("--max-wait", type=float, default=5400)
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        ap.error("no command")
    began, calm = time.time(), 0
    while calm < 3:
        if time.time() - began > a.max_wait:
            print(f"when_idle: load stayed over {a.below:.0f}% for {a.max_wait:.0f} s", flush=True)
            sys.exit(75)
        calm = calm + 1 if load(10) < a.below else 0
    print(f"when_idle: started after {time.time() - began:.0f} s", flush=True)
    sys.exit(subprocess.run(command).returncode)


if __name__ == "__main__":
    main()
