#!/usr/bin/env python3
"""Proves that each refusal really works. Reads the good findings, spoils ONE thing at a time, and asks report.py.

    py -X utf8 prove.py             the whole table
    py -X utf8 prove.py --words     with the full reason of each refusal

The last column is the important one: the same spoiled report, but with this one check switched off. It must pass then. Otherwise some
other check caught it, and we would believe in a check that does nothing.
"""
import copy
import datetime
import sys

import report
import retest

F = {"F1": 0, "F2": 1, "F3": 2, "F4": 3, "F5": 4}


def spoil(d, finding, field, value):
    """Change one field, for example severity.reach. The value None takes the field away."""
    x = d["findings"][F[finding]]
    *way, last = field.split(".")
    for step in way:
        x = x[int(step) if step.isdigit() else step]
    if value is None: del x[last]
    else: x[last] = value


def one(finding, field, value=None):
    return lambda d: spoil(d, finding, field, value)


def all_critical(d):
    for f in d["findings"]:
        f["severity"]["level"], f["due"] = "critical", datetime.date(2026, 12, 28)


def later(d):
    """The same good report, but every day in it lies so far ahead that nobody can have seen it yet."""
    move = datetime.date.today() + datetime.timedelta(days=30) - d["report"]["date"]
    d["report"]["date"] += move
    for x in d["decisions"]:
        x["by"] += move
    for f in d["findings"]:
        f["due"] += move
        for e in f["evidence"]:
            e["seen"] += move


def shared(d):
    """F5 shows the evidence and the retest of F2, and even names its lesson."""
    for part in ("lesson", "evidence", "retest"):
        d["findings"][4][part] = copy.deepcopy(d["findings"][1][part])


REPORTS = [
    ("no evidence at all", "evidence", one("F2", "evidence")),
    ("evidence without output", "evidence", lambda d: d["findings"][1]["evidence"].append({"command": "a second look", "seen": datetime.date(2026, 12, 25), "output": ""})),
    ("a cost for engineers", "consequence", one("F2", "costs", "An attacker can run a query against the statement table and read other rows through the session.")),
    ("a cost that names no loss", "consequence", one("F2", "costs", "This is a serious risk, and it should be taken very seriously by everybody.")),
    ("a cost that says only \"very serious\"", "consequence", one("F2", "costs", "This is a very serious risk with a high impact on our customers and on the whole bank.")),
    ("evidence from 2019", "evidence", one("F2", "evidence.0.seen", datetime.date(2019, 1, 1))),
    ("no owner", "owner", one("F1", "owner")),
    ("the owner is a team", "owner", one("F1", "owner", "the network team")),
    ("two owners, and both are in the list", "owner", lambda d: (d["people"].update({"Rehan and Bilal": "network"}), spoil(d, "F1", "owner", "Rehan and Bilal"))),
    ("no date", "date", one("F1", "due")),
    ("\"as soon as possible\"", "date", one("F1", "due", "as soon as possible")),
    ("a date before the report", "date", one("F1", "due", datetime.date(2026, 11, 30))),
    ("critical, in five months", "date", one("F3", "due", datetime.date(2027, 5, 31))),
    ("a report from next month", "date", later),
    ("accepted for a year, repair in ten", "date", lambda d: (spoil(d, "F1", "due", datetime.date(2036, 12, 25)), spoil(d, "F1", "accepted", {"who": "Junaid", "reason": "There is no time this year.", "until": datetime.date(2027, 12, 1)}))),
    ("no reason for the level", "severity", one("F4", "severity.reach", "CVSS 9.8, critical")),
    ("everything is critical", "spread", all_critical),
    ("a repair without \"what stays\"", "repair", one("F1", "repair.stays")),
    ("a repair without a retest", "test_again", one("F1", "retest")),
    ("a retest of something else", "test_again", one("F1", "retest.open_if", "the coffee machine answers")),
    ("open and closed look the same", "test_again", one("F1", "retest.closed_if", "a server without need reaches the payment program: yes")),
    ("the evidence of another finding", "test_again", shared),
    ("evidence from another command", "test_again", one("F2", "evidence.0.command", "py -X utf8 probe.py key")),
    ("the test of another lesson", "test_again", one("F5", "lesson", 7)),
    ("honest work that can't fail", "test_again", one("F5", "retest.works_if", "commit f879550 shows the key")),
    ("a look that nobody has written", "test_again", one("F1", "retest.look", "magic")),
    ("a key inside the evidence", "leaks", lambda d: d["findings"][4]["evidence"].append({"command": "git show f879550:config.py", "seen": datetime.date(2026, 12, 25), "output": 'CLOUD_KEY = "kcl_' + "7Qm2xVb9TzR4wLc8HsKe3NyPd6Ua00RfQ6" + '"'})),
    ("a full customer number", "leaks", one("F2", "who_can", "Every customer. We signed in as customer 88 and changed one number in the address.")),
    ("a phone number with dashes", "leaks", one("F2", "who_can", "Every customer. We called one of them under 0300-123-4567 and asked.")),
    ("a key with spaces in it", "leaks", one("F5", "repair.stays", "The old key was kcl 7Qm2 xVb9 TzR4 wLc8 HsKe 3NyP d6Ua 00Rf Q6 and it is gone.")),
    ("no decision for the board", "decisions", lambda d: d.update(decisions=[])),
    ("seven decisions", "decisions", lambda d: d.update(decisions=(d["decisions"] * 3)[:7])),
    ("ten years to decide", "decisions", lambda d: d["decisions"][0].update(by=datetime.date(2036, 1, 1))),
    ("\"all holes are closed\" in a decision", "plain_words", lambda d: d["decisions"][0].update(if_not="Nothing happens, all holes are closed.")),
    ("\"we tested everything\"", "plain_words", lambda d: d["report"].update(not_tested=["Nothing"])),
    ("a title for engineers", "plain_words", one("F2", "title", "Broken access control in the statement query")),
    ("\"closed\" written by hand", "shape", one("F4", "status", "closed")),
    ("the risk is accepted by the repairer", "acceptance", one("F4", "accepted", {"who": "Bilal", "reason": "There is no time before the end of the year.", "until": datetime.date(2027, 3, 1)})),
    ("a risk that is accepted for ever", "acceptance", one("F4", "accepted", {"who": "Junaid", "reason": "Customers need the night.", "until": datetime.date(2036, 3, 1)})),
    ("two findings with one name", "shape", one("F4", "id", "F1")),
    ("a finding without a number", "shape", one("F4", "id", "the web thing")),
]


OWNER = "the owner opens statement 4712: "
OTHER = "another customer opens statement 4712: "
SEEN = {"open": OWNER + "200, balance shown [removed]\n" + OTHER + "200, balance shown [removed]", "closed": OWNER + "200, balance shown [removed]\n" + OTHER + "404, no balance",
        "work stopped": OWNER + "500, no balance\n" + OTHER + "404, no balance", "unclear": "no answer"}


def note(result, minute, by="the security engineer", **more):
    return {"finding": "F2", "at": f"2026-12-25T10:{minute:02d}:00Z", "by": by, "where": "machine 1", "command": "probe.py record", "result": result, "output": SEEN[result], **more}


RETESTS = [
    ("nobody ran the test", [], "NOT TESTED"),
    ("never seen open", [note("closed", 5)], "NOT PROVEN"),
    ("same command, same result", [note("open", 1), note("open", 5)], "OPEN"),
    ("the honest work stopped", [note("open", 1), note("work stopped", 5)], "NOT PROVEN"),
    ("the server didn't answer", [note("open", 1), note("unclear", 5)], "NOT PROVEN"),
    ("another test after the repair", [note("open", 1, test="another test"), note("closed", 5)], "NOT PROVEN"),
    ("every run with an older test", [note("open", 1, test="another test"), note("closed", 5, test="another test")], "NOT PROVEN"),
    ("\"open\" was changed into \"closed\"", [note("open", 1), note("closed", 5, output=SEEN["open"])], "NOT PROVEN"),
    ("the command was another one", [note("open", 1), note("closed", 5, command="probe.py session")], "NOT PROVEN"),
    ("closed on another machine", [note("open", 1), note("closed", 5, where="machine 2")], "NOT PROVEN"),
    ("the repairer tested it", [note("open", 1), note("closed", 5, by="Bilal")], "NOT PROVEN"),
    ("closed, then open once more", [note("open", 1), note("closed", 5), note("open", 9)], "OPEN AGAIN"),
    ("the clock ran backwards", [note("open", 9), note("closed", 5)], "NOT PROVEN"),
    ("open, repaired, same test closed", [note("open", 1), note("closed", 5)], "CLOSED"),
]


def try_report(good, check, change):
    """-> (reasons with all checks, reasons with this one check switched off)"""
    bad = copy.deepcopy(good)
    change(bad)
    return report.problems(bad), report.problems(bad, without=(check,))


def try_retest(finding, notes):
    test = retest.same_test(finding["retest"])
    return retest.verdict(finding, [{"test": test, **n} for n in notes])


def main():
    good, wrong = report.load(), 0
    first = report.problems(good)
    print(f"the good report: {len(first)} reasons against it\n")
    print(f"{'what we spoiled':<40}{'the report':<12}{'caught by':<13}without this check")
    for name, check, change in REPORTS:
        reasons, without = try_report(good, check, change)
        ok = bool(reasons) and not without
        wrong += not ok
        print(f"{name:<40}{'refused' if reasons else 'GOES OUT':<12}{check:<13}{'would go out' if not without else 'still refused'}")
        if "--words" in sys.argv and reasons:
            print(f"      {reasons[0][0]}: {reasons[0][1]}")
    print(f"\n{'what the notes say':<40}{'state':<12}")
    for name, notes, wanted in RETESTS:
        state, why, _ = try_retest(good["findings"][1], notes)
        wrong += state != wanted
        print(f"{name:<40}{state:<12}" + (why if "--words" in sys.argv else ""))
    print(f"\n{len(REPORTS)} spoiled reports and {len(RETESTS)} histories, {wrong} surprises")
    sys.exit(1 if wrong or first else 0)


if __name__ == "__main__":
    main()
