"""Where a CVSS 3.1 base score comes from: eight answers and one formula. Numbers and formula: FIRST, CVSS 3.1 specification, section 7.

    py -X utf8 cvss.py CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
"""
import sys

WEIGHT = {"AV": {"N": .85, "A": .62, "L": .55, "P": .2}, "AC": {"L": .77, "H": .44}, "UI": {"N": .85, "R": .62},
          "C": {"H": .56, "L": .22, "N": 0}, "I": {"H": .56, "L": .22, "N": 0}, "A": {"H": .56, "L": .22, "N": 0}}
RIGHTS = {"U": {"N": .85, "L": .62, "H": .27}, "C": {"N": .85, "L": .68, "H": .5}}


def roundup(x):
    """Up to the next tenth, with whole numbers, as the specification advises: 4.02 -> 4.1, 4.00 -> 4.0"""
    n = round(x * 100000)
    return n / 100000 if n % 10000 == 0 else (n // 10000 + 1) / 10


def base(vector):
    v = dict(part.split(":") for part in vector.split("/")[1:])
    changed = v["S"] == "C"                                     # does the damage reach beyond the broken program?
    miss = 1
    for letter in "CIA":
        miss *= 1 - WEIGHT[letter][v[letter]]
    iss = 1 - miss
    impact = 7.52 * (iss - .029) - 3.25 * (iss - .02) ** 15 if changed else 6.42 * iss
    ease = 8.22 * WEIGHT["AV"][v["AV"]] * WEIGHT["AC"][v["AC"]] * RIGHTS[v["S"]][v["PR"]] * WEIGHT["UI"][v["UI"]]
    if impact <= 0:
        return 0.0
    return roundup(min((1.08 if changed else 1) * (impact + ease), 10))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(base(sys.argv[1]))
