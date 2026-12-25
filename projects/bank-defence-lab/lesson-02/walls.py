#!/usr/bin/env python3
"""Is the camera really alone? Run as root in BankLab, while the bank is open:   python3 walls.py

The camera gets a second address from the staff network for a moment, and asks for a staff desktop. So a "no" can only come from the
switch, and not from a missing route or from the firewall. A "no" counts only if the camera and the desktop both prove that they are alive.
"""
import os
import subprocess
import sys

FLAT = {"cam": "10.66.0.13", "staff1": "10.66.0.11", "staff2": "10.66.0.12"}
VLAN = {"cam": "10.66.40.31", "staff1": "10.66.10.21", "staff2": "10.66.10.22", "gw": "10.66.40.1"}
BORROWED = "10.66.10.77"


def ns(name, *cmd):
    return subprocess.run(["ip", "netns", "exec", name, *cmd], capture_output=True, text=True)


def ping(name, goal, source=None):
    return ns(name, "ping", "-c", "2", "-i", "0.2", "-W", "1", *(["-I", source] if source else []), goal).returncode == 0


def verdict(facts):
    """facts: the answers of the pings, True or False. Gives back (all is well?, the reason in one line)."""
    if not facts["staff2 reaches staff1"]: return False, "no proof: the desktop doesn't even answer its colleague"
    if facts["camera reaches staff1"]: return False, "NO WALL: the camera reaches a staff desktop"
    if not facts["camera is alive"]: return False, "no proof: the camera itself is dead, so of course it reaches nobody"
    return True, "the wall stands: both are alive, and the camera still can't reach the desktop"


def main():
    has = ns("cam1", "ip", "-4", "-o", "addr", "show", "eth0").stdout
    if not has: sys.exit("the bank is closed. Open it first:  python3 bank.py up")
    flat = FLAT["cam"] in has
    a = FLAT if flat else VLAN
    print("the bank is flat: one network for everybody" if flat else "the bank has VLANs")
    facts = {"staff2 reaches staff1": ping("staff2", a["staff1"])}
    if flat:
        facts["camera is alive"] = ping("cam1", a["staff2"])
        facts["camera reaches staff1"] = ping("cam1", a["staff1"])
    else:
        facts["camera is alive"] = ping("cam1", a["gw"])
        ns("cam1", "ip", "addr", "add", f"{BORROWED}/24", "dev", "eth0")
        try: facts["camera reaches staff1"] = ping("cam1", a["staff1"], BORROWED)
        finally: ns("cam1", "ip", "addr", "del", f"{BORROWED}/24", "dev", "eth0")
    for text, yes in facts.items(): print(f"  {text:<24}{'yes' if yes else 'no'}")
    good, why = verdict(facts)
    print(("OK    " if good else "WRONG ") + why)
    return 0 if good else 1


if __name__ == "__main__":
    if os.name != "posix" or os.geteuid() != 0: sys.exit("run this as root inside BankLab:  wsl -d BankLab")
    sys.exit(main())
