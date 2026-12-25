#!/usr/bin/env python3
"""Compares what nmap saw with what the bank wrote down. Reads files only, so it also runs on Windows.

    python3 inventory.py out/*.xml
    py -X utf8 inventory.py sample/staff1.xml sample/logs.xml sample/logs-udp.xml      (our scans of 25 December 2026)

The place of a scan is the name of its file. Ends with 1 if something runs that nobody listed.
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def read_scan(path):
    """-> {(address, "80/tcp"): state}. Refuses a scan that did not finish: half a scan looks like a tidy bank."""
    root = ET.parse(path).getroot()
    end = root.find("runstats/finished")
    if end is None or end.get("exit") != "success":
        raise ValueError(f"{path}: this scan did not finish, so it proves nothing")
    seen = {}
    for host in root.iter("host"):
        ip = host.find("address[@addrtype='ipv4']").get("addr")
        for port in host.iter("port"):
            seen[ip, f"{port.get('portid')}/{port.get('protocol')}"] = port.find("state").get("state")
    return seen


def listed(bank):
    """What bank.yml promises: {(address, door): machine}. Port 514 is UDP, everything else TCP, as in listener.py."""
    return {(h["ip"], f"{p}/{'udp' if p == 514 else 'tcp'}"): name for name, h in bank["hosts"].items() for p in h.get("listen", [])}


def read_known(known):
    """The extra list. An entry without an owner and a reason doesn't count."""
    good = {}
    for key, v in (known or {}).items():
        if not (isinstance(v, dict) and v.get("owner") and v.get("reason")):
            raise ValueError(f"known.yml: {key} needs an owner and a reason")
        good[tuple(key.split())] = f"{v['owner']}: {v['reason']}"
    return good


def compare(scans, bank, known):
    """scans: {place: {(address, door): state}} -> rows (verdict, machine, address, door, seen from)."""
    plan, extra = listed(bank), read_known(known)
    names = {h["ip"]: n for n, h in bank["hosts"].items()} | {z["gw"]: f"router ({n})" for n, z in bank["zones"].items()}
    seen = {}
    for place, doors in scans.items():
        for key, state in doors.items():
            if state == "open":                                      # "open|filtered" means that nmap doesn't know
                seen.setdefault(key, []).append(place)
    if not seen:
        raise ValueError("no open door in any scan. An empty scan proves nothing: is the bank open?")
    rows = []
    for key in sorted(set(plan) | set(seen), key=lambda k: (tuple(map(int, k[0].split("."))), k[1])):
        ip, door = key
        places = ", ".join(sorted(seen.get(key, []))) or "nowhere"
        verdict = "ok" if key in plan and key in seen else "known" if key in extra and key in seen else "NOT SEEN" if key in plan else "NOT LISTED"
        rows.append((verdict, names.get(ip, "UNKNOWN MACHINE"), ip, door, places))
    return rows


def main(paths):
    if not paths:
        sys.exit(__doc__)
    paths = [p for a in paths for p in (glob.glob(a) or [a])]
    with open(os.path.join(HERE, "..", "net", "bank.yml"), encoding="utf-8") as f:
        bank = yaml.safe_load(f)
    with open(os.path.join(HERE, "known.yml"), encoding="utf-8") as f:
        known = yaml.safe_load(f)
    try:
        rows = compare({os.path.splitext(os.path.basename(p))[0]: read_scan(p) for p in paths}, bank, known)
    except (ValueError, OSError, ET.ParseError) as e:
        sys.exit(f"stopped: {e}")
    print(f"{'verdict':<11}{'machine':<20}{'address':<14}{'door':<10}seen from")
    for r in rows:
        print(f"{r[0]:<11}{r[1]:<20}{r[2]:<14}{r[3]:<10}{r[4]}")
    count = {v: sum(r[0] == v for r in rows) for v in ("ok", "known", "NOT LISTED", "NOT SEEN")}
    print(f"\n{count['ok']} as written, {count['known']} known extra, {count['NOT LISTED']} NOT LISTED, {count['NOT SEEN']} listed but not seen")
    return 1 if count["NOT LISTED"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
