"""Lesson 29: why one success in many tries is enough for an attacker, and how many tries a test needs.

    py -X utf8 tries.py 2 100        a trick works in 2 of 100 tries. Somebody tries 100 times

It holds only if each try is independent of the others. A trick that adapts after each no is worse than this.
"""
import math
import random
import sys


def at_least_once(p, tries):
    """All tries fail with (1 - p) to the power of tries. Everything else is a success for the attacker."""
    return 1 - (1 - p) ** tries


def tries_needed(p, sure=0.95):
    """So many tries does a test need, to see a hole of size p at least once with this certainty."""
    return math.ceil(math.log(1 - sure) / math.log(1 - p))


def still_possible(tries, sure=0.95):
    """No success in so many tries: how big can the hole still be?"""
    return 1 - (1 - sure) ** (1 / tries)


def simulate(p, tries, attackers=10_000, seed=29):
    rng = random.Random(seed)
    return sum(any(rng.random() < p for _ in range(tries)) for _ in range(attackers)) / attackers


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    p, tries = float(sys.argv[1]) / 100, int(sys.argv[2])
    if not 0 < p < 1 or tries < 1:
        sys.exit("give a share above 0 and below 100, and at least 1 try")
    print(f"  the trick works in {p:.1%} of single tries")
    for n in sorted({1, 5, 10, 50, tries}):
        print(f"  {n:5} tries: the attacker gets through at least once with {at_least_once(p, n):.1%}")
    print(f"  counted with 10,000 simulated attackers, {tries} tries each: {simulate(p, tries):.1%}")
    print(f"  to see this hole with 95% certainty, a test needs {tries_needed(p)} tries")
    print(f"  {tries} clean tries still allow a hole of up to {still_possible(tries):.1%}")
