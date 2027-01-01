"""Lesson 31: a list of approved programs, tried on real program starts and on an invented month.

    py -X utf8 allow.py files              four files, three questions: what does a name, a folder or a hash really prove?
    py -X utf8 allow.py exercise           24 real program starts from a recorded attack exercise, against two lists
    py -X utf8 allow.py exercise --moved   the same, but the attacker has copied the tool to C:\\Windows\\Temp first
    py -X utf8 allow.py month --watch 14   an invented month at a branch: watch for 14 days, then refuse. Who calls?
    py -X utf8 allow.py --make-extract     starts.jsonl again from the recording of lesson 14

Nothing is blocked on this computer. The program only says what a list would have done (watch mode).
The starts come from OTRF Security-Datasets, MIT licence, see detect/rules/SOURCE.md. The month is invented.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDING = HERE.parent / "detect" / "rules" / "data" / "recording.json"
STARTS = HERE / "starts.jsonl"

# One line of a list: (what it looks at, the value, why it is there)
BY_FOLDER = [("folder", "C:\\Windows\\", "Windows itself"), ("folder", "C:\\Program Files\\", "installed by IT")]
BY_SIGNER = [("signer", "Microsoft Windows", "Windows itself"), ("signer", "Microsoft Windows Publisher", "Windows itself")]


def fits(rule, start):
    kind, value, _ = rule
    if not value:                                                  # an empty line would fit everything, or a start without a hash
        raise ValueError(f"a rule by {kind} without a value")
    if kind == "folder":                                           # Windows does not care about big and small letters, and .. must not lead out
        path = start["path"].lower().replace("/", "\\")
        return path.startswith(value.lower().rstrip("\\") + "\\") and "\\..\\" not in path
    if kind == "signer":                                           # a name on a broken signature proves nothing
        return start["signature"] == "Valid" and start["signer"] == value
    if kind == "hash":
        return start["sha256"].lower() == value.lower()
    raise ValueError(f"unknown kind of rule: {kind}")              # a rule that nobody understands must not open a door


def verdict(rules, start):
    """What is on the list may start. Everything else may not: also what nobody has thought of."""
    return next((rule for rule in rules if fits(rule, start)), None)


def make_extract():
    starts, signatures = [], {}
    for line in RECORDING.read_text(encoding="utf-8").split("\n"):
        e = json.loads(line) if line.strip() else {}
        if "Sysmon" not in e.get("Channel", ""):
            continue
        if e["EventID"] == 1:
            starts.append(e)
        elif e["EventID"] == 7:                                    # "image loaded" holds the signature, also of the program itself
            signatures[(e["Hostname"], e["ImageLoaded"].lower())] = (e["Signature"], e["SignatureStatus"])
    with STARTS.open("w", encoding="utf-8", newline="\n") as out:
        for e in sorted(starts, key=lambda e: e["UtcTime"]):
            signer, state = signatures.get((e["Hostname"], e["Image"].lower()), ("-", "not recorded"))
            out.write(json.dumps({"time": e["UtcTime"], "computer": e["Hostname"].split(".")[0], "user": e["User"].split("\\")[-1], "path": e["Image"],
                                  "sha256": dict(h.split("=") for h in e["Hashes"].split(","))["SHA256"], "signer": signer, "signature": state}) + "\n")
    print(f"{STARTS.name}: {len(starts)} program starts")


def real_starts(moved=False):
    starts = [json.loads(line) for line in STARTS.read_text(encoding="utf-8").splitlines()]
    if moved:
        for s in starts:
            if s["path"].endswith("\\PurpleSharp.exe"):
                s["path"] = "C:\\Windows\\Temp\\PurpleSharp.exe"   # our change. In the recording it lay in the Downloads folder
    return starts


def exercise(moved):
    starts = real_starts(moved)
    for name, rules in (("by folder", BY_FOLDER), ("by signer", BY_SIGNER)):
        refused = [s for s in starts if not verdict(rules, s)]
        print(f"list {name:<10} {len(starts) - len(refused)} may start, {len(refused)} refused")
        for s in refused:
            print(f"    {s['time'][11:19]} {s['computer']:<13}{s['user']:<10}{s['path']}   signature: {s['signature']}")
    shells = [s for s in starts if s["path"].lower().endswith("\\powershell.exe")]
    print(f"on both lists: PowerShell, started {len(shells)} times by {', '.join(sorted({s['user'] for s in shells}))} on {', '.join(sorted(s['computer'] for s in shells))}")


# --- files -----------------------------------------------------------------------------------------------------------------------
def files(folder):
    """Real files, real hashes. Only text that prints one line; nothing is started."""
    good, folder = b"@echo Sitara teller program 4.1\r\n", Path(folder)
    wanted = [("bank/teller.cmd", good), ("downloads/teller.cmd", b"@echo something else\r\n"), ("bank/updates/helper.cmd", b"@echo a stranger\r\n"),
              ("bank/new/teller.cmd", b"@echo Sitara teller program 4.2\r\n")]
    known = hashlib.sha256(good).hexdigest()
    for name, content in wanted:
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        found = hashlib.sha256(p.read_bytes()).hexdigest()
        yield name, p.name == "teller.cmd", name.startswith("bank/"), found == known, found[:8]


# --- an invented month -----------------------------------------------------------------------------------------------------------
def month():
    """(day, program, version, who needs it). Day 1 to 31. Teller and mail every working day, the rest as in real life."""
    days = [d for d in range(1, 32) if d % 7 not in (2, 3)]        # January 2027: the 2nd is a Saturday
    for d in days:
        yield d, "teller", "4.1" if d < 20 else "4.2", "every teller"
        yield d, "mail", "16", "everybody"
        if d % 7 == 4:
            yield d, "cheque-scanner", "2.0", "the cheque desk"
        if d == 18:
            yield d, "free-pdf-tool", "1.0", "one person, never asked IT"
        if d in (28, 29):
            yield d, "salary-run", "9", "Accounts: salaries of the whole bank"
    yield 31, "month-end", "3", "Accounts: closing the books"       # the 31st is a Sunday, and it must be done all the same


def watch(days):
    """Everything that was seen while watching goes on the list, each version by its hash. Then the list refuses."""
    seen = {(p, v) for d, p, v, _ in month() if d <= days}
    refused = {}
    for d, p, v, who in month():
        if d > days and (p, v) not in seen:
            refused.setdefault((p, v), (d, who))
    return seen, refused


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", nargs="?", choices=["files", "exercise", "month"])
    p.add_argument("--moved", action="store_true")
    p.add_argument("--watch", type=int, default=14)
    p.add_argument("--make-extract", action="store_true")
    a = p.parse_args()
    if a.make_extract:
        make_extract()
    elif a.what == "files":
        print(f"{'file':<26}{'right name':<12}{'right folder':<14}{'right hash':<12}its hash")
        for name, *checks, short in files(HERE / "run" / "files"):
            print(f"{name:<26}" + "".join(f"{'yes' if c else 'no':<{w}}" for c, w in zip(checks, (12, 14, 12))) + short)
    elif a.what == "exercise":
        exercise(a.moved)
    elif a.what == "month":
        seen, refused = watch(a.watch)
        print(f"watched {a.watch} days: {len(seen)} programs on the list. From day {a.watch + 1} the list refuses:")
        for (program, version), (day, who) in sorted(refused.items(), key=lambda x: x[1][0]):
            print(f"    day {day:<3} {program + ' ' + version:<20} {who}")
        if not refused:
            print("    nothing")
        if ("free-pdf-tool", "1.0") in seen:
            print("and free-pdf-tool is on the list now, because it was seen. Seen is not approved: somebody must sort")
    else:
        p.print_help()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
