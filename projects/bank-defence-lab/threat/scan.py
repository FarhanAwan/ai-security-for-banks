#!/usr/bin/env python3
"""Scans the practice bank, but only what scope.yml allows. Run as root in BankLab.

    python3 scan.py staff1 10.66.20.0/24 10.66.30.0/24      from a staff computer
    python3 scan.py logs 10.66.20.0/24 --udp                from inside the server zone, three UDP ports

The result is an XML file in out/, named after the place. nmap starts only inside the network namespace of that place, and
only after every check said yes. An error in a check means no.
"""
import argparse
import datetime
import ipaddress
import os
import subprocess
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
TCP = "1-1024,1433,3389,8080,8443"        # the well-known doors, plus four that banks often have open
UDP = "53,67,514"                         # names, addresses, log messages
FIELDS = ["system", "goal", "approved_by", "tester", "from", "until", "places", "targets", "owners", "excluded", "never", "if_something_breaks"]


class Refused(Exception):
    """The permission doesn't cover this."""


def owners_said_yes(owners, net, asked, today):
    """Raises Refused unless everybody who owns a part of this network said yes, on or before today."""
    if not isinstance(owners, dict):
        raise Refused("owners must be a list of networks, each with owner, yes_from and date")
    touched = [(ipaddress.ip_network(n), o if isinstance(o, dict) else {}) for n, o in owners.items()]
    touched = [(n, o) for n, o in touched if n.overlaps(net)]
    if not any(net.subnet_of(n) for n, _ in touched):
        raise Refused(f"nobody wrote down whose {asked} is. First find the owner, then ask for a yes")
    for n, o in touched:                                                 # a small entry inside a big one counts too: one machine can have another owner
        who = o.get("owner") or "somebody"
        if not (o.get("owner") and o.get("yes_from")):
            raise Refused(f"{asked} touches {n}, which belongs to {who}, and there is no yes from them")
        if not isinstance(o.get("date"), datetime.date) or o["date"] > today:
            raise Refused(f"{asked} touches {n}: the yes of {who} has no date, or a date that hasn't come yet")


def check(scope, place, targets, today):
    """Raises Refused unless the written permission covers exactly this scan. Returns the targets as networks."""
    missing = [f for f in FIELDS if not (scope or {}).get(f)]
    if missing:
        raise Refused("the permission is not complete, missing: " + ", ".join(missing))
    if any(isinstance(scope[f], str) for f in ("places", "targets", "excluded")):
        raise Refused("places, targets and excluded must be lists, one entry per line")      # in a plain text, "a" would be found inside "staff1"
    if not (isinstance(scope["from"], datetime.date) and isinstance(scope["until"], datetime.date)):
        raise Refused("from and until must be dates, like 2026-12-25")
    if not scope["from"] <= today <= scope["until"]:
        raise Refused(f"the permission is valid from {scope['from']} to {scope['until']}, today is {today}")
    if place not in scope["places"]:
        raise Refused(f"nobody allowed a scan from {place}")
    if not targets:
        raise Refused("no target")
    allowed = [ipaddress.ip_network(t) for t in scope["targets"]]
    excluded = [ipaddress.ip_network(t) for t in scope["excluded"]]
    nets = []
    for t in targets:
        try:
            net = ipaddress.IPv4Network(t)
        except ValueError:
            raise Refused(f"{t} is not an address or a network. Names are not accepted, because a name can change its address") from None
        if any(net.overlaps(e) for e in excluded):
            raise Refused(f"{t} touches a network that is excluded")
        if not any(net.subnet_of(a) for a in allowed):
            raise Refused(f"{t} is not in the list of targets")
        owners_said_yes(scope["owners"], net, t, today)
        nets.append(net)
    return nets


def command(place, nets, udp, path):
    how = ["-sU", "-p", UDP] if udp else ["-sS", "-p", TCP]
    return ["ip", "netns", "exec", place, "nmap", "-n", "-PS80,445,8443", *how,
            "--max-retries", "1", "--max-rtt-timeout", "100ms", "-oX", path, *map(str, nets)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("place"); p.add_argument("targets", nargs="+"); p.add_argument("--udp", action="store_true")
    a = p.parse_args()
    try:
        with open(os.path.join(HERE, "scope.yml"), encoding="utf-8") as f:
            nets = check(yaml.safe_load(f), a.place, a.targets, datetime.date.today())
    except Exception as e:                                               # whatever goes wrong here: no scan
        sys.exit(f"REFUSED: {e}")
    names = subprocess.run(["ip", "netns", "list"], capture_output=True, text=True).stdout.split()
    if a.place not in names:
        sys.exit("REFUSED: this machine of the practice bank is not running. Open the bank first")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{a.place}-udp.xml" if a.udp else f"{a.place}.xml")
    cmd = command(a.place, nets, a.udp, path)
    print("allowed by", "scope.yml:", " ".join(cmd[:4] + ["..."] + [str(n) for n in nets]))
    sys.exit(subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode)


if __name__ == "__main__":
    main()
