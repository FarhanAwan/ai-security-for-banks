#!/usr/bin/env python3
"""Watches the firewall's log while a command runs, then says who knocked at closed doors. Run as root in BankLab.

    python3 signs.py python3 scan.py staff1 10.66.20.0/24

The firewall in net/ writes a dropped packet to log group 5, at most 10 per second. This program reads that group with tcpdump.
The rule: one sender, 20 or more different closed doors (address and port) while we watched. Then it says ALARM.
"""
import collections
import re
import signal
import subprocess
import sys
import time

LIMIT = 20
LINE = re.compile(r"IP (\d+\.\d+\.\d+\.\d+)(?:\.(\d+))? > (\d+\.\d+\.\d+\.\d+)(?:\.(\d+))?: ")


def knocks(text):
    """tcpdump's lines -> {sender: set of closed doors}."""
    found = collections.defaultdict(set)
    for line in text.splitlines():
        m = LINE.search(line)
        if m:
            found[m.group(1)].add((m.group(3), m.group(4) or "ping"))
    return dict(found)


def verdicts(found, limit=LIMIT):
    return [(sender, len(doors), "ALARM" if len(doors) >= limit else "quiet") for sender, doors in sorted(found.items())]


def main(cmd):
    if not cmd:
        sys.exit(__doc__)
    watch = subprocess.Popen(["ip", "netns", "exec", "hq-rtr", "tcpdump", "-n", "-l", "-i", "nflog:5"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    while "listening" not in (line := watch.stderr.readline()):
        if not line:
            sys.exit("tcpdump did not start. Is the bank open?")
    code = subprocess.run(cmd).returncode
    time.sleep(1)
    watch.send_signal(signal.SIGINT)
    text = watch.communicate(timeout=10)[0]
    found = knocks(text)
    if not found:
        print("the firewall wrote nothing down")
    for sender, doors, verdict in verdicts(found):
        print(f"{verdict}: {sender} knocked at {doors} different closed doors")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
