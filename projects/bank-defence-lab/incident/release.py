"""The check before the third release: every test of part C, one after the other. No tag as long as one is red.

    py -X utf8 release.py

It takes about a minute and needs SQL Server, but no Linux. The tests build their practice data new.
"""
import os
import re
import subprocess
import sys
import time

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = [(13, "detect", "test_detect"), (14, "detect/rules", "test_rules"), (15, "payments/approval", "test_approval"),
         (16, "payments/scoring", "test_scoring"), (17, "payments/controls", "test_controls"), (18, "incident", "test_incident")]


def main():
    red = 0
    for lesson, folder, name in TESTS:
        start = time.time()
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", name], cwd=os.path.join(LAB, folder), capture_output=True, text=True, encoding="utf-8", errors="replace")
        ran = re.search(r"Ran (\d+) tests?", r.stderr)
        skipped = re.search(r"skipped=(\d+)", r.stderr)                          # a skipped test has proved nothing
        good = r.returncode == 0 and ran and int(ran[1]) > 0 and not skipped
        red += not good
        print(f"lesson {lesson}  {folder:<20}{ran[1] if ran else '0':>3} tests  {'green' if good else 'RED'}  {time.time() - start:5.1f} s" + (f"   ({skipped[1]} skipped)" if skipped else ""), flush=True)
        if not good:
            print("\n".join("      " + line for line in r.stderr.strip().splitlines()[-4:]))
    print("\nall green. Now you may set your tag" if not red else f"\n{red} red. No tag today")
    sys.exit(1 if red else 0)


if __name__ == "__main__":
    main()
