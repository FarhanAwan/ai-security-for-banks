#!/usr/bin/env python3
"""The check before the second release: every test of part B, one after the other. No tag as long as one is red.

    py -X utf8 release.py

It takes about a minute and needs SQL Server, but no Linux. The tests build their practice data new, with the holes in it.
So a retest that runs after this finds F3 and perhaps F5 open again: that is right.
"""
import os
import re
import subprocess
import sys
import time

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINE = os.path.exists(os.path.join(LAB, "portal", "portal.py"))
TESTS = [(7, "threat", ["-m", "unittest", "test_threat"]), (8, "vuln", ["-m", "unittest", "test_vuln"]),
         (9, "portal", ["test_portal.py", "portal" if MINE else "portal_repaired"]), (10, "identity", ["test_identity.py"]),
         (11, "outside", ["-m", "unittest", "test_outside"]), (12, "report", ["-m", "unittest", "test_report"])]


def main():
    red = 0
    for lesson, folder, words in TESTS:
        start = time.time()
        r = subprocess.run([sys.executable, "-X", "utf8", *words], cwd=os.path.join(LAB, folder), capture_output=True, text=True, encoding="utf-8")
        ran = re.search(r"Ran (\d+) tests?", r.stderr + r.stdout)
        good = r.returncode == 0 and ran and int(ran.group(1)) > 0              # "0 tests, OK" is not green
        red += not good
        name = folder + (" (your portal.py)" if folder == "portal" and MINE else " (our solution)" if folder == "portal" else "")
        print(f"lesson {lesson:>2}  {name:<27}{ran.group(1) if ran else '0':>3} tests  {'green' if good else 'RED'}  {time.time() - start:5.1f} s", flush=True)
        if not good:
            print("\n".join("      " + line for line in (r.stderr + r.stdout).strip().splitlines()[-4:]))
    print("\nall green. Now you may set your tag" if not red else f"\n{red} red. No tag today")
    sys.exit(1 if red else 0)


if __name__ == "__main__":
    main()
