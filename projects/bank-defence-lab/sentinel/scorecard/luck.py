"""How much can a small test lie? The same two judges, on many small samples of the tune part. (The check part stays closed.)

    py -X utf8 -m sentinel.scorecard.luck
    py -X utf8 -m sentinel.scorecard.luck --size 100
    py -X utf8 -m sentinel.scorecard.luck --exams 20           the careful rules on 20 new sets of cases, all of known kinds
"""
import argparse
import random

from sentinel.scorecard import rules
from sentinel.scorecard.cases import SEED, make
from sentinel.scorecard.facts import facts
from sentinel.scorecard.score import upper

TIMES = 5000


def careless(f):
    """Our rules, and one more that a tired person adds: "a camera or a colleague, one or two knocks, that is always harmless"."""
    return "harmless" if f["sender"] in ("cameras", "staff", "branch") and f["alerts"] <= 2 else rules.rule(f)[0]


def samples(size, times=TIMES, part="tune"):
    """For each case we note once: did A get it right, did A close an attack, the same for B. Then we only draw."""
    cases, key = make(part); rows = []
    for c in cases:
        f, truth = facts(c), key[c.number][0]; a, b = rules.rule(f)[0], careless(f)
        rows.append((a == truth, (a, truth) == ("harmless", "attack"), b == truth, (b, truth) == ("harmless", "attack"), truth == "attack"))
    rng = random.Random(1); draws = [[sum(col) for col in zip(*(rng.choice(rows) for _ in range(size)))] for _ in range(times)]
    return rows, draws


def exams(times):
    """New sets of cases, other start numbers, only known kinds. For each set: how many attacks, and how many of them the careful rules closed."""
    out = []
    for n in range(1, times + 1):
        cases, key = make("tune", SEED + n); attacks = [c for c in cases if key[c.number][0] == "attack"]
        out.append((len(attacks), sum(rules.rule(facts(c))[0] == "harmless" for c in attacks)))
    return out


def main():
    p = argparse.ArgumentParser(); p.add_argument("--size", type=int, default=20); p.add_argument("--exams", type=int, default=0); a = p.parse_args()
    if not 1 <= a.size <= 500: raise SystemExit("--size from 1 to 500")
    if not 0 <= a.exams <= 100: raise SystemExit("--exams from 1 to 100")
    if a.exams:
        e = exams(a.exams); n, wrong = (sum(x) for x in zip(*e))
        print(f"{a.exams} new sets, only known kinds: {n:,} attacks. The careful rules closed {wrong} of them: {wrong / n:.1%}, and at most {upper(wrong, n):.1%} with 95% confidence.\n"
              f"{sum(w == 0 for _, w in e)} of the {a.exams} sets show no wrong closure at all.")
        return
    rows, draws = samples(a.size); n = len(rows); t = [sum(c) for c in zip(*rows)]
    print(f"all {n} cases:   careful rules {t[0]} right, {t[1]} attacks closed      careless rules {t[2]} right, {t[3]} attacks closed")
    print(f"\nnow {TIMES} small tests with {a.size} cases each:")
    for name, i in (("careful", 0), ("careless", 2)):
        s = sorted(d[i] / a.size for d in draws); print(f"  {name:<9} right: worst test {s[0]:.0%}, middle {s[TIMES // 2]:.0%}, best {s[-1]:.0%}")
    print(f"  the careless rules show NO wrong closure in {sum(d[3] == 0 for d in draws) / TIMES:.0%} of the tests")
    print(f"  the careless rules look better than the careful ones in {sum(d[2] > d[0] for d in draws) / TIMES:.0%} of the tests")
    share = t[3] / n; print(f"\nby hand: {t[3]} of {n} cases go wrong, that is {share:.1%}. One case goes well: {1 - share:.3f}. {a.size} in a row: {1 - share:.3f} ^ {a.size} = {(1 - share) ** a.size:.0%}")
    k = round(sum(d[4] for d in draws) / TIMES); print(f"a test of {a.size} cases holds about {k} attack{'s' * (k != 1)}. 0 of {k} closed still allows a true share of up to {upper(0, k):.0%}")


if __name__ == "__main__":
    main()
