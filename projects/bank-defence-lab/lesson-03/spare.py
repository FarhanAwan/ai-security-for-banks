#!/usr/bin/env python3
"""Does a typed spare route take over when the main line dies silently? Run as root in BankLab, with both routes typed on both sides:

    python3 spare.py             nobody watches: the cards stay up, so the main route stays, and the spare waits
    python3 spare.py --watch     a small ping over the main line alone takes the dead route out, and puts it back later

The branch computer sends a ping about every 20 milliseconds. We cut the line in the middle for 10 seconds and count what never came back.
The watcher does by hand what real routers do with "IP SLA and track" (Cisco) or with BFD for static routes (FRRouting).
"""
import argparse
import os
import subprocess
import sys
import threading
import time

import failover

# for each end: the block that it must reach, the card of the main line, the next router on the main line and on the spare way
ENDS = {"br1-rtr": {"block": "10.66.0.0/17", "card": "to-hq", "main": "10.66.255.1", "spare": "10.66.255.10"},
        "hq-rtr": {"block": "10.66.129.0/24", "card": "to-br1", "main": "10.66.255.2", "spare": "10.66.255.6"}}
DEAD = 10                                     # seconds without the line


class Watch:
    """Counts answers. One lost ping means nothing. `limit` in a row change the state, in both directions."""
    def __init__(self, limit=3):
        self.limit, self.up, self.row = limit, True, 0

    def feed(self, answered):
        """Returns "out" or "in" at the moment when the main route must go or may come back, else None."""
        if answered == self.up:
            self.row = 0
            return None
        self.row += 1
        if self.row < self.limit: return None
        self.up, self.row = answered, 0
        return "in" if answered else "out"


def missing(routes, end):
    """Which of the two lines is not in the output of `ip route show <block>`?"""
    hops = [w[w.index("via") + 1] for w in (line.split() for line in routes.splitlines()) if "via" in w]
    return [k for k in ("main", "spare") if end[k] not in hops]


def main_route(name, word):
    e = ENDS[name]
    return failover.ns(name, "ip", "route", word, e["block"], "via", e["main"], "dev", e["card"]).returncode == 0


def watcher(name, stop, start):
    """Ping the other end of the main line, once a second, through the card of the main line and no other."""
    e, w = ENDS[name], Watch()
    while not stop.is_set():
        t = time.time()
        what = w.feed(failover.ns(name, "ping", "-c1", "-W0.8", "-I", e["card"], e["main"]).returncode == 0)
        if what:
            main_route(name, "del" if what == "out" else "add")
            print(f"  {time.time() - start:5.1f} s  {name}: " + ("3 pings without an answer, main route out" if what == "out" else "3 answers in a row, main route in again"))
        stop.wait(max(0, 1 - (time.time() - t)))
    if not w.up: main_route(name, "add")      # leave the table as we found it


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--watch", action="store_true", help="test the far end of the main line and act on it")
    a = p.parse_args()
    for name, e in ENDS.items():
        gone = missing(failover.ns(name, "ip", "route", "show", e["block"]).stdout, e)
        if gone: sys.exit(f"{name} has no {' and no '.join(gone)} route for {e['block']}. Type it first.")

    ping = subprocess.Popen(["ip", "netns", "exec", failover.SOURCE, "ping", "-n", "-D", "-i", str(failover.STEP), failover.GOAL], stdout=subprocess.PIPE, text=True)
    stop, start = threading.Event(), time.time()
    threads = [threading.Thread(target=watcher, args=(n, stop, start)) for n in ENDS] if a.watch else []
    for t in threads: t.start()
    cut = mended = None
    try:
        time.sleep(2)
        cut = time.time()
        print(f"  {cut - start:5.1f} s  " + failover.bank("cut", failover.A, failover.B, "--silent"))
        time.sleep(DEAD / 2)
        print(f"  {time.time() - start:5.1f} s  br1-rtr uses: " + failover.ns("br1-rtr", "ip", "route", "get", failover.GOAL).stdout.split(" src")[0])
        time.sleep(max(0, cut + DEAD - time.time()))
        mended = time.time()
        print(f"  {mended - start:5.1f} s  " + failover.bank("mend", failover.A, failover.B))
        time.sleep(6)
    finally:
        if cut and not mended: failover.bank("mend", failover.A, failover.B)      # stopped with Ctrl+C: never leave the line dead
        stop.set()
        for t in threads: t.join()
        ping.terminate()
        answers = failover.parse(ping.communicate()[0].splitlines())

    if not failover.on_the_line(answers, cut): sys.exit("NOT VALID: before the cut the pings took another way, so this run measured nothing")
    lost = [g for g in failover.gaps(answers) if g[0] >= cut - 0.1]
    print(f"{sum(g[1] for g in lost)} pings lost, longest silence {max((g[2] for g in lost), default=0):.2f} s")
    spare = any(cut < t < mended for t, _, ttl in answers if 64 - ttl > failover.DIRECT)
    print("the spare way was used" if spare else "the spare way was never used: only the repair of the line ended the silence")


if __name__ == "__main__":
    if os.name != "posix" or os.geteuid() != 0: sys.exit("run this as root inside BankLab:  wsl -d BankLab")
    main()
