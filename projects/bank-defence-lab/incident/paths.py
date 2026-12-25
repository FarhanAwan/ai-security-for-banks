"""Is there one plan that is always right? This plays every possible path through all four nights and compares. SPOILER: play first.

    py -X utf8 paths.py              about half a minute
    py -X utf8 paths.py --think 5    everybody takes five minutes for each decision

The costs use the example prices in stories.py. They only serve to compare paths. No real incident has such a price list.
"""
import argparse
import itertools

from game import play
from stories import POINTS, PRICES, STORIES

KEYS = [[k for k, _, _ in p["options"]] for p in POINTS]
PLANS = {
    "do nothing, all hour": [p["idle"] for p in POINTS],
    "always the hardest": ["off", "phone", "stop", "wipe", "off", "fixed", "first", "keep"],
    "careful in everything": ["cut", "phone", "hold", "cut", "on", "fixed", "first", "keep"],
}


def cost(harm, prices=PRICES):
    return sum(prices[k] * v for k, v in harm.items())


def all_paths(story, seed=1, think=1):
    """Every path of one night: choices -> harm."""
    return {c: play(seed, c, story, think).harm for c in itertools.product(*KEYS)}


def best(results, prices=PRICES):
    low = min(cost(h, prices) for h in results.values())
    return low, [c for c, h in results.items() if cost(h, prices) == low]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--think", type=int, default=1, choices=range(1, 6))
    a = ap.parse_args()
    names = sorted(STORIES)
    res = {s: all_paths(s, think=a.think) for s in names}
    low = {s: best(res[s]) for s in names}
    print(f"{len(res[names[0]]):,} paths in each of {len(names)} nights. All of them end.\n")
    print("What the cheapest path does".ljust(30) + "".join(s.ljust(16) for s in names))
    for i, p in enumerate(POINTS):
        print(("  " + p["name"]).ljust(30) + "".join("/".join(sorted({c[i] for c in low[s][1]})).ljust(16) for s in names))
    print("\nCost in thousand rupees (example prices)")
    print("  the cheapest path".ljust(30) + "".join(f"{low[s][0]:,}".ljust(16) for s in names))
    rows = dict(PLANS, **{f"best of \"{s}\", every night": low[s][1][0] for s in names})
    for name, plan in rows.items():
        print(("  " + name).ljust(30) + "".join(f"{cost(res[s][tuple(plan)]):,}".ljust(16) for s in names))
    always = set.intersection(*(set(low[s][1]) for s in names))
    print(f"\nPaths that are the cheapest in all {len(names)} nights: {len(always)}")


if __name__ == "__main__":
    main()
