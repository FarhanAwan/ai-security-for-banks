"""The door test: every line in zones.csv must work, everything else must be closed. Called by: bank.py test

A closed door is only believed when the program behind it answers somebody who is allowed. Otherwise a dead server would look like a
good firewall.
One computer per zone knocks. With --all every computer knocks. A door for one machine only (column only_from) is always tried by all machines of its zone.
"""
import concurrent.futures as cf
import csv
import subprocess
import sys

COLUMNS = ["from", "to", "proto", "port", "reason"]                              # and, if you want, only_from: one machine instead of the whole zone

TRY = r"""
import socket, sys
proto, ip, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if proto == "udp" else socket.SOCK_STREAM)
s.settimeout(1.2)
try:
    if proto == "udp":
        s.sendto(b"door test", (ip, port)); s.recvfrom(100)
    else: s.connect((ip, port))
    print("open")
except ConnectionRefusedError: print("refused")
except (TimeoutError, socket.timeout): print("silent")
except OSError as e: print("error", e.strerror)
"""


def knock(source, proto, ip, port):
    r = subprocess.run(["ip", "netns", "exec", source, "python3", "-c", TRY, proto, ip, str(port)], capture_output=True, text=True)
    return r.stdout.strip() or "error " + r.stderr.strip()[-80:]


def machines(bank):
    """Every computer with its zone and its address."""
    who = {n: (h["zone"], h["ip"]) for n, h in bank["hosts"].items()}
    who |= {r["host"]: ("branches", r["ip"]) for r in bank["routers"].values() if "host" in r}
    return who | {"outsider": ("internet", bank["internet"]["outsider"]["ip"])}


def lines(path, bank):
    """Read the table. A line that isn't clear stops everything: a limit that is silently ignored would be an open door."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        table = csv.DictReader(f)
        rows, names = list(table), table.fieldnames or []
    if sorted(set(names) - {"only_from"}) != sorted(COLUMNS): sys.exit(f"{path}: the columns must be {', '.join(COLUMNS)}, and only_from if you need it. Nothing was loaded.")
    who = machines(bank)
    zones = {z for z, _ in who.values()}
    for n, r in enumerate(rows, 2):
        one = r.get("only_from")
        bad = ("wrong number of columns" if None in r or None in r.values() else
               "unknown zone" if not {r["from"], r["to"]} <= zones else
               "the protocol is tcp or udp" if r["proto"] not in ("tcp", "udp") else
               "one door is one port" if not (r["port"].isascii() and r["port"].isdigit() and 0 < int(r["port"]) < 65536) else
               "no quotation marks or line breaks in the reason, they would end the comment and start a new rule" if '"' in r["reason"] or not r["reason"].isprintable() else
               f"{one} is not a machine in the zone {r['from']}" if one and who.get(one, ("",))[0] != r["from"] else "")
        if bad: sys.exit(f"{path}, line {n}: {bad}. Nothing was loaded.")
    return rows


def main(bank, rules_file, verbose=False, everybody=False):
    who = machines(bank)
    zone_of = {n: h["zone"] for n, h in bank["hosts"].items()}
    sources = {}
    for n, (z, _) in who.items(): sources.setdefault(z, n)                      # one computer per zone knocks
    targets = [(n, zone_of[n], h["ip"], p) for n, h in bank["hosts"].items() for p in h.get("listen", [])]
    out = bank["internet"]["outsider"]
    targets += [("outsider", "internet", out["ip"], p) for p in out.get("listen", [])]
    allowed = {}                                                                 # each door, and for whom: a machine, or "" for the whole zone
    for r in lines(rules_file, bank): allowed.setdefault((r["from"], r["to"], r["proto"], int(r["port"])), set()).add(r.get("only_from") or "")

    alive = {}                                                                   # does the program itself answer, asked on its own computer?
    for name, zone, ip, port in targets:                                         # and does its cable work, asked from the router beside the firewall?
        proto = "udp" if port == 514 else "tcp"
        alive[name, port] = ("NO ANSWER ON ITS OWN MACHINE" if knock(name, proto, "127.0.0.1", port) != "open" else
                             "THE ROUTER CAN'T REACH IT" if knock("hq-rtr", proto, ip, port) != "open" else "")
    def door(z, zone, port): return allowed.get((z, zone, "udp" if port == 514 else "tcp", port), set())

    jobs = [(z, src, name, zone, "udp" if port == 514 else "tcp", ip, port) for z, src in sources.items() for name, zone, ip, port in targets if z != zone]
    jobs += [(z, src, name, zone, "udp" if port == 514 else "tcp", ip, port) for src, (z, _) in who.items() if src != sources[z]
             for name, zone, ip, port in targets if z != zone and (everybody or door(z, zone, port) - {""})]
    with cf.ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda j: knock(j[1], j[4], j[5], j[6]), jobs))
    bad = good_open = good_closed = 0
    for (z, src, name, zone, proto, ip, port), got in zip(jobs, results):
        want = bool(door(z, zone, port) & {"", src})
        if alive[name, port]: verdict, bad = alive[name, port] + ", the test proves nothing", bad + 1
        elif want and got == "open": verdict, good_open = "ok, open", good_open + 1
        elif not want and got == "silent": verdict, good_closed = "ok, closed", good_closed + 1
        else: verdict, bad = f"WRONG: {got}, should be {'open' if want else 'closed'}", bad + 1
        if verbose or not verdict.startswith("ok"): print(f"{src:<11} -> {name:<9}{proto} {port:<5} {verdict}")
    known = {(z, "udp" if p == 514 else "tcp", p) for _, z, _, p in targets}
    for a, b, proto, port in sorted(allowed):
        if (b, proto, port) not in known: print(f"note: {a} -> {b} {proto} {port} stands in the table, but no program answers there, so nobody tested it")
    print(f"{good_open} doors open as planned, {good_closed} closed as planned, {bad} wrong")
    return 1 if bad else 0
