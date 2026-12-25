#!/usr/bin/env python3
"""The mixed exercise over lessons 7 to 11.

    py -X utf8 mixed.py show          all ten cases       (show 3 8: only these)
    py -X utf8 mixed.py check         compares my-answers.yml, gives the reason, and says what to read again
"""
import os
import re
import sys

from common import HERE, Refused, read_yaml

CASES = read_yaml(os.path.join(HERE, "mixed.yml"))


def clean(answer):
    return re.sub(r"[^a-z0-9]", "", str(answer if answer is not None else "").lower())


def show(only):
    for c in CASES:
        if only and str(c["n"]) not in only:
            continue
        print(f"--- {c['n']}. {c['title']} (lesson {c['lesson']})\n")
        print("\n".join("    " + line for line in c["text"].rstrip().splitlines()))
        print(f"\n{c['ask'].rstrip()}\n")


def check(mine, key):
    """-> list of (case, right?, reason, what to read)"""
    if not isinstance(mine, dict):
        raise Refused("my-answers.yml needs one line per case, like  1: b")
    return [(c, clean(mine.get(c["n"])) == clean(key[c["n"]]["answer"]), clean(mine.get(c["n"])), key[c["n"]]) for c in CASES]


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["show"]:
            show(sys.argv[2:])
        elif sys.argv[1:] == ["check"]:
            result = check(read_yaml(os.path.join(HERE, "my-answers.yml")), read_yaml(os.path.join(HERE, "solutions", "mixed.yml")))
            for c, right, mine, k in result:
                print(f"{c['n']:>2}  {'right  ' if right else 'NOT YET' if mine else 'empty  '}  {c['title']}")
                if mine:
                    print(f"      {k['why']}" + ("" if right else f"\n      Read again: {k['read']}"))
            print(f"\n{sum(r for _, r, _, _ in result)} of {len(result)}")
        else:
            sys.exit(__doc__)
    except Refused as e:
        sys.exit(f"REFUSED: {e}")
