#!/usr/bin/env python3
"""The check before the last release: every test of the project, part by part. No tag as long as one is red.

    py -X utf8 release.py A         lessons 1 to 6        (needs nothing)
    py -X utf8 release.py B         lessons 7 to 12       (needs SQL Server)
    py -X utf8 release.py C         lessons 13 to 18      (needs SQL Server)
    py -X utf8 release.py D         lessons 19 to 24      (needs SQL Server)
    py -X utf8 release.py E         lessons 25 to 31      (needs nothing)
"""
import os
import re
import subprocess
import sys
import time

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = {
    "A": [(1, "lesson-01"), (2, "lesson-02"), (3, "lesson-03"), (4, "lesson-04"), (5, "lesson-05"), (6, "lesson-06")],
    "B": [(7, "threat"), (8, "vuln"), (9, "portal"), (10, "identity"), (11, "outside"), (12, "report")],
    "C": [(13, "detect"), (14, "detect/rules"), (15, "payments/approval"), (16, "payments/scoring"), (17, "payments/controls"), (18, "incident")],
    "D": [(19, "sentinel/door"), (20, "sentinel/cases"), (21, "sentinel/tenants"), (22, "sentinel/triage"), (23, "sentinel/approval"), (23, "sentinel/bridge"), (24, "sentinel/scorecard")],
    "E": [(25, "ai-review/threat-model"), (26, "ai-review/injection"), (27, "ai-review/sources"), (28, "ai-review/gateway"), (29, "ai-review/ci"), (30, "capstone"), (31, "endpoint")],
}


def package(folder):
    """Sentinel is one package, so its tests start from the folder above it. Lesson 21 stands alone."""
    return folder.startswith("sentinel/") and folder != "sentinel/tenants"


def words(folder):
    """How to start the tests of this folder."""
    if folder == "portal":                                       # the portal has holes on purpose. We test your repaired one, or ours
        return ["test_portal.py", "portal" if os.path.exists(os.path.join(LAB, "portal", "portal.py")) else "portal_repaired"]
    if folder == "identity":
        return ["test_identity.py"]
    if package(folder):
        return ["-m", "unittest", folder.replace("/", ".") + ".test_" + folder.split("/")[1]]
    return ["-m", "unittest", *sorted(f[:-3] for f in os.listdir(os.path.join(LAB, folder)) if f.startswith("test_") and f.endswith(".py"))]


def main(part):
    red, all_tests = 0, 0
    for lesson, folder in PARTS[part]:
        start = time.time()
        r = subprocess.run([sys.executable, "-X", "utf8", *words(folder)], cwd=LAB if package(folder) else os.path.join(LAB, folder), capture_output=True, text=True, encoding="utf-8", errors="replace")
        ran, skipped = re.search(r"Ran (\d+) tests?", r.stderr + r.stdout), re.search(r"skipped=(\d+)", r.stderr + r.stdout)
        good = r.returncode == 0 and ran and int(ran[1]) > 0 and not skipped                      # a skipped test has proved nothing
        red, all_tests = red + (not good), all_tests + (int(ran[1]) if ran else 0)
        print(f"lesson {lesson:<3} {folder:<24}{ran[1] if ran else '0':>3} tests  {'green' if good else 'RED'}  {time.time() - start:5.1f} s" + (f"   ({skipped[1]} skipped)" if skipped else ""), flush=True)
        if not good:
            print("\n".join("      " + line for line in r.stderr.strip().splitlines()[-4:]))
    print(f"\npart {part}: {all_tests} tests, " + ("all green" if not red else f"{red} red. No tag today"))
    sys.exit(1 if red else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].upper() not in PARTS:
        sys.exit(__doc__)
    main(sys.argv[1].upper())
