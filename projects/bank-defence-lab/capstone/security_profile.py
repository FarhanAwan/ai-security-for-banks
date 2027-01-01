#!/usr/bin/env python3
"""The security profile of Marjan Bank: where it stands today, where it wants to be, and what is done first.

A profile is a table in the outcomes of NIST CSF 2.0. One side says what the bank does today and how far that is (the Current
Profile), the other side says how far it has to be (the Target Profile). The difference is the gap, and the gaps become a plan.

    py -X utf8 security_profile.py start         makes my/profile.yml, an empty form
    py -X utf8 security_profile.py check         reads my/profile.yml and says what is not finished
    py -X utf8 security_profile.py gaps          the gaps, the biggest first. Works before the plan is written
    py -X utf8 security_profile.py write         writes my/security-profile.md

Do it after your report (capstone.py report): the report and the retests are your evidence. This program opens no key and
does not know the weaknesses. It checks the form of a profile, not whether your ratings are true. Nadia checks that.
No model, no network, no real bank.
"""
import datetime
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "report"))
from common import Refused, read_yaml                              # noqa: E402  the strict reader of lesson 12

MY = os.path.join(HERE, "my")
FORM = os.path.join(MY, "profile.yml")
PAGE = "security-profile.md"

# The numbers of all 106 outcomes of NIST CSF 2.0, read on 1 January 2027 from NIST's own document (NIST CSWP 29,
# https://doi.org/10.6028/NIST.CSWP.29). Some numbers are missing on purpose: NIST moved those outcomes when it made version 2.0.
# The wording is not here. You copy it from the document yourself, because a wording from memory is often one of version 1.1.
FUNCTIONS = {"GV": "Govern", "ID": "Identify", "PR": "Protect", "DE": "Detect", "RS": "Respond", "RC": "Recover"}
CSF = {
    "GV.OC": (1, 2, 3, 4, 5), "GV.RM": (1, 2, 3, 4, 5, 6, 7), "GV.RR": (1, 2, 3, 4), "GV.PO": (1, 2), "GV.OV": (1, 2, 3),
    "GV.SC": (1, 2, 3, 4, 5, 6, 7, 8, 9, 10),
    "ID.AM": (1, 2, 3, 4, 5, 7, 8), "ID.RA": (1, 2, 3, 4, 5, 6, 7, 8, 9, 10), "ID.IM": (1, 2, 3, 4),
    "PR.AA": (1, 2, 3, 4, 5, 6), "PR.AT": (1, 2), "PR.DS": (1, 2, 10, 11), "PR.PS": (1, 2, 3, 4, 5, 6), "PR.IR": (1, 2, 3, 4),
    "DE.CM": (1, 2, 3, 6, 9), "DE.AE": (2, 3, 4, 6, 7, 8),
    "RS.MA": (1, 2, 3, 4, 5), "RS.AN": (3, 6, 7, 8), "RS.CO": (2, 3), "RS.MI": (1, 2),
    "RC.RP": (1, 2, 3, 4, 5, 6), "RC.CO": (3, 4),
}
IDS = {f"{c}-{n:02d}" for c, ns in CSF.items() for n in ns}

HOW_MANY = 12                                   # outcomes in the profile, as the bootcamp's steps 32 and 33 ask
BIGGEST = 5                                     # gaps that need an action or a decision
RATINGS = {1: "not started", 2: "started", 3: "done in part", 4: "done", 5: "done and tested"}   # 1 and 5 are the bootcamp's words, 2 to 4 are ours
WEIGHT = {"high": 3, "medium": 2, "low": 1}
NO_EVIDENCE = "no evidence"
PEOPLE = ("tariq", "faisal", "imran", "mehwish", "nadia")         # the people of 1-mail.txt. An owner is a role, people change jobs


def words(x):
    return len(str(x or "").split())


def day(x):
    """-> a date, or None"""
    if isinstance(x, datetime.datetime):
        return x.date()
    if isinstance(x, datetime.date):
        return x
    try:
        return datetime.date.fromisoformat(str(x).strip())
    except ValueError:
        return None


def whole(x, low=1, high=5):
    """-> x if it is a whole number from low to high, else None. True is not 1"""
    return x if isinstance(x, int) and not isinstance(x, bool) and low <= x <= high else None


def evidence_file(text, base=HERE):
    """-> why this evidence does not count, or None. Evidence is a file that the bank gave or that your work made"""
    path = str(text or "").strip().replace("\\", "/")
    if not path:
        return f'name a file, or write "{NO_EVIDENCE}"'
    if path.lower() == NO_EVIDENCE:
        return None
    first = path.split("/")[0]
    if first not in ("client", "my") or ".." in path.split("/") or os.path.isabs(path):
        return "evidence is a file under client/ or my/"
    if path.rstrip("/").split("/")[-1].lower().rstrip(". ") in (PAGE, "profile.yml"):      # Windows opens Profile.yml and profile.yml. too
        return "the profile can't be its own evidence"
    if not os.path.isfile(os.path.join(base, *path.split("/"))):
        return f"there is no file {path}"
    return None


def read_form():
    """Like read_yaml, but a day that does not exist, like 2027-02-30, is a sentence for the reader and not a crash"""
    try:
        return read_yaml(FORM)
    except (ValueError, TypeError) as e:
        raise Refused(f"profile.yml is not readable: {e}") from None


def outcomes(d):
    return [o if isinstance(o, dict) else {} for o in d.get("outcomes") or []]


def gap(o):
    return (whole(o.get("target")) or 0) - (whole(o.get("rating")) or 0)


def by_size(d):
    """-> the outcomes that have a gap, the biggest first: gap times the weight of the priority, then the gap, then the number"""
    with_gap = [o for o in outcomes(d) if gap(o) > 0 and o.get("priority") in WEIGHT]
    return sorted(with_gap, key=lambda o: (-gap(o) * WEIGHT[o["priority"]], -gap(o), str(o.get("id"))))


def check_table(d, base=HERE):
    """-> what is not finished in scope, roles and the twelve outcomes. The plan is not looked at here, because it needs the gaps first"""
    if not isinstance(d, dict):
        return ["the file is empty. Start with: security_profile.py start"]
    bad = [f"{k}  this must be a list: each entry starts with a dash, as in templates/profile.yml"
           for k in ("roles", "outcomes", "actions", "accepted") if d.get(k) is not None and not isinstance(d[k], list)]
    if bad:
        return bad
    if words(d.get("scope")) < 4:
        bad.append("scope  one sentence: which part of the bank does this profile describe? A profile of everything is a profile of nothing")
    date = day(d.get("date"))
    if not date:
        bad.append("date  the day of the assessment, like 2027-01-08. A profile is a photograph, and a photograph has a date")
    roles = [str(r).strip() for r in d.get("roles") or [] if r]
    if len(roles) < 2:
        bad.append("roles  at least two roles at the bank that can own an action")
    for r in roles:
        if any(p in re.findall(r"[a-z]+", r.lower()) for p in PEOPLE):
            bad.append(f'roles  "{r}" is a person. Write the role: the person may leave, the role stays')

    rows = outcomes(d)
    if len(rows) != HOW_MANY:
        bad.append(f"outcomes  {len(rows)} there, {HOW_MANY} are asked. All 106 would take a month and nobody would read them")
    seen = set()
    for n, o in enumerate(rows, 1):
        oid = str(o.get("id") or "")
        name = oid or f"outcome {n}"
        if oid not in IDS:
            bad.append(f"{name}  this is no outcome of NIST CSF 2.0. Take the number from NIST's document, like PR.AA-05")
            continue
        if oid in seen:
            bad.append(f"{name}  stands there twice")
        seen.add(oid)
        if words(o.get("wording")) < 5:
            bad.append(f"{name}  wording: copy the outcome from NIST's document")
        if words(o.get("today")) < 4:
            bad.append(f"{name}  today: what does the bank do today? One sentence, from the papers and from your tests")
        rating, target = whole(o.get("rating")), whole(o.get("target"))
        if rating is None:
            bad.append(f"{name}  rating: a whole number from 1 ({RATINGS[1]}) to 5 ({RATINGS[5]})")
        why = evidence_file(o.get("evidence"), base)
        if why:
            bad.append(f"{name}  evidence: {why}")
        elif rating and rating >= 4 and str(o.get("evidence")).strip().lower() == NO_EVIDENCE:
            bad.append(f'{name}  rating {rating} with "{NO_EVIDENCE}". Without a file that shows it, "{RATINGS[rating]}" is a hope: rate it 3 or lower, or find the file')
        if target is None:
            bad.append(f"{name}  target: a whole number from 1 to 5. You set it, from the risk. A tool can't know what this bank can live with")
        elif rating and target < rating:
            bad.append(f"{name}  the target {target} is below today's {rating}. A profile plans what to reach, not what to give up")
        if str(o.get("priority")) not in WEIGHT:
            bad.append(f"{name}  priority: high, medium or low")
        if words(o.get("reason")) < 6:
            bad.append(f"{name}  reason: why this target and this priority? Name the risk, in one sentence")
    missing = [f"{k} ({v})" for k, v in FUNCTIONS.items() if not any(i.startswith(k + ".") for i in seen)]
    if rows and missing:
        bad.append("outcomes  no outcome of: " + ", ".join(missing) + ". A bank that only protects has no plan for the day when protection fails")
    if bad:
        return bad

    if all(o["target"] == 5 for o in rows):
        bad.append("targets  all twelve are 5. Then nothing comes first. Which outcome can stay at 3 or 4 for this bank, and why?")
    if len({o["priority"] for o in rows}) == 1:
        bad.append(f'priorities  all twelve are "{rows[0]["priority"]}". A priority says what comes before what')
    order = by_size(d)
    if len(order) < BIGGEST:
        bad.append(f"gaps  only {len(order)} of your twelve outcomes have a gap. Three weeks before the first customer? Choose the outcomes that matter, not the ones that look good")
    return bad


def check(d, base=HERE):
    """-> (what is not finished, remarks). The first list must be empty before the page is written"""
    bad, notes = check_table(d, base), []
    if bad:
        return bad, notes
    rows, date = outcomes(d), day(d["date"])
    roles = [str(r).strip() for r in d["roles"] if r]
    top_ids = [o["id"] for o in by_size(d)[:BIGGEST]]

    acted, accepted = set(), set()
    for n, a in enumerate(d.get("actions") or [], 1):
        a = a if isinstance(a, dict) else {}
        name = f"action {n}"
        target = next((o for o in rows if o["id"] == a.get("outcome")), None)
        if not target or gap(target) <= 0:
            bad.append(f"{name}  outcome: an outcome of this profile that has a gap")
            continue
        if words(a.get("action")) < 4:
            bad.append(f"{name}  action: what is done? A sentence that someone can start on Monday")
        if str(a.get("owner") or "").strip() not in roles:
            bad.append(f"{name}  owner: one of the roles at the top of the form. An action without an owner is a wish")
        deadline = day(a.get("deadline"))
        if not deadline or (date and deadline <= date):
            bad.append(f"{name}  deadline: a date after the date of the profile")
        if words(a.get("needs")) < 2:
            bad.append(f"{name}  needs: what must be there first? Money, people, a decision")
        acted.add(a["outcome"])
    for n, a in enumerate(d.get("accepted") or [], 1):
        a = a if isinstance(a, dict) else {}
        name = f"accepted {n}"
        target = next((o for o in rows if o["id"] == a.get("outcome")), None)
        if not target or gap(target) <= 0:
            bad.append(f"{name}  outcome: an outcome of this profile that has a gap")
            continue
        if target["priority"] == "high":
            bad.append(f'{name}  {target["id"]} has priority high. A gap can\'t be urgent and accepted on the same page: act, or lower the priority and say why')
        if str(a.get("by") or "").strip() not in roles:
            bad.append(f"{name}  by: the role that accepts the risk. Not you: the tester doesn't own the bank's risk")
        if words(a.get("why")) < 6:
            bad.append(f"{name}  why: one sentence that the board can read")
        accepted.add(a["outcome"])
    for oid in top_ids:
        if oid in acted and oid in accepted:
            bad.append(f"{oid}  has an action and is accepted. One of the two")
        elif oid not in acted and oid not in accepted:
            bad.append(f"{oid}  is one of the {BIGGEST} biggest gaps and has no action. Plan it, or let a role accept it with a reason")

    without = [o["id"] for o in rows if str(o["evidence"]).strip().lower() == NO_EVIDENCE]
    if without:
        notes.append(f'{len(without)} of {HOW_MANY} ratings say "{NO_EVIDENCE}": ' + ", ".join(without) + ". That is honest. Say it to the bank in the same words")
    dates = {}
    for a in d.get("actions") or []:
        o = next((o for o in rows if isinstance(a, dict) and o["id"] == a.get("outcome")), None)
        if o and day(a.get("deadline")):
            dates.setdefault(o["priority"], []).append(day(a["deadline"]))
    if dates.get("high") and dates.get("low") and max(dates["high"]) > min(dates["low"]):
        notes.append("an action of priority high ends after one of priority low. Is that meant?")
    return bad, notes


def cell(x):
    return re.sub(r"\s+", " ", str(x).strip()).replace("|", "/")


def page(d):
    """-> the text of my/security-profile.md. Only for a profile that check() finds complete"""
    rows, order = outcomes(d), by_size(d)
    date = day(d["date"])
    out = [f"# Security profile: {cell(d['scope'])}", "",
           f"Assessed on {date}. In the outcomes of NIST CSF 2.0 (https://doi.org/10.6028/NIST.CSWP.29), in the form of NIST SP 1301.",
           "Rating: " + ", ".join(f"{k} {v}" for k, v in RATINGS.items()) + ".", "",
           "## Today and target", "",
           "| Outcome | What NIST asks | Today | Rating | Evidence | Target | Priority | Gap |", "|---|---|---|---|---|---|---|---|"]
    for f in FUNCTIONS:
        for o in sorted((o for o in rows if o["id"].startswith(f + ".")), key=lambda o: o["id"]):
            out.append(f"| {o['id']} | {cell(o['wording'])} | {cell(o['today'])} | {o['rating']} | {cell(o['evidence'])} | {o['target']} | {o['priority']} | {gap(o)} |")
    out += ["", f"## The {min(BIGGEST, len(order))} biggest gaps", "",
            "Order: the gap times the weight of the priority (high 3, medium 2, low 1).", ""]
    for n, o in enumerate(order[:BIGGEST], 1):
        out.append(f"{n}. **{o['id']}**, from {o['rating']} to {o['target']}, priority {o['priority']}. {cell(o['reason'])}")
    out += ["", "## Action plan", "", "| Outcome | Action | Owner | Deadline | Needs |", "|---|---|---|---|---|"]
    for a in sorted(d.get("actions") or [], key=lambda a: (day(a["deadline"]), a["outcome"])):
        out.append(f"| {a['outcome']} | {cell(a['action'])} | {cell(a['owner'])} | {day(a['deadline'])} | {cell(a['needs'])} |")
    if d.get("accepted"):
        out += ["", "## Gaps that stay open", ""]
        out += [f"- **{a['outcome']}**, for the {cell(a['by'])} to accept: {cell(a['why'])}" for a in d["accepted"]]
    rest = [o["id"] for o in order[BIGGEST:]]
    if rest:
        out += ["", "Smaller gaps, not planned yet: " + ", ".join(rest) + "."]
    without = sum(1 for o in rows if str(o["evidence"]).strip().lower() == NO_EVIDENCE)
    out += ["", f"{without} of {len(rows)} ratings have no evidence. The ratings are the tester's view on the day above, from the papers and the test system. "
            "The targets, the priorities and the gaps that stay open are a proposal until the bank signs them."]
    return "\n".join(out) + "\n"


def main(args):
    if len(args) != 1 or args[0] not in ("start", "check", "gaps", "write"):
        sys.exit(__doc__)
    do = args[0]
    if do == "start":
        os.makedirs(MY, exist_ok=True)
        if os.path.exists(FORM):
            return print("my/profile.yml is there already. It stays as it is")
        shutil.copy(os.path.join(HERE, "templates", "profile.yml"), FORM)
        return print("new: my/profile.yml. Open NIST's document beside it: https://doi.org/10.6028/NIST.CSWP.29 , Appendix A, from the printed page 16 on")
    d = read_form()
    bad, notes = (check_table(d), []) if do == "gaps" else check(d)
    if bad:
        print("\n".join("NOT YET  " + b for b in bad))
        sys.exit(f"{len(bad)} {'point' if len(bad) == 1 else 'points'}.")
    for n in notes:
        print("NOTE  " + n)
    order = by_size(d)
    if do == "check":
        print(f"The profile is complete: {HOW_MANY} outcomes, all six functions, {len(order)} gaps. Its form is right. Whether the ratings are true, only the evidence says.")
    elif do == "gaps":
        for o in order:
            print(f"{o['id']:<9} {o['rating']} -> {o['target']}  {o['priority']:<7} weight {gap(o) * WEIGHT[o['priority']]:>2}  {cell(o['reason'])[:70]}")
    else:
        with open(os.path.join(MY, PAGE), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(d))
        print(f"written: my/{PAGE}. Read it as Nadia would: does each rating have a file, and does each big gap have an owner?")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Refused as e:
        sys.exit(f"REFUSED: {e}")
