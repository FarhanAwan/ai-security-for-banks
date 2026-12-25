#!/usr/bin/env python3
"""Runs the five rankings and shows how the top twenty changes.

    py -X utf8 compare.py            the five lists side by side
    py -X utf8 compare.py 5          one list in full
    py -X utf8 compare.py mine.sql   your own query (it must give role and cve), compared with our last one
    py -X utf8 compare.py mine.sql 3 the same, compared with our number 3
"""
import glob
import os
import sys

import db

FILES = sorted(glob.glob(os.path.join(db.HERE, "ranking", "[1-5]_*.sql")))


def key(r): return r["role"], r["cve"]


def show(rows):
    for i, r in enumerate(rows, 1):
        turn = f"turn {r['turn']}  " if "turn" in r else ""
        epss = "  new " if r["epss"] is None else f"{r['epss']:.4f}"
        score = " new" if r["cvss"] is None else f"{r['cvss']:>4}"
        print(f"{i:>2}  {turn}{r['role']:<11}{r['cve']:<16}{score}  {epss}  {'KEV' if r['in_kev'] else '   '}  {r['reach']:<9}{r['loss']:<8}{r['machines']:>3}  {r['product'] or '?'}")


def main(arg="", number="5"):
    cur = db.connect().cursor()
    if arg and arg.isdigit():
        return show(db.ranking(cur, FILES[int(arg) - 1]))
    lists = [db.ranking(cur, f) for f in FILES]
    last = lists[int(number) - 1]
    if arg:
        mine = db.ranking(cur, os.path.abspath(arg))
        same = sum(key(a) == key(b) for a, b in zip(mine, last))
        print(f"{same} of {len(last)} places are the same as ours")
        for i, (a, b) in enumerate(zip(mine, last), 1):
            if key(a) != key(b): print(f"  place {i}: yours {' '.join(key(a))}, ours {' '.join(key(b))}")
        return
    print("place  " + "".join(f"{os.path.basename(f)[:-4]:<23}" for f in FILES))
    for i in range(20):
        print(f"{i + 1:>5}  " + "".join(f"{l[i]['role']:<11}{l[i]['cve'][4:]:<12}" for l in lists))
    first = {key(r) for r in lists[0]}
    print("\nof the 20 in the first list, still there: " + ", ".join(f"{os.path.basename(f)[2:-4]} {len(first & {key(r) for r in l})}" for f, l in zip(FILES[1:], lists[1:])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
