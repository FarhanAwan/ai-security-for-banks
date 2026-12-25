"""Lesson 29: is the page of governance complete, still valid, and the same as the program?

    py -X utf8 governance.py                       check it for today
    py -X utf8 governance.py --today 2027-07-01    check it for another day
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

MUST = ("Owner", "Purpose", "Not allowed", "Data that leaves the bank", "Calls a day", "Longest message", "Model", "Who may switch it off",
        "Who may switch it on again", "How to switch it off", "Tests", "Known gaps", "Accepted by", "Next review")


def read(path):
    """{question: answer} from the table of the page."""
    rows = re.findall(r"^\|([^|\n]+)\|([^|\n]*)\|\s*$", Path(path).read_text(encoding="utf-8"), re.M)
    return {q.strip(): a.strip() for q, a in rows if not set(q.strip()) <= set("-: ")}


def problems(path, gateway, today):
    """The first problem as text, or None."""
    page = read(path)
    for question in MUST:
        if page.get(question, "") in ("", "?", "TODO", "open"): return f'"{question}" has no answer'
    try:
        review = date.fromisoformat(page["Next review"])
    except ValueError:
        return "the review date is not a date"
    if review < today: return f"the review was due on {review}"
    if not (page["Calls a day"].isdecimal() and page["Longest message"].isdecimal()): return "calls a day and longest message must be numbers"
    if int(page["Calls a day"]) != gateway.CALLS_A_DAY: return f"the page says {page['Calls a day']} calls a day, the program {gateway.CALLS_A_DAY}"
    if int(page["Longest message"]) != gateway.MAX_LETTERS: return "the longest message differs between page and program"
    paper = {f.strip() for f in page["Data that leaves the bank"].split(",")}
    program = {f for fields in gateway.FIELDS.values() for f in fields}
    if paper != program: return f"fields on the page and in the program differ: {', '.join(sorted(paper ^ program))}"
    return None


if __name__ == "__main__":
    from attacks import HERE, load
    p = argparse.ArgumentParser()
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = p.parse_args()
    found = problems(HERE / "governance.md", load("gateway", "gateway"), a.today)
    print(f"RED: {found}" if found else f"ok on {a.today}: the page is complete, valid, and the same as the program")
    sys.exit(1 if found else 0)
