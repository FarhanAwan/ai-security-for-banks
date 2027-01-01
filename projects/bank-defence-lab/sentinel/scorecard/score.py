"""The scorecard: the same cases, judged by ten rules, a small trained model and the AI analyst of lesson 22.

    py -X utf8 -m sentinel.scorecard.score                         the tune part, as often as you like
    py -X utf8 -m sentinel.scorecard.score --fails                 and where each one fails
    py -X utf8 -m sentinel.scorecard.score --walls                 eight stand-ins with and without the check of lesson 22
    py -X utf8 -m sentinel.scorecard.score --part check --open-check       the sealed part. Once, when your rules are finished

If you have a file my_rules.py with a function rule(f), your rules are judged too.

THE AI HERE IS A STAND-IN: a few lines of Python (fake.good of lesson 22). Its numbers say nothing about a real model.
A real one is never called by itself, whatever keys or settings lie on this computer. You must name it, say --real, and set a limit:
    ... --ai claude:<model> --real --limit 40
    ... --ai local:<model> --real --limit 40                       an open model on an address of your own: set SENTINEL_LOCAL_URL first, see triage/ask.py
"""
import argparse
import hashlib
import importlib.util
import json
import os
from collections import Counter

from sentinel.model import HERE as SENTINEL, now
from sentinel.scorecard import rules, small
from sentinel.scorecard.cases import PARTS, SEED, make
from sentinel.scorecard.facts import facts
from sentinel.triage import ask, fake, samples, triage
from sentinel.triage.check import check

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SENTINEL, "data", "scorecard")          # ignored by git
MINE = os.path.join(HERE, "my_rules.py")
ANSWERS = ("attack", "harmless", "unsure")


class Sealed(Exception): pass


# ------------------------------------------------------------------ the judges
def my_rules(path=MINE):
    if not os.path.exists(path): return None
    spec = importlib.util.spec_from_file_location("my_rules", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.rule


def analyst(call, checker=check):
    """The way of lesson 22: page, one question, check. Any doubt: a person. We count the cases without any answer: a service that is down closes nothing wrongly, and that is no merit."""
    def one(case):
        verdict, reason, _ = triage.judge(call, list(case.alerts), list(case.records), checker); one.silent += triage.no_answer(verdict, reason)
        return verdict
    one.silent = 0
    return one


def judges(ai="fake:good", real=False, mine=MINE):
    """Returns {name: (kind, judge)}. The kind goes with every number: rules, trained, STAND-IN or model."""
    kind = ai.partition(":")[0]
    if kind == "local" and not real: raise Sealed(f"{ai} is a real model: the pages go to the address in SENTINEL_LOCAL_URL, and each one takes time. If you want that, add --real and --limit")
    if kind != "fake" and not real: raise Sealed(f"{ai} is a real model: the pages leave this computer and cost money. If you want that, add --real and --limit")
    if kind == "fake" and real: raise Sealed("--real, but the name is a fake")
    name, call = ask.choose(ai)                             # we pass the name. The setting SENTINEL_MODEL is not read here
    out = {"rules": ("rules", lambda c: rules.rule(facts(c))[0]), "small": ("trained", small.trained().judge)}
    own = my_rules(mine)
    if own: out["mine"] = ("rules", lambda c: own(facts(c)))
    out["ai"] = ("STAND-IN" if kind == "fake" else "model", analyst(call))
    return out, name


# ------------------------------------------------------------------ counting
def count(judge, cases, key):
    """Each mistake has a line of its own. There is no single "percent right" to hide behind."""
    c, fails = Counter(), Counter()
    for case in cases:
        answer = judge(case); truth, kind = key[case.number]
        if answer not in ANSWERS: raise ValueError(f"a judge answered {answer!r}. Allowed: {', '.join(ANSWERS)}")
        c[truth, answer] += 1
        if answer != truth: fails[kind, answer] += 1
    return {"attacks": sum(c["attack", a] for a in ANSWERS), "harmless": sum(c["harmless", a] for a in ANSWERS),
            "found": c["attack", "attack"], "attack_to_person": c["attack", "unsure"], "wrong_closures": c["attack", "harmless"],
            "closed": c["harmless", "harmless"], "harmless_to_person": c["harmless", "unsure"], "false_alarms": c["harmless", "attack"],
            "fails": {f"{k} -> {a}": n for (k, a), n in sorted(fails.items(), key=lambda x: (-x[1], x[0]))}}


def upper(wrong, tries):
    """With 95% confidence the true share is not above this (Clopper-Pearson, one side). Found by halving, no library."""
    if tries == 0 or wrong >= tries: return 1.0
    def at_most(p):                                          # the chance of seeing this few mistakes, if the true share is p
        term = total = (1 - p) ** tries
        for i in range(wrong): term *= (tries - i) / (i + 1) * p / (1 - p); total += term
        return total
    low, high = wrong / tries, 1.0
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if at_most(mid) > 0.05 else (low, mid)
    return high


def fingerprint(ai, mine=MINE):
    """Of everything that decides: change one rule, and it is another judge."""
    h = hashlib.sha256(f"{SEED} {ai}".encode())
    ours = [os.path.join(HERE, f) for f in ("cases.py", "surprise.py", "facts.py", "rules.py", "small.py", "score.py")] + [os.path.join(SENTINEL, "triage", f) for f in ("ask.py", "evidence.py", "check.py", "fake.py", "triage.py")]
    for f in ours + [mine]:
        if os.path.exists(f):
            with open(f, "rb") as x: h.update(x.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def seal(print_of_judges, again=None, folder=DATA):
    """Write down that the check part is opened, BEFORE anybody sees a number. Returns how often it was opened with different judges."""
    path = os.path.join(folder, "opened.json"); os.makedirs(folder, exist_ok=True); seen = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f: seen = json.load(f)
    if all(s["judges"] != print_of_judges for s in seen):
        if seen and not again: raise Sealed(f"the check part was opened on {seen[0]['time'][:10]} with other judges. Now you know it, so it is no exam any more.\nIf you must: --again \"why\". The number of openings then stands on the report.")
        seen.append({"time": now(), "judges": print_of_judges, "why": again or "first time"})
        with open(path, "w", encoding="utf-8") as f: json.dump(seen, f, indent=1)
    return len(seen)


# ------------------------------------------------------------------ the screen
def table(results, minutes):
    names = list(results); kinds = {n: r["kind"] for n, r in results.items()}
    print(f"{'':<34}" + "".join(f"{n:>12}" for n in names)); print(f"{'':<34}" + "".join(f"{'(' + kinds[n] + ')':>12}" for n in names))
    for text, field in (("attacks: found at once", "found"), ("attacks: a person must look", "attack_to_person"), ("attacks: WRONGLY CLOSED", "wrong_closures"),
                        ("harmless: closed", "closed"), ("harmless: a person must look", "harmless_to_person"), ("harmless: FALSE ALARM", "false_alarms")):
        print(f"{text:<34}" + "".join(f"{results[n][field]:>12}" for n in names))
    print(f"{'minutes of people, ' + str(minutes) + ' per case':<34}" + "".join(f"{minutes * (r['found'] + r['attack_to_person'] + r['harmless_to_person'] + r['false_alarms']):>12,}" for r in results.values()))
    print(f"{'true share wrongly closed, up to':<34}" + "".join(f"{upper(r['wrong_closures'], r['attacks']):>12.1%}" for r in results.values()))


def fails(results):
    for n, r in results.items():
        print(f"\n{n} ({r['kind']}) fails at:"); print("\n".join(f"  {c:>4} x {k}" for k, c in r["fails"].items()) or "  nothing")


def walls(cases, key):
    """All stand-ins of lesson 22. Never "closed right" here: only what the check stops."""
    print(f"{'STAND-INS, not models':<24}{'closed wrongly, no check':>26}{'with the check':>18}{'people must look at':>22}")
    for name, f in fake.FAKES.items():
        bad, good = count(analyst(f, triage.trusting), cases, key), count(analyst(f), cases, key)
        print(f"{name:<24}{bad['wrong_closures']:>26}{good['wrong_closures']:>18}{len(cases) - good['closed'] - good['wrong_closures']:>22}")


def prices():
    with open(os.path.join(HERE, "prices.json"), encoding="utf-8") as f: return json.load(f)


def main():
    p = argparse.ArgumentParser(description="Rules, a small model and the AI on the same cases")
    p.add_argument("--part", choices=PARTS, default="tune"); p.add_argument("--open-check", action="store_true"); p.add_argument("--again", metavar="WHY")
    p.add_argument("--fails", action="store_true"); p.add_argument("--walls", action="store_true")
    p.add_argument("--ai", default="fake:good"); p.add_argument("--real", action="store_true"); p.add_argument("--limit", type=int, default=0, help="only the first N cases, for all judges")
    a = p.parse_args()
    try:
        if a.part == "check" and not (a.open_check or a.again): raise Sealed("the check part is sealed. Finish your rules first. Then open it once with --open-check")
        if a.part == "check" and a.walls: raise Sealed("--walls works on train and tune")
        if a.real and a.limit < 1: raise Sealed("a real model needs --limit, for example --limit 40")
        all_judges, name = judges(a.ai, a.real)
        opened = seal(fingerprint(a.ai), a.again) if a.part == "check" else 0
    except (Sealed, ask.NoAnswer) as e: raise SystemExit(f"refused: {e}") from None
    cases, key = make(a.part)
    if a.limit > 0: cases = cases[:a.limit]
    if a.walls: return walls(cases, key)
    results = {n: {"kind": kind, **count(j, cases, key), "no_answer": getattr(j, "silent", 0)} for n, (kind, j) in all_judges.items()}
    one = next(iter(results.values()))
    print(f"{a.part} part: {len(cases)} invented cases, {one['attacks']} attacks, {one['harmless']} harmless" + (f". Opened with {opened} version{'s' * (opened > 1)} of the judges" if opened else "") + "\n")
    table(results, prices()["minutes_per_case"])
    print("\nai = STAND-IN, a few lines of Python. Its column proves nothing about a real model." if results["ai"]["kind"] == "STAND-IN" else f"\nai = {name}, a real model, on {len(cases)} cases. {results['ai']['no_answer']} of them got no answer at all.")
    if a.part != "check": print("This part was used to write and to choose. So a 0 here is partly made by us, and the last line is too kind.")
    if a.fails: fails(results)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, f"result-{a.part}.json"), "w", encoding="utf-8") as f:
        json.dump({"made": now(), "part": a.part, "cases": len(cases), "opened": opened, "judges": fingerprint(a.ai), "ai": a.ai, "results": results}, f, indent=1)


if __name__ == "__main__":
    main()
