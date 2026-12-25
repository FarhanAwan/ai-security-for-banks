"""Two tables of the bank, and two questions to them: may this computer reach that one, and may this account do that?"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def table(name):
    with open(os.path.join(HERE, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def knock(a, b, port):
    """The firewall reads network.csv from top to bottom. No line that fits means no."""
    zone = {r["host"]: r["zone"] for r in table("hosts.csv")}
    if a not in zone or b not in zone:
        return "no such computer"
    for r in table("network.csv"):
        if r["from"] in (a, zone[a]) and r["to"] in (b, zone[b]) and r["port"] == str(port):
            return "open"
    return "silent"


def may(account, verb, thing):
    """The directory: a group can be a member of another group, and rights go with the membership."""
    rows, todo, seen = table("rights.csv"), [account], set()
    while todo:
        who = todo.pop()
        if who in seen:
            continue
        seen.add(who)
        for r in rows:
            if r["who"] == who and r["how"] == f"may {verb}" and r["what"] == thing:
                return True
            if r["who"] == who and r["how"] == "member of":
                todo.append(r["what"])
    return False
