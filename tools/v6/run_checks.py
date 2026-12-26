#!/usr/bin/env python3
"""The steps of tools/check_all.sh, five at a time (about half a minute instead of several).

  python3 tools/v6/run_checks.py [LOG]
"""
import os
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HEAVY = ("gerber_roundtrip", "drc.py", "assign_nets", "ipc356_diff")


def run(step):
    t = time.time()
    p = subprocess.run(step[1:], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return step[0], p.returncode, time.time() - t, [l for l in p.stdout.splitlines() if "Debug:" not in l]


def main():
    steps = [shlex.split(l)[1:] for l in open(os.path.join(ROOT, "tools", "check_all.sh")) if l.startswith('step "')]
    steps.sort(key=lambda s: not any(h in " ".join(s) for h in HEAVY))
    bad, log = 0, []
    with ThreadPoolExecutor(5) as ex:
        for name, rc, dt, out in ex.map(run, steps):
            log += [f"== {name} [{dt:.0f} s] exit {rc}", *out]
            print(f"{'ok  ' if rc == 0 else 'FAIL'} {dt:4.0f} s  {name}")
            if rc:
                bad += 1
                print("\n".join("      " + l[:230] for l in out[-14:]))
    print("ALL CHECKS PASSED" if not bad else f"{bad} CHECKS FAILED")
    if len(sys.argv) > 1:
        open(sys.argv[1], "w").write("\n".join(log) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
