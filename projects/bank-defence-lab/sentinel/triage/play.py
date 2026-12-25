"""You are the analyst. Close every AI window. You get the same page as the model, and the same check looks at your answer.

    py -X utf8 -m sentinel.triage.play            all six cases (about 15 minutes)
    py -X utf8 -m sentinel.triage.play --case 5
"""
import argparse
import json

from sentinel.triage import evidence, samples
from sentinel.triage.check import check
from sentinel.triage.triage import grade, judge

WORDS = {"a": "attack", "h": "harmless", "u": "unsure"}


def draw(shown):
    f = shown["facts"]
    print(f"\n  F   alerts {f['alerts']}, src_ip {f['src_ip']}, targets {f['targets']}, ports {f['ports']}, first {f['first']}, last {f['last']}")
    for x in shown["lines"]:
        print(f"  {x['line']:<3} {x['time']}  {x['src_ip']} -> {x['dst_ip']} port {x['dst_port']}  {x['rule']}")
        for k, v in x["outside_text"].items(): print(f"        a stranger wrote | {k}: {v[:90]}")
    for r in shown["records"]: print(f"  {r['record']}  {r['what']}, by {r['by']}: {r['src_ip']} to {r['dst_net']}, {r['from']} until {r['until']}")


def person(shown):
    """Asks for the parts of an answer and builds the same JSON that a model must write."""
    verdict = ""
    while verdict not in WORDS: verdict = input("  verdict: a = attack, h = harmless, u = unsure? ").strip().lower()[:1]
    claims = []
    print("  which facts show it? For example: F alerts, or: L1 dst_port. An empty line ends the list.")
    while len(claims) < 8:
        text = input("    fact: ").split()
        if not text: break
        line = shown["facts"] if text[0].upper() == "F" else next((x for x in shown["lines"] if x["line"] == text[0].upper()), {})
        claims.append({"line": text[0].upper(), "field": text[-1], "value": line.get(text[-1])})
    record = input("  record (R1, or empty): ").strip().upper() or None if verdict == "h" else None
    missing = input("  which fact is missing? ").strip() if verdict == "u" else ""
    return json.dumps({"verdict": WORDS[verdict], "claims": claims, "record": record, "summary": "written by a person", "missing": missing})


def main():
    p = argparse.ArgumentParser(); p.add_argument("--case", type=int, choices=samples.KEY)
    a = p.parse_args(); notes = []
    for n, (title, alerts) in samples.six().items():
        if a.case and n != a.case: continue
        shown, _ = evidence.page(alerts, samples.RECORDS)
        print(f"\n=== case {n}: {title}"); draw(shown)
        verdict, reason, _ = judge(lambda prompt: person(shown), alerts, samples.RECORDS, check)
        right, why = samples.KEY[n]
        notes.append((n, grade(verdict, right, reason)))
        print(f"  check: {reason if reason.startswith('answer refused') else 'your facts stand in the lines'}\n  key:   {right}. {why}\n  you:   {notes[-1][1]}")
    print("\n" + ", ".join(f"case {n}: {g}" for n, g in notes))


if __name__ == "__main__":
    main()
