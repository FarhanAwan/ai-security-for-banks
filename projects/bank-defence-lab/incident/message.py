"""The first message to a regulator: a template, and a checker that says no.

    py -X utf8 message.py --new 11            writes my_message.txt for night 11. It never overwrites yours
    py -X utf8 message.py --check 11          may it go out? Each fact is compared with the log of the night
    py -X utf8 message.py --clock 2026-12-11T02:53+05:00       which hour ends when? With the source of each rule

The checker sees form, times and some words. It does not understand the text: a wrong sentence with a right time gets through.
A person reads the message before it leaves. This program sends nothing.
"""
import argparse
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from report import load

HERE = os.path.dirname(os.path.abspath(__file__))
MINE = os.path.join(HERE, "my_message.txt")
SECTIONS = ["WRITTEN", "WRITTEN BY", "APPROVED BY", "KNOWN", "NOT KNOWN", "DONE", "NEXT MESSAGE", "CONTACT"]
KARACHI = timezone(timedelta(hours=5))

GUESS = r"\b(probabl[ey]|maybe|perhaps|possibl[ey]|potential(?:ly)?|presum\w+|apparent(?:ly)?|(?:un)?likely|in all likelihood|seem(?:s|ed|ingly)?|appears?|looks? like|looked like|looks? as if|might|may have|may be|could have|could be|must have|should be|we (?:think|believe|guess|expect|fear)|believed|assum\w+|suspect\w*|suspicion|supposed(?:ly)?|estimat\w+|roughly|around|about \d|approximately|almost certainly|we are (?:quite |fairly |almost )?sure)\b"
CAUSE = r"\b(because|caused by|due to|as a result of|hack(?:ers?|ed|ing)|attack(?:ers?|ed|s)?|intruders?|criminals?|insiders?|fraudsters?|thief|thieves|stole|stolen by|ransomware|responsible|guilty|to blame)\b"
ALL_CLEAR = r"\b(no (?:\w+ ){0,2}(?:data|money|customers?|systems?|accounts?|loss(?:es)?|damage|risk|danger)|nothing (?:was|is|has|left)|nobody (?:was|is|has)|under control|(?:is|are|was|were) (?:all |completely |fully )?safe|not (?:\w+ )?(?:affected|lost|stolen|leaked|copied)|unaffected|unharmed|is over|(?:is|was|are) (?:now |fully )?contained)\b"
PRIVATE = [
    (r"\bSB[ ._-]?(?:\d[ ._-]?){5}(?!\d)|\bSITA[ ._-]?\d{4}\b", "an account number"),
    (r"\bPK\d{2}[ .-]?[A-Z]{4}(?:[ .-]?\d){16}\b", "an IBAN"),
    (r"(?<![\d.:+-])(?:\d[ .-]?){13,19}(?![\d:])", "a long number, perhaps a card or an account"),
    (r"\b\d{5}-?\d{7}-?\d\b", "an identity card number"),
    (r"(?<!\d)(?:0|(?:\+|00)92[ -]?(?:\(0\))?)[ -]?3\d{2}(?:[ -]?\d){7}(?!\d)", "a mobile number"),
    (r"[\w.+-]+ ?(?:@|[(\[]at[)\]]) ?[\w-]+\.[\w.]+", "a mail address"),
    (r"\bctl_\w+\b|\b(?:Omar|Bilal|Hina)\b", "a person of the staff. Say what an account did, not who"),
]


def clean(text):
    """The same letters for the same look: full-width digits become normal ones, invisible characters and odd dashes go."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return re.sub("[\u2010-\u2015\u2212]", "-", text)


def moment(text):
    """A time with a date and a zone as a number. Returns (time, problem)."""
    t = text.strip()
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::\d{2})?\s*(Z|[+-]\d{2}:\d{2})?(.*)", t)
    if not m:
        return None, f"\"{t[:40]}\" is not a full time. Write 2026-12-11 02:53 +05:00"
    if not m[3]:
        return None, f"\"{t[:40]}\" has no time zone" + (". A name such as PKT or PST is not enough, write +05:00" if m[4].strip() else "")
    if m[4].strip():
        return None, f"\"{t[:40]}\" has something behind the time zone"
    try:
        return datetime.fromisoformat(f"{m[1]}T{m[2]}" + ("+00:00" if m[3] == "Z" else m[3])), None
    except ValueError:
        return None, f"\"{t}\" does not exist in the calendar or on the clock"


def read(text):
    """Sections of the file: name -> list of lines. Lines with # are comments."""
    out, now = {}, None
    for raw in clean(text).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        head = next((s for s in sorted(SECTIONS, key=len, reverse=True) if line.upper().startswith(s + ":")), None)
        if head:
            now = head
            out.setdefault(now, [])
            line = line[len(head) + 1:].strip()
        if line and now:
            out[now].append(line.removeprefix("- ").strip())
        elif line:
            out.setdefault("?", []).append(line)
    return out


def check(text, night):
    """A list of reasons why this must not go out. night: the rows of the game's log."""
    s, bad = read(text), []
    say = bad.append
    for name in SECTIONS:
        if not s.get(name):
            say(f"{name}: empty")
    if "?" in s:
        say(f"text before the first heading: \"{s['?'][0][:40]}\"")
    for name in ("WRITTEN", "WRITTEN BY", "APPROVED BY", "NEXT MESSAGE", "CONTACT"):
        if len(s.get(name, [])) > 1:
            say(f"{name}: only one line belongs here, not also \"{s[name][1][:40]}\"")
    for name in SECTIONS:
        if s.get(name) and not any(c.isalnum() for c in " ".join(s[name])):
            say(f"{name}: a dash or a question mark is no answer")
    for name, lines in s.items():
        for line in lines:
            if re.search(r"<[^>]*>|\.\.\.", line):
                say(f"{name}: a gap of the template is still open: \"{line[:50]}\"")
            for pat, what in PRIVATE:
                if re.search(pat, line, re.I) and not (name == "CONTACT" and "mobile" in what):
                    say(f"{name}: {what}")
                    break
            body = line.split("|")[-1]
            if name in ("KNOWN", "NOT KNOWN", "DONE") and re.search(r"(?<![\d:+-])\d{1,2}:\d{2}(?::\d{2})?(?![\d:])(?!\s*(?:Z\b|[+-]\d{2}:\d{2}))", body if name != "NOT KNOWN" else line):
                say(f"{name}: a time inside the sentence has no zone: \"{body[:50]}\"")
            if name in ("KNOWN", "DONE"):
                for pat, what in ((GUESS, "a guess in the list of facts"), (CAUSE, "a cause or a culprit in the list of facts"), (ALL_CLEAR, "an all-clear that nobody can know yet")):
                    if hit := re.search(pat, body, re.I):
                        say(f"{name}: {what} (\"{hit[0]}\"). Move it to NOT KNOWN, or write only what the line shows")
    written = None
    for name in ("WRITTEN", "NEXT MESSAGE"):
        for line in s.get(name, [])[:1]:
            at, problem = moment(line)
            if problem:
                say(f"{name}: {problem}")
            elif name == "WRITTEN":
                written = at
            elif written and at <= written:
                say("NEXT MESSAGE: this time is not after WRITTEN")
    who, ok = (re.sub(r"\W+|\bthe\b", "", " ".join(s.get(x, [])).lower()) for x in ("WRITTEN BY", "APPROVED BY"))      # a comma makes no second person
    if who and who == ok:
        say("APPROVED BY: the same person wrote and approved it (lesson 17)")
    if any(re.fullmatch(r"(nothing(?: else| more| at all)?|none|-|n/?a|no open questions|(?:we know |we know about )?everything(?: is known)?|all is known)\.?", x, re.I) for x in s.get("NOT KNOWN", [])):
        say("NOT KNOWN: in the first hour there is always something. Write it down")
    log = {("line", r["n"]): r["utc"] for r in night if r["type"] == "line"}
    log.update({("decision", i): r["works_from"] for i, r in enumerate((r for r in night if r["type"] == "decision"), 1)})
    for name in ("KNOWN", "DONE"):
        for line in s.get(name, []):
            parts = [x.strip() for x in line.split("|")]
            if len(parts) != 3 or not parts[2]:
                say(f"{name}: write \"time | line 3 | what it shows\", not \"{line[:50]}\"")
                continue
            at, problem = moment(parts[0])
            if problem:
                say(f"{name}: {problem}")
            src = re.fullmatch(r"(line|decision) (\d+)", parts[1], re.I)
            key = (src[1].lower(), int(src[2])) if src else None
            if key not in log:
                say(f"{name}: \"{parts[1][:30]}\" is not a line or a decision of this night. A fact without a source is a guess")
            elif at:
                real = datetime.strptime(log[key], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                if at != real.replace(second=0):
                    say(f"{name}: {parts[1]} was at {real.astimezone(KARACHI):%Y-%m-%d %H:%M} +05:00, not at {parts[0]}")
            if at and written and at > written:
                say(f"{name}: {parts[0]} is later than the message itself")
    return list(dict.fromkeys(bad))


def template(night):
    first = next(r for r in night if r["type"] == "line" and "ALARM" in r["text"])
    at = datetime.strptime(first["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(KARACHI)
    return f"""# First message to the regulator. Night {night[0]['night']}. Lines with # are not part of it.
WRITTEN: 2026-12-11 03:37 PKT
WRITTEN BY: <role, not name>
APPROVED BY: <role, another person>

KNOWN:
- {at:%Y-%m-%d %H:%M} +05:00 | line {first['n']} | An alarm reported failed sign-ins on five accounts from one computer.
- <time with zone> | line <number> | <what the line shows, nothing more>

NOT KNOWN:
- <what you would like to know>

DONE:
- <time from which it worked> | decision <number> | <what you did>

NEXT MESSAGE: <time with zone>
CONTACT: <role and a phone number that works without the bank's mail>
"""


def clock(text):
    at, problem = moment(text)
    if problem:
        raise SystemExit(problem)
    with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as f:
        rules = json.load(f)
    for r in sorted(rules, key=lambda r: r["hours"]):
        print(f"{(at + timedelta(hours=r['hours'])).astimezone(KARACHI):%Y-%m-%d %H:%M} +05:00  {r['who']}\n    {r['hours']} hour{'s' if r['hours'] > 1 else ''} after {r['starts']}: {r['what']}\n    source: {r['source']} (opened {r['opened']})" + (f"\n    open:   {r['open']}" if r["open"] else ""))
    print("\nThe clocks begin at different moments. Here all of them begin at the time that you gave. No legal advice.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new", type=int, metavar="NIGHT")
    ap.add_argument("--check", type=int, metavar="NIGHT")
    ap.add_argument("--file", default=MINE)
    ap.add_argument("--clock")
    a = ap.parse_args()
    if a.clock:
        return clock(a.clock)
    number = a.new if a.new is not None else a.check
    if number is None:
        ap.error("say --new, --check or --clock")
    path = os.path.join(HERE, "nights", f"night-{number}.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"Night {number} has not been played yet")
    night = load(path)
    if a.new is not None:
        try:
            with open(a.file, "x", encoding="utf-8", newline="\n") as f:
                f.write(template(night))
        except FileExistsError:
            raise SystemExit(f"{os.path.basename(a.file)} exists already. Rename or delete it first")
        print(f"written: {os.path.basename(a.file)}. Fill the gaps, then: py -X utf8 message.py --check {number}")
        return
    with open(a.file, encoding="utf-8-sig") as f:
        bad = check(f.read(), night)
    print("\n".join(f"NO  {b}" for b in bad) or "The form is right. Now a person reads it, and then it may go out.")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
