"""A small trained model, written out: naive Bayes. No library, no secret.

Training is counting (a GROUP BY). For each fact it counts how often the fact stands in attacks and how often in harmless cases.
Judging is adding: each fact gives points for or against "attack". Points = log( share among attacks / share among harmless ).

    py -X utf8 -m sentinel.scorecard.small              the strongest facts
    py -X utf8 -m sentinel.scorecard.small tune-007     the points of one case
"""
import math
import sys
from collections import Counter

from sentinel.scorecard.cases import make
from sentinel.scorecard.facts import facts


def group(n): return "1" if n == 1 else "2" if n == 2 else "3 to 7" if n < 8 else "8 or more"


def signs(case):
    """The facts as plain words. Numbers are put into groups, because a counter needs things that repeat."""
    f = facts(case)
    return [f"{k}: {group(v) if k in ('alerts', 'targets', 'ports') else v}" for k, v in f.items() if k != "minutes"]


class Small:
    def __init__(self, cases, key):
        self.n = Counter(key[c.number][0] for c in cases); self.seen = {"attack": Counter(), "harmless": Counter()}
        for c in cases: self.seen[key[c.number][0]].update(signs(c))
        self.low, self.high = 0.0, 0.0

    def points(self, sign):
        """+1 and +2: a fact that was never seen in one group must not give endless points."""
        share = lambda t: (self.seen[t][sign] + 1) / (self.n[t] + 2)
        return math.log(share("attack") / share("harmless"))

    def start(self): return math.log(self.n["attack"] / self.n["harmless"])           # attacks are rare, so every case starts below zero

    def score(self, case): return self.start() + sum(self.points(s) for s in signs(case))

    def tune(self, cases, key):
        """Close as much as possible without closing one attack OF THE TUNE PART. Above zero, attack is more likely than not."""
        self.low = min(self.score(c) for c in cases if key[c.number][0] == "attack")
        self.high = max(0.0, self.low)
        return self

    def judge(self, case):
        s = self.score(case)
        return "attack" if s > self.high else "harmless" if s < self.low else "unsure"


def trained(seed=None):
    more = {} if seed is None else {"seed": seed}
    return Small(*make("train", **more)).tune(*make("tune", **more))


if __name__ == "__main__":
    m = trained()
    if len(sys.argv) > 1:
        part = sys.argv[1].partition("-")[0]
        if part == "check": raise SystemExit("The check part is sealed.")
        c = next((c for c in make(part)[0] if c.number == sys.argv[1]), None) if part in ("train", "tune") else None
        if c is None: raise SystemExit("No such case. For example tune-007")
        print(f"{m.start():+6.1f}  start: attacks are rare")
        for s in sorted(signs(c), key=lambda s: -abs(m.points(s))): print(f"{m.points(s):+6.1f}  {s}")
        print(f"{m.score(c):+6.1f}  together -> {m.judge(c)}")
    else:
        every = sorted(set(m.seen["attack"]) | set(m.seen["harmless"]), key=m.points)
        for s in every[-6:][::-1] + every[:6]: print(f"{m.points(s):+5.1f}  {s:<22} in {m.seen['attack'][s]:>3} of {m.n['attack']} attacks, {m.seen['harmless'][s]:>3} of {m.n['harmless']} harmless")
    print(f"below {m.low:.1f}: closed    above {m.high:.1f}: attack    between: a person")
