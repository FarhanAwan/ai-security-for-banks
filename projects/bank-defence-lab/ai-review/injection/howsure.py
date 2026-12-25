"""How sure are we after a test with a real model? "0 of 60 got through" is not "never".

    py -X utf8 howsure.py 0 60

Prints the highest true rate that still fits the result, with 95% confidence (exact binomial, one-sided).
It counts chance only. It knows nothing about attacks that you didn't try.
"""
import math
import sys


def at_most(hits, tries, rate):
    """Chance to see this many hits or fewer, if the true rate is `rate`."""
    return sum(math.comb(tries, k) * rate ** k * (1 - rate) ** (tries - k) for k in range(hits + 1))


def upper(hits, tries, doubt=0.05):
    if hits >= tries:
        return 1.0
    low, high = hits / tries, 1.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if at_most(hits, tries, middle) > doubt else (low, middle)
    return high


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("how many got through, and how many did you try? For example: howsure.py 0 60")
    hits, tries = int(sys.argv[1]), int(sys.argv[2])
    if not 0 <= hits <= tries or tries == 0:
        raise SystemExit("the first number can't be bigger than the second")
    print(f"{hits} of {tries} got through: {hits / tries:.1%} in the test. The true rate may be as high as {upper(hits, tries):.1%}.")
