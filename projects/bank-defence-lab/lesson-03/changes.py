#!/usr/bin/env python3
"""What changed in a routing table? Save it on a good day, compare it after a change. In BankLab, from the folder net/:

    python3 bank.py in hq-rtr python3 ../lesson-03/changes.py save /tmp/hq-good.txt
    python3 bank.py in hq-rtr python3 ../lesson-03/changes.py compare /tmp/hq-good.txt

It works like EXCEPT in SQL, in both directions. Then it says for each line that differs where its addresses went before, and where they go now.
"LOOK" means: traffic moved. It doesn't mean: attack. Whether the change was allowed stands in the change ticket, not in the table.
"""
import re
import subprocess
import sys
import time

import way


def clean(text):
    """Leave out what changes by itself: Linux gives every next hop a number (nhid)."""
    return re.sub(r" nhid \d+", "", "\n".join(l.rstrip() for l in text.splitlines() if not l.startswith("#")))


def where(route):
    """The way in a line, without its source and its price. Two equal ways stay two."""
    line = route[2]
    if line.split()[0] in ("unreachable", "blackhole", "prohibit"): return "nowhere, refused"
    return " | ".join(m.strip() for m in re.findall(r"(?:via \S+ )?dev \S+", line))


def price(route):
    m = re.search(r" metric (\d+)", route[2])
    return int(m[1]) if m else 0


def source(route):
    m = re.search(r" proto (\S+)", route[2])
    return m[1] if m else "typed by hand"


def carrier(table, block):
    """Which line carries the addresses of this whole block? The longest prefix, then the lowest metric."""
    network, prefix, _ = block
    fitting = [r for r in table if r[1] <= prefix and network >> (32 - r[1]) == r[0] >> (32 - r[1])]
    return max(fitting, key=lambda r: (r[1], -price(r)), default=None)


def name(route):
    return "the default route" if route[1] == 0 else route[2].split(" ")[1 if where(route).startswith("nowhere") else 0]


def pulled(route, table):
    """How many addresses really go this way? More exact lines inside the block keep theirs."""
    inside = lambda small, big: small[1] > big[1] and small[0] >> (32 - big[1]) == big[0] >> (32 - big[1])
    others = {(r[0], r[1]) for r in table if inside(r, route)}
    return 2 ** (32 - route[1]) - sum(2 ** (32 - r[1]) for r in others if not any(inside(r, o) for o in others))


def judge_new(route, old, new):
    before, after = carrier(old, route), carrier(new, route)
    if after != route: return "ok", f"it waits, {name(after)} with {where(after)} is better"
    if before is None: return "LOOK", "before, no line fitted and these addresses were refused"
    if where(before) == where(route): return "ok", "the same way as before, nothing moves"
    if route[1] == 0: return "LOOK", f"the DEFAULT ROUTE has a new source ({source(route)}). Before: {where(before)}"
    if before[1] < route[1]:
        n = pulled(route, new)
        return "LOOK", f"MORE EXACT: pulls {n:,} address{'es' if n != 1 else ''} out of {name(before)}. Before: {where(before)}"
    return "LOOK", f"the same block, another way. Before: {where(before)}"


def judge_gone(route, old, new):
    after = carrier(new, route)
    if carrier(old, route) != route: return "LOOK", "it was only waiting. Was it the spare?"
    if after is None: return "LOOK", "now no line fits: refused"
    if where(after) == where(route): return "ok", f"{name(after)} goes the same way"
    if route[1] == 0: return "LOOK", f"the DEFAULT ROUTE goes another way now: {where(after)}"
    if after[1] == 0: return "LOOK", f"now only the DEFAULT ROUTE fits: {where(after)}"
    return "LOOK", f"now {name(after)}: {where(after)}"


def compare(old_text, new_text):
    """List of (sign, line, mark, reason). "-" was there and is gone, "+" is new."""
    old, new = way.read_table(clean(old_text)), way.read_table(clean(new_text))
    out = [("-", r[2], *judge_gone(r, old, new)) for r in old if r not in new]
    return out + [("+", r[2], *judge_new(r, old, new)) for r in new if r not in old]


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("save", "compare"): sys.exit(__doc__)
    table, me = run("ip", "route"), run("ip", "netns", "identify").strip()
    if sys.argv[1] == "save":
        with open(sys.argv[2], "w") as f: f.write(f"# {me}, {time.strftime('%d %B %Y, %H:%M')}\n{table}")
        return print(f"{len(way.read_table(table))} lines of {me} saved in {sys.argv[2]}")
    with open(sys.argv[2]) as f: saved = f.read()
    owner = saved.split(",")[0].lstrip("# ")
    if owner != me: sys.exit(f"this file is the table of {owner}, and we are in {me}")
    found = compare(saved, table)
    print(f"{me}, compared with {saved.splitlines()[0][2:].split(', ', 1)[1]}: " + (f"{len(found)} line{'s differ' if len(found) > 1 else ' differs'}" if found else "no difference"))
    for sign, line, mark, reason in found: print(f"{sign} {line}\n    {mark}: {reason}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
