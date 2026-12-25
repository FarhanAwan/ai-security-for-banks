#!/usr/bin/env python3
"""Runs the look of a finding, writes down what it saw, and says whether the finding may be called closed.

    py -X utf8 retest.py run F2 F3        look now, and write it down with date and output
    py -X utf8 retest.py show             what the notes say about each finding
    py -X utf8 retest.py close F2         may we call it closed? If not: why not

    --by NAME       who runs it (default: the tester of the report). The person who repaired it can't close it
    --file F        more findings, for example my-findings.yml
    --notes F       other notes than retests.jsonl

The program only adds to the notes, it never changes them. In BankLab write python3 instead of py -X utf8.
"""
import argparse
import datetime
import hashlib
import inspect
import json
import os
import platform
import secrets
import subprocess
import sys

import probe
from common import HERE, Refused, secrets_in

NOTES = os.path.join(HERE, "retests.jsonl")
OPEN, CLOSED, BROKEN, UNCLEAR = "open", "closed", "work stopped", "unclear"
NOTE = ("finding", "at", "by", "where", "command", "test", "result", "output")


def flat(text):
    return " ".join(str(text).split())


def judge(rule, output, code=0):
    """What did this look show? Closed is only believed when the honest work was seen in the same look."""
    out = flat(output)
    is_open, is_closed, works = (flat(rule[k]) in out for k in ("open_if", "closed_if", "works_if"))
    if code or is_open == is_closed:                # the look itself failed, or it says nothing, or both
        return UNCLEAR
    if is_open:
        return OPEN
    return CLOSED if works else BROKEN


def same_test(rule):
    """A fingerprint of the look, its rules and the lab files that it trusts. If the test changes between "before" and "after", the two can't be compared."""
    code = "".join(inspect.getsource(f) for f in (probe.LOOKS[rule["look"]], *probe.HELPERS, judge)).replace("\r\n", "\n")
    for name in probe.ABOUT[rule["look"]][2]:
        with open(os.path.join(probe.LAB, name), encoding="utf-8-sig") as f:
            code += f.read()
    return hashlib.sha256(json.dumps([rule["look"], code, *(flat(rule[k]) for k in ("open_if", "closed_if", "works_if"))]).encode()).hexdigest()[:12]


def here():
    """Which machine is this? A random name in run/, which never goes into git: the real name of a computer has no place in a report."""
    path = os.path.join(HERE, "run", "machine.txt")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(3))
    with open(path, encoding="utf-8") as f:
        return f"{f.read().strip()} {platform.system()}"


def verdict(finding, notes):
    """-> (state, reason, date). The state is calculated. Nobody can write "closed" by hand."""
    mine = [n for n in notes if n["finding"] == finding["id"]]
    test = same_test(finding["retest"])
    same = [n for n in mine if n["test"] == test]
    if not mine:
        return "NOT TESTED", "nobody has run the test yet", None
    if not same:
        return "NOT PROVEN", "the test was changed since the last run, so before and after can't be compared. Run it again", None
    if any(a["at"] > b["at"] for a, b in zip(same, same[1:])):
        return "NOT PROVEN", "the times in the notes are not in order", None
    if any(n["command"] != f"probe.py {finding['retest']['look']}" or n["result"] in (OPEN, CLOSED) and judge(finding["retest"], n["output"]) != n["result"] for n in same):
        return "NOT PROVEN", "somebody changed the notes: a result doesn't fit its own command and output", None
    last, seen_open = same[-1], [n for n in same if n["result"] == OPEN]
    day = last["at"][:10]
    if last["result"] == OPEN:
        if any(n["result"] == CLOSED for n in same):
            return "OPEN AGAIN", "it was closed once, and the last run found it open", day
        return "OPEN", ("the test has run %d times, and the hole is still there" % len(same) if len(same) > 1 else "seen open, no repair tested yet"), day
    if last["result"] != CLOSED:
        return "NOT PROVEN", "the honest work stopped: that is a new fault, not a repair" if last["result"] == BROKEN else "the last run gave no clear answer", day
    if not seen_open and len(same) < len(mine):
        return "NOT PROVEN", "the test was changed after its first run, so before and after can't be compared", day
    if not seen_open:
        return "NOT PROVEN", "this test has never seen the hole open. Perhaps it can't see it at all", day
    seen_open = [n for n in seen_open if n["where"] == last["where"]]
    if not seen_open:
        return "NOT PROVEN", "the hole was seen open on another machine. Both runs must look at the same one", day
    if last["by"].strip().casefold() == str(finding["owner"]).strip().casefold():
        return "NOT PROVEN", f"{last['by']} repaired it and tested it. Somebody else must run the test", day
    if not finding["repair"]["lasting"]:
        return "NOT LASTING", "the repair worked in the test, but it is gone after the next restart", day
    return "CLOSED", f"seen open on {seen_open[-1]['at'][:10]}, same test again on {day}, and the honest work runs", day


def read_notes(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        try:
            notes = [json.loads(line) for line in f if line.strip()]
        except ValueError:
            notes = [None]
    if not all(isinstance(n, dict) and all(isinstance(n.get(k), str) for k in NOTE) for n in notes):
        raise Refused(f"{os.path.basename(path)} has a line that is not a note")
    return notes


def run(finding, by, path):
    look = finding["retest"]["look"]
    if look not in probe.LOOKS:
        raise Refused(f"{finding['id']}: there is no look called {look}")
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "probe.py"), look], capture_output=True, text=True, encoding="utf-8", timeout=90)
    output = r.stdout.strip() + (("\n" + r.stderr.strip()) if r.returncode else "")
    if secrets_in(output):
        raise Refused(f"{finding['id']}: the output holds {', '.join(secrets_in(output))}. Nothing was written down")
    note = {"finding": finding["id"], "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "by": by, "where": here(),
            "command": f"probe.py {look}", "test": same_test(finding["retest"]), "result": judge(finding["retest"], output, r.returncode), "output": output}
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(note, ensure_ascii=False) + "\n")
    return note


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=["run", "show", "close"]); p.add_argument("ids", nargs="*")
    p.add_argument("--by"); p.add_argument("--file", action="append", default=[]); p.add_argument("--notes", default=NOTES)
    a = p.parse_args()
    import report                                           # here and not above: report.py also needs this file
    data = report.load(a.file)
    bad = report.problems(data)
    if bad:
        raise Refused(f"the findings are not complete, for example {bad[0][0]}: {bad[0][1]}\nFirst: report.py check" + "".join(f" --also {f}" for f in a.file))
    found = {f["id"]: f for f in data["findings"]}
    ids = a.ids or (list(found) if a.do == "show" else [])
    if not ids or any(i not in found for i in ids):
        raise Refused("which finding? There are: " + ", ".join(found))
    names = [data["report"]["tester"], *data["people"]]
    if a.by and a.by not in names:
        raise Refused(f"nobody is called {a.by}. Who ran it? One of: " + ", ".join(names))
    bad = 0
    for i in ids:
        if a.do == "run":
            n = run(found[i], a.by or names[0], a.notes)
            print(f"{i}  {n['at']}  {n['command']}  -> {n['result']}")
            print("\n".join("      " + line for line in n["output"].splitlines()))
            continue
        state, why, _ = verdict(found[i], read_notes(a.notes))
        bad += state != "CLOSED"
        print(f"{i}  {state:<12} {why}" if a.do == "show" else f"{i}: " + (f"closed. {why}" if state == "CLOSED" else f"REFUSED, not closed. {why}"))
    sys.exit(1 if a.do == "close" and bad else 0)


if __name__ == "__main__":
    try:
        main()
    except Refused as e:
        sys.exit(f"REFUSED: {e}")
