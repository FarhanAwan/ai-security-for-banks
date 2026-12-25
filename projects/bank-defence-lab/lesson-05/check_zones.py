#!/usr/bin/env python3
"""Lesson 5: read the table of doors before it becomes a firewall. No network, works on Windows and Linux.

    py -X utf8 check_zones.py                     the table of the practice bank
    py -X utf8 check_zones.py my-zones.csv        your own table

bank.py test asks: does the firewall do what the table says? This program asks the other question: should the table say that?
"""
import csv
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ZONES = {"staff", "servers", "payments", "cameras", "guest", "admin", "branches", "internet"}
COLUMNS = {"from", "to", "proto", "port", "reason"}                      # and only_from, if a door is for one machine and not for its whole zone
with open(os.path.join(HERE, "..", "net", "bank.yml"), encoding="utf-8") as f: BANK = yaml.safe_load(f)
MACHINES = {n: h["zone"] for n, h in BANK["hosts"].items()} | {r["host"]: "branches" for r in BANK["routers"].values() if "host" in r} | {"outsider": "internet"}
FOR_NOW = re.compile(r"\b(temporary|temp|for now|test|testing|quick|asap)\b", re.I)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def problems(rows, never):
    """Yield (line number, text) for everything that a careful reader would stop."""
    seen = {}
    if rows and set(rows[0]) - {None, "only_from"} != COLUMNS: yield 1, "the columns must be from, to, proto, port, reason, and only_from if you need it"; return
    for n, r in enumerate(rows, 2):                                      # line 1 holds the names of the columns
        if None in r or None in r.values():
            yield n, "wrong number of columns (a comma inside the reason? put the reason in quotes)"
            continue
        for side in ("from", "to"):
            if r[side] not in ZONES: yield n, f"unknown zone \"{r[side]}\""
        if r["proto"] not in ("tcp", "udp"): yield n, f"unknown protocol \"{r['proto']}\""
        if not (r["port"].isascii() and r["port"].isdigit() and 0 < int(r["port"]) < 65536):
            yield n, f"one door is one port, not \"{r['port']}\""
        if len(r["reason"].split()) < 3: yield n, "no business reason that somebody could check"
        elif '"' in r["reason"]: yield n, "a quotation mark in the reason would end the comment and start a new rule"
        elif FOR_NOW.search(r["reason"]): yield n, f"\"{r['reason']}\" is not a reason. Who closes it, and when?"
        for x in never:
            if x["from"] == r["from"] and x["to"] in ("*", r["to"]): yield n, f"{r['from']} -> {r['to']} must never open: {x['why']}"
        one = r.get("only_from") or ""
        if one and MACHINES.get(one) != r["from"]: yield n, f"{one} is not a machine in the zone {r['from']}"
        for m, other in seen.setdefault((r["from"], r["to"], r["proto"], r["port"]), []):
            if one == other: yield n, f"the same door as line {m}"
            elif not one or not other: yield n, f"together with line {m} this door is open for the whole zone {r['from']}, not for one machine"
        seen[r["from"], r["to"], r["proto"], r["port"]].append((n, one))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "net", "zones.csv")
    rows = read(path)
    found = list(problems(rows, read(os.path.join(HERE, "never.csv"))))
    for n, text in found: print(f"line {n}: {text}")
    print(f"{len(rows)} doors in the table, {len(found)} problems")
    sys.exit(1 if found else 0)
