"""Who decides at three in the morning, and does the list still work when the bank's own systems are down?

    py -X utf8 phones.py                                      check the list
    py -X utf8 phones.py --down mail desk                     the same, when these ways don't work
    py -X utf8 phones.py --ask "switch off netbank" --silent Junaid        who says yes, and after how many minutes?
    py -X utf8 phones.py --paper                              one page to print and put into the wallet

All names and numbers are invented, and the numbers can't exist. "home" is a line that has nothing to do with the bank.
"""
import argparse
import json
import os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
INSIDE = {"mail", "chat", "desk"}           # these fall together with the bank's own network
MAX_AGE = 90                                # days. Our example setting


def load(path=os.path.join(HERE, "phones.json")):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ways(p, name, down=()):
    return {k: v for k, v in p["people"][name]["ways"].items() if k not in down}


def check(p, down=(), today=None):
    bad = []
    age = ((today or date.today()) - date.fromisoformat(p["checked_on"])).days
    if age < 0:
        bad.append("the day of the last check lies in the future")
    if age > MAX_AGE:
        bad.append(f"nobody has checked the numbers for {age} days (at most {MAX_AGE})")
    for role, names in p["roles"].items():
        for n in names:
            if n not in p["people"]:
                bad.append(f"{role}: {n} is not in the list of people")
        if len(set(names)) < 2:
            bad.append(f"{role}: only one person. What if they sleep?")
        if not any(ways(p, n, down) for n in names if n in p["people"]):
            bad.append(f"{role}: nobody can be reached")
    for n in p["people"]:
        free = [w for w in ways(p, n) if w not in INSIDE]
        if len(free) < 2:
            bad.append(f"{n}: only {len(free)} way that works without the bank's own network")
    if p["roles"]["leads"][0] == p["roles"]["writes"][0]:
        bad.append("the same person leads and writes. Then nobody writes")
    seen = {}
    for n, x in p["people"].items():
        for number in x["ways"].values():
            if number in seen:
                bad.append(f"{n} and {seen[number]} have the same number {number}")
            seen[number] = n
    return bad


def ask(p, what, silent=(), down=()):
    """Call one after the other. Returns the steps, who decides and after how many minutes."""
    found = [r for r in p["roles"] if r.startswith("yes:") and what.strip() and what.strip().lower() in r[5:].lower()]
    role = found[0] if len(found) == 1 else None
    for n in silent:
        if n not in p["people"]:
            raise SystemExit(f"{n} is not in the list of people")
    if role is None:
        raise SystemExit("The list has no such decision, or more than one. It knows: " + ", ".join(r[5:] for r in p["roles"] if r.startswith("yes:")))
    minute, steps = 0, []
    for n in p["roles"][role]:
        if minute >= p["alone_after_minutes"]:
            break
        if n in silent or not ways(p, n, down):
            steps.append((minute, f"{n}: " + ("no answer" if n in silent else "no way to reach them")))
            minute += p["minutes_per_try"]
        else:
            steps.append((minute, f"{n} answers and decides"))
            return steps, n, minute
    lead = next((n for n in p["roles"]["leads"] if n not in silent), None)
    alone = p["alone_after_minutes"]
    steps.append((alone, f"no yes from anybody. Whoever leads ({lead}) decides alone. The plan allows it, and it is written down" if lead else "nobody is left who may decide"))
    return steps, lead, alone


def paper(p):
    out = [f"IF THE BANK IS UNDER ATTACK. Numbers checked on {p['checked_on']}. Keep this on paper, at home.", ""]
    for role, names in p["roles"].items():
        out.append(role.upper())
        for n in names:
            out.append(f"   {n:<11} " + "   ".join(f"{k} {v}" for k, v in ways(p, n, INSIDE).items()))
    out += ["", f"No yes after {p['alone_after_minutes']} minutes: whoever leads decides alone and writes down why.", "Don't use the bank's mail, chat or desk phones. They may be down, or others may be listening."]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--down", nargs="*", default=[])
    ap.add_argument("--silent", nargs="*", default=[])
    ap.add_argument("--ask")
    ap.add_argument("--paper", action="store_true")
    a = ap.parse_args()
    p = load()
    if a.paper:
        print(paper(p))
    elif a.ask:
        for minute, text in ask(p, a.ask, a.silent, a.down)[0]:
            print(f"  +{minute:>2} min  {text}")
    else:
        bad = check(p, a.down)
        print("\n".join(f"PROBLEM  {b}" for b in bad) or "The list holds.")


if __name__ == "__main__":
    main()
