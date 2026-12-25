"""What you knew, what you decided, what it cost. Made only from the game's own log.

    py -X utf8 report.py 11                 the whole report. It tells you what the night really was
    py -X utf8 report.py 11 --decisions     only the decision log, without anything that nobody could know at that moment
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from stories import PRICES, WORDS

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(x) for x in f if x.strip()]
    if not rows or rows[0].get("type") != "start" or rows[-1].get("type") != "end":
        raise SystemExit("This log is not complete. Was the game stopped in the middle?")
    return rows


def local(utc, form="%H:%M"):
    at = datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return at.astimezone(timezone(timedelta(hours=5))).strftime(form)


def numbers(rows):
    return ", ".join(str(r["n"]) for r in rows) or "none"


def spoken(harm):
    return ", ".join(f"{WORDS[k]}: {v:,}" for k, v in harm.items()) or "nothing"


def decision_log(rows):
    """What a regulator may ask for. No truth, no kinds, no costs."""
    out = [f"# Decision log, night {rows[0]['night']}", "", "All times: Karachi, +05:00. Knew = the last line that had arrived.", "",
           "| No | Asked | Works from | Decision | Knew | Reason |", "|---|---|---|---|---|---|"]
    for i, d in enumerate((r for r in rows if r["type"] == "decision"), 1):
        why = "NOBODY DECIDED IN TIME" if d["nobody_decided"] else d["reason"] or "NO REASON WRITTEN"
        out.append(f"| {i} | {local(d['utc'], '%Y-%m-%d %H:%M')} | {local(d['works_from'])} | {d['text']} | line {d['knew_until_line']} | {why.replace('|', '/')} |")
    return "\n".join(out)


def report(rows):
    lines = [r for r in rows if r["type"] == "line"]
    end = rows[-1]
    out = [f"Night {rows[0]['night']}: {end['truth']}", ""]
    for i, d in enumerate((r for r in rows if r["type"] == "decision"), 1):
        seen = [r for r in lines if r["n"] <= d["knew_until_line"]]
        later = [r for r in lines if r["n"] > d["knew_until_line"] and r["kind"] == "sign"]
        signs, false = [r for r in seen if r["kind"] == "sign"], [r for r in seen if r["kind"] == "false_lead"]
        out.append(f"{i}. {local(d['utc'])}  {d['text']}")
        out.append("   your reason:     " + ("nobody decided in time" if d["nobody_decided"] else d["reason"] or "none written"))
        out.append(f"   you had seen:    {len(seen)} lines. Real signs: {numbers(signs)}. False leads: {numbers(false)}")
        if d["think"] + d["waited_for_a_yes"] > 1:
            out.append(f"   it worked from:  {local(d['works_from'])} ({d['think']} min to decide, {d['waited_for_a_yes']} min waiting for a yes)")
        if d["harm"]:
            out.append(f"   it cost:         {spoken(d['harm'])}" + (f" ({', '.join(d['evidence_lost'])})" if d["evidence_lost"] else ""))
        out.append(f"   next real sign:  " + (f"line {later[0]['n']} at {local(later[0]['utc'])}: {later[0]['text'][:80]}" if later else "none came any more"))
    out += ["", "What the hour cost"]
    total = 0
    for k, v in end["harm"].items():
        out.append(f"   {WORDS[k]:<46}{v:>10,}")
        total += PRICES[k] * v
    out.append(f"   {'together, with the example prices (thousand)':<46}{total:>10,}")
    out += ["", "Lines that never came, because of a decision of yours"]
    for x in end["never_came"]:
        at = (datetime(2026, 12, 11, 2, 50) + timedelta(minutes=x["minute"])).strftime("%H:%M")
        out.append(f"   {at}  {x['text'][:84]}" + (f"   [{spoken(x['harm'])}]" if x["harm"] else ""))
    if not end["never_came"]:
        out.append("   none")
    return "\n".join(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or not args[0].isdigit():
        raise SystemExit(__doc__)
    path = os.path.join(HERE, "nights", f"night-{args[0]}.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"Night {args[0]} has not been played yet:  py -X utf8 game.py --night {args[0]}")
    rows = load(path)
    print(decision_log(rows) if "--decisions" in sys.argv else report(rows))


if __name__ == "__main__":
    main()
