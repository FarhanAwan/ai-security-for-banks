#!/usr/bin/env python3
"""Which line of a routing table does a packet take? Our own answer, compared with the answer of Linux itself.

    python3 bank.py in br1-rtr python3 ../lesson-03/way.py 10.66.20.80       (in BankLab, from the folder net/)
"""
import subprocess
import sys


def to_number(ip):
    n = 0
    for p in ip.split("."): n = n * 256 + int(p)
    return n


def read_table(text):
    """Lines of `ip route` -> (network as a number, prefix length, the line itself)."""
    table = []
    for line in text.splitlines():
        if not line.strip(): continue
        words = line.split()
        if words[0] == "nexthop":                       # two equally good ways: Linux writes them below their line
            net, prefix, first = table[-1]
            table[-1] = (net, prefix, first + " | " + " ".join(words))
            continue
        goal = words[1] if words[0] in ("blackhole", "unreachable", "prohibit") else words[0]
        if goal == "default": goal = "0.0.0.0/0"
        ip, _, prefix = goal.partition("/")
        table.append((to_number(ip), int(prefix or 32), " ".join(words)))
    return table


def fits(route, goal):
    """Are the first `prefix` bits of the goal the same as in this line?"""
    network, prefix, _ = route
    free = 32 - prefix
    return to_number(goal) >> free == network >> free


def best(table, goal):
    """Longest prefix match: of all lines that fit, the one with the most fixed bits. None if no line fits."""
    fitting = [r for r in table if fits(r, goal)]
    return max(fitting, key=lambda r: r[1], default=None)


def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    goal = sys.argv[1]
    table = read_table(subprocess.run(["ip", "route"], capture_output=True, text=True).stdout)
    print(f"{len(table)} lines in the table, these fit {goal}:")
    for r in sorted((r for r in table if fits(r, goal)), key=lambda r: r[1]): print(f"   /{r[1]:<3} {r[2]}")
    win = best(table, goal)
    print("the longest prefix wins: " + (f"/{win[1]}" if win else "no line fits, so the packet is refused"))
    linux = subprocess.run(["ip", "route", "get", goal], capture_output=True, text=True)
    print("Linux itself says:       " + (linux.stdout.split(" uid")[0].strip().split("\n")[0] or linux.stderr.strip()))


if __name__ == "__main__":
    main()
