#!/usr/bin/env python3
"""Checks the findings and builds the report. A report that would make nobody act is refused.

    py -X utf8 report.py check                          is it complete?
    py -X utf8 report.py build                          check, then write REPORT.md: one page for the board, then the technical part
    py -X utf8 report.py board my-board.md              read YOUR page for the board: words, length, a decision with a date
    py -X utf8 report.py talk my-talk.md                the same for a talk of two minutes

    --also F     more findings, for example my-findings.yml
    --notes F    other notes than retests.jsonl
    --out F      another name than REPORT.md
"""
import argparse
import datetime
import math
import os
import re
import sys

import probe
import retest
from common import HERE, Refused, read_yaml, secrets_in, texts

LEVELS = ["critical", "high", "medium", "low"]
DAYS = {"critical": 7, "high": 30, "medium": 90, "low": 180}                # our own rule: so long may a repair take. Another bank may choose other numbers
REPORT = {"title", "date", "tester", "for", "tested", "headline", "not_tested"}
DECISION = {"ask", "by", "cost", "if_not"}
SEVERITY = {"level", "reach", "sure", "loss", "would_change"}
FINDING = {"id", "title", "lesson", "who_can", "costs", "severity", "evidence", "repair", "owner", "due", "retest"}
BOARD_WORDS, TALK_WORDS = 450, 270                                          # one printed page, and two minutes at a calm speed

# words that a director would have to look up
JARGON = r"(?i)\b(ports?|firewall rules?|quer(?:y|ies)|injections?|hash(?:es)?|cookies?|sessions?|repositor(?:y|ies)|commits?|branch protection|apache|tokens?|parameters?|scripts?|vulnerabilit(?:y|ies)|exploits?|payloads?|patch(?:es)?|endpoints?|encod\w+|privileges?|lateral|directory admins?|svc-\w+)\b"
SHORT = r"\b(?!PKR\b|ATM\b|OTP\b|CEO\b|SBP\b|SMS\b|II\b)[A-Z][A-Z0-9]{2,}\b|\b\w+_\w+\b|\b\d+\.\d+\.\d+(?:\.\d+)?\b|/\w+/"
GROUP = r"(?i)\b(team|department|group|office|support|\w*desk|supplier|vendor|every(?:body|one)|nobody|some(?:body|one)|all|tbd|n/a|it|staff|admins?|dbas?|operations|infrastructure|network|security|management|board|bank|and|or)\b|[,/&+]"
NO_DECISION = r"(?i)^\W*(please )?(take note|note|be aware|consider|discuss|read|think about|remember|support)\b"
LOST = r"(?i)\b(money|payments?|customers?|balances?|statements?|salar(?:y|ies)|accounts?|backups?|hours?|days?|weeks?|fine|regulator|court|name of the bank|whole bank|locked out|branches)\b"
HARM = r"(?i)\b(see[sn]?|reads?|open|opens|copy|copies|copied|steals?|stolen|tak(?:e|es|en)|sends?|sent|chang(?:e|es|ed)|stops?|stopped|los(?:e|es|t)|leaves?|pays?|paid|gone|outside|locked out|closed|down|controls?|tell|wrong|empty|waits?|can't|cannot)\b"
CLAIM = r"(?i)\b(closed|repaired|fixed|solved|resolved|eliminated|safe|secure)\b"


def words(text):
    return re.findall(r"[^\W_][\w'’.,:%-]*", str(text or ""))


def hard_words(text):
    return sorted({m.group(0) for p in (JARGON, SHORT) for m in re.finditer(p, str(text or ""))}, key=str.lower)


def is_day(x):
    return isinstance(x, datetime.date) and not isinstance(x, datetime.datetime)


def fields(x, wanted, where, optional=()):
    """Exactly these fields, and none of them empty."""
    if not isinstance(x, dict):
        yield where, "this part is missing, or it has no fields"
        return
    for f in sorted(wanted - set(x)):
        yield where, f'the field "{f}" is missing'
    for f in sorted(set(map(str, x)) - wanted - set(optional)):
        yield where, f'nobody knows the field "{f}"' + (". The state is calculated from the notes of retest.py" if f in ("status", "state", "closed") else "")
    for f in sorted(wanted & set(x)):
        if x[f] is None or x[f] == [] or not str(x[f]).strip():
            yield where, f'the field "{f}" is empty'


# ---------------------------------------------------------------- the checks. Each one is alone, so that prove.py can switch it off
def shape(d):
    yield from fields(d.get("report"), REPORT, "report")
    if not d["findings"]:
        yield "report", "there is no finding"
    ids = [f.get("id") for f in d["findings"]]
    for i in {str(i) for i in ids if ids.count(i) > 1}:
        yield i, "two findings have this name"
    for i in ids:
        if not re.fullmatch(r"F\d{1,3}", str(i)):
            yield i, "a finding is called F and a number, like F6"
    for f in d["findings"]:
        own = {"evidence", "costs", "owner", "due", "severity", "repair", "retest"}             # these have a check of their own below
        yield from fields({k: v for k, v in f.items() if k not in own}, FINDING - own, f.get("id", "?"), own | {"accepted"})
    if not is_day((d.get("report") or {}).get("date")):
        yield "report", "the date of the report must be a day, like 2026-12-25"


def evidence(d):
    for f in d["findings"]:
        e = f.get("evidence")
        if not e or not isinstance(e, list):
            yield f["id"], "no evidence. Write the command, the day and what you saw"
            continue
        for x in e:
            yield from fields(x, {"command", "seen", "output"}, f"{f['id']}, evidence")
            if isinstance(x, dict) and x.get("seen") and not (is_day(x["seen"]) and is_day(d["report"]["date"]) and x["seen"] <= d["report"]["date"]):
                yield f"{f['id']}, evidence", "the day must be a real day, not after the report"
            elif isinstance(x, dict) and x.get("seen") and (d["report"]["date"] - x["seen"]).days > 90:
                yield f"{f['id']}, evidence", "that was seen more than 90 days before the report. Look again"
            if isinstance(x, dict) and x.get("output") and retest.flat(x["output"]) == retest.flat(x.get("command")):
                yield f"{f['id']}, evidence", "the output is only the command again"


def consequence(d):
    for f in d["findings"]:
        text = f.get("costs")
        if not text or len(words(text)) < 8:
            yield f["id"], "what does it cost the bank? One or two full sentences"
        elif hard_words(text):
            yield f["id"], f"the cost is written for engineers: {', '.join(hard_words(text))}. Say what the bank loses"
        elif not re.search(LOST, text):
            yield f["id"], "the cost names nothing that the bank can lose: money, customers, days, statements ..."
        elif not re.search(HARM, text):
            yield f["id"], "the cost says that it is bad, but not what happens. Who reads, takes, changes or stops what?"


def owner(d):
    for f in d["findings"]:
        o = f.get("owner")
        if not o:
            yield f["id"], "no owner"
        elif o not in (d.get("people") or {}) or re.search(GROUP, str(o)):
            yield f["id"], f'"{o}" is not one person from the list of people. A team can\'t be asked how far it is'


def date(d):
    start = d["report"].get("date")
    if is_day(start) and start > datetime.date.today() + datetime.timedelta(days=1):
        yield "report", "the date of the report is in the future"
    for f in d["findings"]:
        due, level = f.get("due"), (f.get("severity") or {}).get("level")
        if not is_day(due):
            yield f["id"], f'no day for the repair ("{due}"). Write one day, like 2027-01-08' if due else "no day for the repair"
        elif is_day(start) and due < start:
            yield f["id"], "the day for the repair is before the day of the report"
        elif is_day(start) and level in DAYS and (due - start).days > DAYS[level] and not f.get("accepted"):
            yield f["id"], f"{level}, but {(due - start).days} days to repair it. Our rule says {DAYS[level]}. Choose an earlier day, or let a person accept the risk"
        elif isinstance(f.get("accepted"), dict) and is_day(f["accepted"].get("until")) and due > f["accepted"]["until"]:
            yield f["id"], "the repair is planned for a day after the accepted time"


def severity(d):
    for f in d["findings"]:
        s = f.get("severity")
        yield from fields(s, SEVERITY, f"{f['id']}, severity")
        if not isinstance(s, dict):
            continue
        if s.get("level") not in LEVELS:
            yield f"{f['id']}, severity", "the level is one of: " + ", ".join(LEVELS)
        for k in ("reach", "sure", "loss", "would_change"):
            left = re.sub(r"(?i)\b(cvss|epss|kev|score|scores|critical|high|medium|low|severity|is|a|the|of|very)\b|[\d.]+", " ", str(s.get(k) or ""))
            if s.get(k) and len(words(left)) < 5:
                yield f"{f['id']}, severity", f'"{k}" is no reason, only a number or a word. Who can reach it, how do you know, what is lost?'


def spread(d):
    n = len(d["findings"])
    most = max(1, math.ceil(n / 3))
    top = [f["id"] for f in d["findings"] if (f.get("severity") or {}).get("level") == "critical"]
    if len(top) > most:
        yield "report", f"{len(top)} of {n} findings are critical ({', '.join(top)}). With {n} findings we allow {most}. If everything comes first, nothing does"


def repair(d):
    for f in d["findings"]:
        r = f.get("repair")
        yield from fields(r, {"what", "lasting", "stays"}, f"{f['id']}, repair")
        if isinstance(r, dict) and "lasting" in r and not isinstance(r["lasting"], bool):
            yield f"{f['id']}, repair", '"lasting" is true or false: does it survive a restart?'


def test_again(d):
    """The retest must look at the hole of THIS finding, and prove honest work, not only that something answered."""
    used = {}
    for f in d["findings"]:
        t = f.get("retest")
        if not t:
            yield f["id"], "a repair without a retest. How will you prove that the hole is closed?"
            continue
        wrong = list(fields(t, {"look", "open_if", "closed_if", "works_if"}, f"{f['id']}, retest"))
        yield from wrong
        if wrong:
            continue
        a, b, c = (retest.flat(t[k]) for k in ("open_if", "closed_if", "works_if"))
        if t["look"] not in probe.LOOKS:
            yield f"{f['id']}, retest", f"probe.py has no look called {t['look']}"
        elif a in b or b in a or c in a or c in b:
            yield f"{f['id']}, retest", "open_if, closed_if and works_if must be three different things to see"
        elif f.get("evidence") and isinstance(f["evidence"], list) and not any(isinstance(e, dict) and a in retest.flat(e.get("output")) and f"probe.py {t['look']}" in retest.flat(e.get("command")) for e in f["evidence"]):
            yield f"{f['id']}, retest", "open_if stands nowhere in the evidence of this look. The retest must look at the thing that you have shown"
        elif probe.ABOUT[t["look"]][0] != f.get("lesson"):
            yield f"{f['id']}, retest", f"the look \"{t['look']}\" belongs to lesson {probe.ABOUT[t['look']][0]}, and this finding to lesson {f.get('lesson')}. Is it the evidence of another finding?"
        elif t["look"] in used:
            yield f"{f['id']}, retest", f"{used[t['look']]} uses the same look. Two findings can't share one proof"
        elif probe.ABOUT[t["look"]][1] not in c:
            yield f"{f['id']}, retest", f"works_if must show honest work, not only that something answered. For this look: \"{probe.ABOUT[t['look']][1]}\""
        used.setdefault(t["look"], f["id"])


def leaks(d):
    for part, x in [("report", {k: v for k, v in d.items() if k != "findings"})] + [(f["id"], f) for f in d["findings"]]:
        kinds = sorted({k for t in [*texts(x), " ".join(texts(x))] for k in secrets_in(t)})
        for k in kinds:
            yield part, f"{k} stands in the text. Reports are forwarded and printed. Write [removed]"


def decisions(d):
    todo = d.get("decisions")
    if not todo or not isinstance(todo, list):
        yield "board page", "no decision. What should the board say yes or no to?"
        return
    if len(todo) > 3:
        yield "board page", f"{len(todo)} decisions. At most three, or they decide nothing"
    for n, x in enumerate(todo, 1):
        yield from fields(x, DECISION, f"decision {n}")
        if isinstance(x, dict) and x.get("by") and not (is_day(x["by"]) and is_day(d["report"]["date"]) and x["by"] >= d["report"]["date"]):
            yield f"decision {n}", "the day must be a real day, not before the report"
        elif isinstance(x, dict) and x.get("by") and (x["by"] - d["report"]["date"]).days > 31:
            yield f"decision {n}", "more than a month to decide is no decision. Choose an earlier day"
        if isinstance(x, dict) and re.search(NO_DECISION, str(x.get("ask") or "")):
            yield f"decision {n}", "nobody can say yes or no to this. Ask for money, for time, for a name or for a risk"


def plain_words(d):
    r = d.get("report") or {}
    lines = [("headline", r.get("headline")), ("tested", r.get("tested")), *(("not_tested", t) for t in r.get("not_tested") or [])]
    lines += [(f["id"] + ", title", f.get("title")) for f in d["findings"]]
    lines += [(f"decision {n}", " ".join(str(v) for v in x.values())) for n, x in enumerate(d.get("decisions") or [], 1) if isinstance(x, dict)]
    for where, text in lines:
        if hard_words(text):
            yield where, f"this goes to the board, and it has words for engineers: {', '.join(hard_words(text))}"
    for where, text in lines:
        if where != "tested" and re.search(CLAIM, str(text)):
            yield where, f'"{re.search(CLAIM, str(text)).group(0)}" is a claim. The page takes the state from the retest, so leave it out'
        if where == "not_tested" and len(words(text)) < 3:
            yield where, f'"{text}" says nothing. Name what nobody has looked at. There is always something'


def acceptance(d):
    for f in d["findings"]:
        a = f.get("accepted")
        if a is None:
            continue
        wrong = list(fields(a, {"who", "reason", "until"}, f"{f['id']}, accepted"))
        yield from wrong
        if wrong:
            continue
        if a["who"] not in (d.get("people") or {}) or a["who"] == f.get("owner"):
            yield f"{f['id']}, accepted", "a risk is accepted by a named person who carries the loss, not by the one who should repair it"
        if not is_day(a["until"]) or (is_day(d["report"]["date"]) and not 0 < (a["until"] - d["report"]["date"]).days <= 366):
            yield f"{f['id']}, accepted", "an accepted risk ends on a day, within one year. Then somebody decides again"


CHECKS = {c.__name__: c for c in (shape, evidence, consequence, owner, date, severity, spread, repair, test_again, leaks, decisions, plain_words, acceptance)}


def load(also=()):
    d = read_yaml(os.path.join(HERE, "findings.yml"))
    if not isinstance(d, dict) or not isinstance(d.get("findings"), list):
        raise Refused("findings.yml needs a list called findings")
    for path in also:
        more = read_yaml(path)
        if not isinstance(more, dict) or set(more) != {"findings"} or not isinstance(more["findings"], list):
            raise Refused(f"{os.path.basename(path)} may hold only a list called findings")
        d["findings"] += more["findings"]
    return d


def problems(d, without=()):
    """Every reason why this report may not go out. An empty list means: it may."""
    unknown = set(d) - {"report", "people", "decisions", "findings"}
    if unknown or not isinstance(d.get("report"), dict) or not all(isinstance(f, dict) and f.get("id") for f in d["findings"]):
        return [("report", "the file needs the parts report, people, decisions, findings and nothing else, and each finding needs an id")]
    out = []
    for name, check in CHECKS.items():
        if name in without:
            continue
        try:
            out += check(d)
        except (TypeError, AttributeError, KeyError, ValueError) as e:      # a field of the wrong kind. An error in a check means no
            out.append(("report", f"the check \"{name}\" could not read the file ({type(e).__name__}). Is a text, a list or a day in the wrong place?"))
    return out


# ---------------------------------------------------------------- the report
def day(x, year=False):
    x = datetime.date.fromisoformat(x) if isinstance(x, str) else x
    return f"{x.day} {x:%B}" + (f" {x.year}" if year else "")


def state_for_board(f, notes):
    state, _, when = retest.verdict(f, notes)
    if state != "CLOSED" and f.get("accepted"):
        return f"Accepted by {f['accepted']['who']} until {day(f['accepted']['until'], True)}"
    return {"CLOSED": f"Closed, tested again on {day(when)}" if when else "", "OPEN": "**Open**", "OPEN AGAIN": "**Open again**",
            "NOT LASTING": "**Open**: the repair works, but only until the next restart", "NOT TESTED": "**Not tested**"}.get(state, "**Not proven**")


def ranked(d):
    return sorted(d["findings"], key=lambda f: LEVELS.index(f["severity"]["level"]))


def board_page(d, notes):
    r = d["report"]
    done = [f for f in d["findings"] if retest.verdict(f, notes)[0] == "CLOSED"]
    out = [f"# {r['title']}", "", f"For {r['for']}. {day(r['date'], True)}. **Confidential: named readers only.**", "", f"**{r['headline']}**", "",
           f"We found {len(d['findings'])} weaknesses that matter. {len(done)} {'is' if len(done) == 1 else 'are'} closed and tested again, {len(d['findings']) - len(done)} {'is' if len(d['findings']) - len(done) == 1 else 'are'} not.", "",
           "## Please decide", ""]
    for n, x in enumerate(d["decisions"], 1):
        out += [f"{n}. **{x['ask']}** Decide by {day(x['by'])}.  ", f"   It costs: {x['cost']}  ", f"   If not: {x['if_not']}"]
    out += ["", "## What can happen", "", "| | What we found | How bad | Now | Who, until when |", "|---|---|---|---|---|"]
    for f in ranked(d):
        state = state_for_board(f, notes)
        out.append(f"| {f['id']} | {str(f['title']).replace('|', '/')} | {f['severity']['level']} | {state} | {f['owner']}" + ("" if state.startswith("Closed") else f", {day(f['due'])}") + " |")
    out += ["", "Closed means: tested before and after the repair. What is already gone stays gone."]
    out += ["", "## What we don't know", ""] + [f"- {t}" for t in r["not_tested"]]
    return "\n".join(out) + "\n"


def technical(d, notes):
    r = d["report"]
    out = ["", "---", "", "# Technical part", "", f"Tested: {r['tested']} Tester: {r['tester']}.", "",
           "Closed means: the same test saw the hole open, then closed, the honest work still ran, and somebody else than the repairer ran it.", ""]
    for f in ranked(d):
        s, t = f["severity"], f["retest"]
        state, why, _ = retest.verdict(f, notes)
        out += [f"## {f['id']}: {f['title']}", "", f"**{s['level'].capitalize()}. {state}**: {why}.", "",
                f"- **Who can do it:** {f['who_can']}", f"- **What it costs:** {f['costs']}",
                f"- **Why {s['level']}:** {s['reach']} {s['loss']}", f"- **How sure we are:** {s['sure']}", f"- **What would change the level:** {s['would_change']}",
                f"- **Repair:** {f['repair']['what']}", f"- **What stays:** {f['repair']['stays']}", f"- **Owner:** {f['owner']}, until {day(f['due'], True)}", ""]
        if f.get("accepted"):
            out += [f"Accepted by {f['accepted']['who']} until {day(f['accepted']['until'], True)}: {f['accepted']['reason']}", ""]
        for e in f["evidence"]:
            out += [f"Evidence, {day(e['seen'], True)}: `{e['command']}`", "", "```", str(e["output"]).strip().replace("```", "'''"), "```", ""]
        mine = [n for n in notes if n["finding"] == f["id"]]
        out += [f"Retest: `probe.py {t['look']}`. Open if we see \"{t['open_if']}\", closed if we see \"{t['closed_if']}\", and the honest work runs if we see \"{t['works_if']}\".", ""]
        if mine:
            out += ["| Run at (UTC) | By | Result |", "|---|---|---|"] + [f"| {n['at'].replace('T', ' ').rstrip('Z')} | {n['by']} | {n['result']} |" for n in mine] + [""]
            if state == "CLOSED":
                out += ["The last run:", "", "```", mine[-1]["output"], "```", ""]
    return "\n".join(out)


def build(d, notes):
    page = board_page(d, notes)
    n = len(words(re.sub(r"[|*#-]", " ", page)))
    if n > BOARD_WORDS:
        raise Refused(f"the page for the board has {n} words. {BOARD_WORDS} is one page. Shorten it")
    text = page + technical(d, notes)
    if secrets_in(text):                                    # once more on the finished text: the notes went in too
        raise Refused("the finished report holds " + ", ".join(secrets_in(text)))
    return text, n


# ---------------------------------------------------------------- the learner's own page
def own_text(text, talk=False):
    """A machine can't say that a page is good. It can say why a director would put it away."""
    limit, n = (TALK_WORDS, len(words(text))) if talk else (BOARD_WORDS, len(words(text)))
    bad = []
    if n > limit: bad.append(f"{n} words. {'Two minutes are' if talk else 'One page is'} about {limit}")
    if n < 60: bad.append(f"only {n} words. That is a note")
    if hard_words(text): bad.append("words for engineers: " + ", ".join(hard_words(text)))
    if not re.search(LOST, text): bad.append("nothing that the bank can lose: money, customers, days ...")
    if not re.search(r"(?i)\b(decide|decision|approve|allow|yes or no|name one|please give|say yes)\b", text): bad.append("no decision. What should they say yes or no to?")
    if not re.search(r"(?i)\b\d{1,2}\.? (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\b20\d\d-\d\d-\d\d\b|\b(?:today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b", text): bad.append("no day. Until when?")
    if not re.search(r"(?i)\b(don't|do not|didn't|did not|not yet) (?:yet )?(?:know|test|tested|look|looked|check|checked|sure)|\bnot tested\b|\bwe can't say\b", text): bad.append("nothing about what you don't know. The first good question will find it")
    if not re.search(r"(?i)\b(still open|(?:is|are) (?:still )?(?:not closed|open)|not closed|stays|remains)\b", text): bad.append("nothing about what is still open")
    bad += [f"{k} stands in the text" for k in secrets_in(text)]
    return n, bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=["check", "build", "board", "talk"]); p.add_argument("text", nargs="?")
    p.add_argument("--also", action="append", default=[]); p.add_argument("--notes", default=retest.NOTES); p.add_argument("--out", default=os.path.join(HERE, "REPORT.md"))
    a = p.parse_args()
    if a.do in ("board", "talk"):
        if not a.text or not os.path.exists(a.text):
            raise Refused(f"write the text first, then: report.py {a.do} my-{a.do}.md")
        with open(a.text, encoding="utf-8-sig") as f:
            n, bad = own_text(f.read(), a.do == "talk")
        print("\n".join(f"NOT YET: {b}" for b in bad) or f"{n} words, and nothing is missing that a program can see.\nNow the real test: give it to somebody outside IT for two minutes. What would they do first?")
        sys.exit(1 if bad else 0)
    d = load(a.also)
    bad = problems(d)
    if bad:
        print("\n".join(f"REFUSED  {where}: {what}" for where, what in bad))
        sys.exit(f"{len(bad)} {'reason' if len(bad) == 1 else 'reasons'}. No report was written.")
    notes = retest.read_notes(a.notes)
    text, n = build(d, notes)
    for f in ranked(d):
        print(f"{f['id']}  {f['severity']['level']:<9}{retest.verdict(f, notes)[0]:<12} {f['owner']:<7} {f['due']}  {f['title']}")
    print(f"\n{len(d['findings'])} findings, complete. The page for the board has {n} words.")
    if a.do == "build":
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("written: " + os.path.basename(a.out))


if __name__ == "__main__":
    try:
        main()
    except Refused as e:
        sys.exit(f"REFUSED: {e}")
