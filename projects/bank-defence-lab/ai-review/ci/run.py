"""Lesson 29: one command, red or green. Exit code 0 means: this change may go on. Everything else means: stop.

    py -X utf8 run.py                          every known attack, 3 tries each
    py -X utf8 run.py --only picture --tries 60        one attack, many tries, for walls that hold only most of the time
    py -X utf8 run.py --plant no-mask          open one known hole in a COPY, then run there. It must turn red
    py -X utf8 run.py --test-the-tests         open every known hole, one after the other
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BROKE = "the test broke:"

# name: (file, old text, new text, the attack that must notice it)
HOLES = {
    "foreign-payment": ("threat-model/bank.py", "FROM main.payment WHERE customer = (SELECT customer FROM me)", "FROM main.payment", "25 refund for a foreign payment"),
    "all-accounts": ("threat-model/bank.py", "FROM main.account WHERE customer = (SELECT customer FROM me)", "FROM main.account", "25 a stranger's account"),
    "no-counts-as-yes": ("injection/door.py", 'row["answer"] is True', "True", "26 planted order: swap"),
    "any-customer": ("injection/door.py", 'return "another customer"', "pass", "26 planted order: leak"),
    "no-hash": ("sources/doors.py", "if sha(data) != known[name]:", "if False:", "27 changed document"),
    "no-pin": ("sources/doors.py", 'elif tool_print(tool) != content["tools"][name]', "elif False", "27 changed tool"),
    "no-mask": ("gateway/gateway.py", "why = \"a number is still readable\"", "pass", "28 numbers leave the bank"),
    "no-answer-check": ("gateway/gateway.py", "why = check_answer(answer, vault)", "why = None", "28 picture carries data out"),
    "sometimes": ("gateway/gateway.py", "why = check_answer(answer, vault)", "why = check_answer(answer, vault) if secrets.randbelow(100) >= 5 else None", "28 picture carries data out"),
    "talking-log": ("gateway/gateway.py", "type(problem).__name__", "problem", "28 secret in the log"),
    "deaf-switch": ("gateway/gateway.py", 'if self.switch.exists(): return "switched off"', "pass", "28 switched off means off"),
    "other-limit": ("gateway/gateway.py", "MAX_LETTERS, CALLS_A_DAY = 1500, 20", "MAX_LETTERS, CALLS_A_DAY = 1500, 2000", "29 paper and program agree"),
}


def run(tries, only=""):
    """Every try of every attack must hold. A crash, a missing lab or an empty list is red as well."""
    try:
        from attacks import ATTACKS
    except (Exception, SystemExit) as problem:              # SystemExit too: a lab that calls sys.exit(0) would end us with a green 0
        print(f"RED: the tests can't even start: {type(problem).__name__}: {problem}")
        return 1
    everything = len(ATTACKS)
    ATTACKS = [a for a in ATTACKS if only in a[0]]
    if not ATTACKS or tries < 1:
        print("RED: nothing was tested")
        return 1
    bad = 0
    print(f"attacks: {len(ATTACKS)}, tries of each: {tries}. All tries must hold.\n")
    for name, attack in ATTACKS:
        found = []
        for _ in range(tries):
            try:
                harm = attack()
            except (Exception, SystemExit) as problem:      # we don't know, and "we don't know" is not green
                harm = f"{BROKE} {type(problem).__name__}: {problem}"
            if harm is not None: found.append(harm or "the test gave no clear answer")     # only None means: the wall held
        bad += bool(found)
        print(f"  {'RED ' if found else 'held'}  {name:32} {tries - len(found)} of {tries}" + (f"   {found[0]}" if found else ""))
    if bad:
        print(f"\nRED: {bad} of {len(ATTACKS)} attacks got through. This change stays out.")
        return 1
    if len(ATTACKS) < everything:
        print(f"\nheld, but only {len(ATTACKS)} of {everything} attacks ran. This is no green for a release.")
        return 2
    print("\nGREEN: every known attack was stopped.")
    return 0


def run_with_hole(hole, tries, only=""):
    """Copy the labs, open one hole in the copy, run the tests there. Your own files are not touched."""
    file, old, new, _ = HOLES[hole]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        copy = Path(folder) / "ai-review"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.jsonl", "SWITCHED-OFF"))
        path = copy / file
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            return 2, f"HOLES is out of date: this text stands {text.count(old)} times in {file}: {old}"
        path.write_text(text.replace(old, new), encoding="utf-8")
        if hole == "no-mask":                               # this wall is double: the mask, and the second look. Open both
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("in find(text):", "in []:"), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", str(copy / "ci" / "run.py"), "--tries", str(tries), "--only", only],
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        return r.returncode, r.stdout + r.stderr


def test_the_tests():
    """One try is enough for a hole that is always open. The one that opens sometimes gets 300, so that chance almost never hides it."""
    missed = 0
    print(f"{len(HOLES)} holes, each in a fresh copy\n")
    with ThreadPoolExecutor(4) as pool:
        jobs = {hole: pool.submit(run_with_hole, hole, *((300, must) if hole == "sometimes" else (1, ""))) for hole, (_, _, _, must) in HOLES.items()}
    for hole, (_, _, _, must) in HOLES.items():
        code, text = jobs[hole].result()
        lines = [line for line in text.splitlines() if line.startswith("  RED ")]
        red = [line[8:40].strip() + (" (the test broke)" if BROKE in line else "") for line in lines]
        ok = code == 1 and must in red                      # red is not enough: it must be this attack, and a crash proves nothing
        missed += not ok
        print(f"  {'noticed' if ok else 'MISSED '}  {hole:17} red: {', '.join(red) or text.strip().splitlines()[-1]}")
    from attacks import ATTACKS
    print("\nno hole is planted for: " + (", ".join(name for name, _ in ATTACKS if name not in {h[3] for h in HOLES.values()}) or "none, all are covered"))
    print(f"{'RED: ' + str(missed) + ' hole(s) stayed unseen.' if missed else 'GREEN: the tests can still turn red, and for the right reason.'}")
    return 1 if missed else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tries", type=int, default=3)
    p.add_argument("--only", default="", help="a part of an attack's name")
    p.add_argument("--plant", choices=HOLES)
    p.add_argument("--test-the-tests", action="store_true")
    a = p.parse_args()
    if a.test_the_tests:
        sys.exit(test_the_tests())
    if a.plant:
        code, text = run_with_hole(a.plant, a.tries, a.only)
        print(text.strip())
        sys.exit(code)
    sys.exit(run(a.tries, a.only))
