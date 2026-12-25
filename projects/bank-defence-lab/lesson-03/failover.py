#!/usr/bin/env python3
"""How long is a branch cut off when its line dies? Measured, not guessed. Run as root in BankLab, with the bank open:

    python3 failover.py                       pull the cable: both routers see at once that the card is down
    python3 failover.py --silent              the line dies in the middle: the cards stay up, only the Hellos stop
    python3 failover.py --silent --hello 5 --dead 20     the same with slower timers

The branch computer sends a ping about every 20 milliseconds. We cut the line, wait, mend it, and count the numbers that never came back.
"""
import argparse
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BANK = os.path.join(HERE, "..", "net", "bank.py")
A, B = "hq-rtr", "br1-rtr"
CARDS = {A: "to-br1", B: "to-hq"}
SOURCE, GOAL = "br1-staff1", "10.66.20.80"
STEP = 0.02                                   # seconds between two pings
DIRECT = 2                                    # routers on the direct way: the branch's own and head office


def parse(lines):
    """Turn the lines of `ping -D` into (time, number, ttl). Lines that are no answer are left out."""
    out = []
    for line in lines:
        m = re.match(r"\[(\d+\.\d+)\] \d+ bytes from .*icmp_seq=(\d+) ttl=(\d+)", line)
        if m: out.append((float(m[1]), int(m[2]), int(m[3])))
    return out


def gaps(answers, step=STEP):
    """Every hole in the numbers: (time of the last answer before it, how many were lost, seconds without an answer)."""
    out = []
    for (t0, n0, _), (t1, n1, _) in zip(answers, answers[1:]):
        if n1 != n0 + 1: out.append((t0, n1 - n0 - 1, round(t1 - t0 - step, 2)))
    return out


def on_the_line(answers, cut):
    """Did the last ping before the cut really use the line that we cut? If not, "0 lost" says nothing about it."""
    before = [64 - ttl for t, _, ttl in answers if t < cut]
    return bool(before) and before[-1] == DIRECT


def ns(name, *cmd):
    return subprocess.run(["ip", "netns", "exec", name, *cmd], capture_output=True, text=True)


def bank(*words):
    r = subprocess.run(["python3", BANK, *words], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()


def neighbours_full():
    return all("Full" in ns(r, "vtysh", "-N", r, "-c", f"show ip ospf neighbor {CARDS[r]}").stdout for r in (A, B))


def wait_ready(limit):
    end = time.time() + limit
    while time.time() < end:
        if neighbours_full() and on_direct_line(): return True
        time.sleep(0.3)
    return False


def on_direct_line():
    """Do both routers use the line between them again, there and back?"""
    return CARDS[B] in ns(B, "ip", "route", "get", GOAL).stdout and CARDS[A] in ns(A, "ip", "route", "get", "10.66.129.21").stdout


def set_timers(hello, dead):
    for r in (A, B):
        ns(r, "vtysh", "-N", r, "-c", "configure terminal", "-c", f"interface {CARDS[r]}",
           "-c", f"ip ospf dead-interval {dead}", "-c", f"ip ospf hello-interval {hello}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--silent", action="store_true", help="the line dies in the middle, the cards stay up")
    p.add_argument("--hello", type=int, default=1)
    p.add_argument("--dead", type=int, default=4)
    a = p.parse_args()
    if a.dead <= a.hello: sys.exit("the dead time must be longer than the hello time")
    if ns(SOURCE, "ping", "-c1", "-W1", GOAL).returncode:
        sys.exit(f"{SOURCE} cannot ping {GOAL}. Open the bank first:  python3 bank.py up --no-firewall")
    if (a.hello, a.dead) != (1, 4):
        set_timers(a.hello, a.dead)
        time.sleep(4 + a.hello)               # the old countdown of 4 s can run out before the first slow Hello: let that pass first
    if not wait_ready(3 * a.dead + 10): sys.exit(f"the traffic doesn't use the line {A} <-> {B}. Is it cut? Mend it:  python3 bank.py mend {A} {B}")

    print(f"line {A} <-> {B}, Hello every {a.hello} s, dead after {a.dead} s, one ping about every {int(STEP * 1000)} ms")
    ping = subprocess.Popen(["ip", "netns", "exec", SOURCE, "ping", "-n", "-D", "-i", str(STEP), GOAL], stdout=subprocess.PIPE, text=True)
    try:
        time.sleep(2)
        cut = time.time()
        print("  " + bank("cut", A, B, *(["--silent"] if a.silent else [])))
        time.sleep(a.dead + 3 if a.silent else 3)
        mended = time.time()
        print("  " + bank("mend", A, B))
        end = time.time() + 3 * a.dead + 15
        while time.time() < end and not (neighbours_full() and on_direct_line()): time.sleep(0.3)
        time.sleep(1)
    finally:
        ping.terminate()
        answers = parse(ping.communicate()[0].splitlines())
        if (a.hello, a.dead) != (1, 4): set_timers(1, 4)

    found = gaps(answers)
    for title, start, end in (("after the cut", cut, mended), ("after the repair", mended, float("inf"))):
        here = [g for g in found if start - 0.1 <= g[0] < end]
        lost, long = sum(g[1] for g in here), max((g[2] for g in here), default=0)
        print(f"{title:<17}{lost:>5} pings lost, longest silence {long:.2f} s")
    if not on_the_line(answers, cut): sys.exit("NOT VALID: before the cut the pings took another way, so this run measured nothing")
    short = 64 - DIRECT
    back = next((t for t, _, ttl in answers if t > mended and ttl == short), None)
    if back: print(f"back on the direct line {back - mended:.1f} s after the repair")
    way = {}
    for t, _, ttl in answers: way.setdefault("before" if t < cut else "during" if t < mended else "after", []).append(64 - ttl)
    print("routers on the way: " + ", ".join(f"{k} {v[-1]}" for k, v in way.items()))


if __name__ == "__main__":
    if os.name != "posix" or os.geteuid() != 0: sys.exit("run this as root inside BankLab:  wsl -d BankLab")
    main()
