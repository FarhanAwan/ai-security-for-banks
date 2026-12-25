#!/usr/bin/env python3
"""Proves the lab itself: python3 ../lesson-06/prove.py 7   (or several numbers; about one minute each). It holds the answers, so read it later.

For each fault: is the symptom there? Is the check red? Does a repair that only hides the symptom stay red, and for the right reason? Is it green after the
right repair? And what would the two door tests alone have said?
"""
import os
import re
import subprocess
import sys

import fault
from faults import FAULTS

MARK = "everyday work   ok"


def me(*args):
    r = subprocess.run(["python3", os.path.join(fault.HERE, "fault.py"), *args], cwd=fault.NET, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def doors(*args):
    out = subprocess.run(["python3", "bank.py", "test", *args], cwd=fault.NET, capture_output=True, text=True).stdout
    return int(re.search(r"(\d+) wrong", out).group(1))


def prove(n, show):
    x, bad = FAULTS[n], []

    def want(what, yes, out=""):
        if not yes: bad.append(what)
        if show or not yes: print(f"  {'ok   ' if yes else 'WRONG'} {what}" + ("\n" + out.rstrip().replace("\n", "\n        ") if out and (show or not yes) else ""), flush=True)

    code, out = me("plant", str(n))
    want("planted, and Junaid's words don't name the cause", code == 0 and x["title"] not in out, out)
    if code: return False
    symptom = fault.everyday()
    want(f"the symptom is real: {len(symptom)} everyday checks are wrong", symptom, "\n".join(symptom))
    print(f"fault {n:>2}  everyday {len(symptom):>2} wrong | bank.py test {doors():>2} wrong | test --all {doors('--all'):>2} wrong", flush=True)
    code, out = me("check")
    want("before the repair: red, the symptom is still there", code == 1 and "still there" in out)
    code, out = me("explain")
    want("the answer stays sealed", code == 1 and x["title"] not in out)
    fault.run(x["hide"])
    code, out = me("check")
    want(f"a repair that hides ({x['hide_name']}): symptom gone, still red", code == 1 and MARK in out, out)
    fault.run(x["unhide"])
    fault.run(x["repair"])
    code, out = me("check")
    want("after the right repair: green", code == 0 and "REPAIRED" in out, out)
    code, out = me("explain")
    want("now the answer opens", code == 0 and x["title"] in out)
    print(f"fault {n:>2}  {'PROVED' if not bad else 'NOT PROVED: ' + '; '.join(bad)}", flush=True)
    return not bad


if __name__ == "__main__":
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(FAULTS)
    sys.exit(0 if all([prove(n, "-v" in sys.argv) for n in numbers]) else 1)
