"""The bridge: a small program inside the bank. It carries out signed orders, and it can say no by itself.

    py -X utf8 -m sentinel.bridge.bridge run sentinel/data/orders/d8f133fd.order      check, then act ON PAPER (nothing changes)
    python3 -m sentinel.bridge.bridge run <file> --real                               in BankLab: the firewall of the practice bank
    py -X utf8 -m sentinel.bridge.bridge log                                          what it did and what it refused

It trusts nobody: not the desk, not the model, not the file. The bank owns the list in sitara.json, and the desk can't change it.
"""
import argparse
import hmac
import ipaddress
import json
import os
import re
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone

from sentinel.approval.approve import bank_key, seal
from sentinel.model import HERE, Bad, Order, canonical, parse, stamp

HOME = os.path.dirname(os.path.abspath(__file__))
SKEW = timedelta(minutes=1)                     # two clocks are never quite the same
TABLES = """CREATE TABLE IF NOT EXISTS used (nonce TEXT PRIMARY KEY, proposal_id TEXT NOT NULL UNIQUE, time TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refused (id INTEGER PRIMARY KEY, time TEXT NOT NULL, reason TEXT NOT NULL);"""
NAMES = {"org_id", "proposal_id", "action", "target", "approver", "issued", "expires", "nonce"}


# ------------------------------------------------------------------ hands: the only part that touches something
def paper(target, seconds): return f"ON PAPER: would block {target} for {seconds} seconds"


def firewall(target, seconds):
    """A table of our own in the router's firewall, beside the bank's rules. Each address leaves the list by itself when its time is over."""
    rules = """add table inet sentinel
add set inet sentinel blocked { type ipv4_addr; flags timeout; }
add chain inet sentinel forward { type filter hook forward priority -10; policy accept; }
flush chain inet sentinel forward
add rule inet sentinel forward ip saddr @blocked counter drop
"""
    nft = ["ip", "netns", "exec", "hq-rtr", "nft"]
    subprocess.run(nft + ["-f", "-"], input=rules, text=True, check=True, capture_output=True)
    subprocess.run(nft + ["add", "element", "inet", "sentinel", "blocked", "{", target, "timeout", f"{int(seconds)}s", "}"], check=True, capture_output=True)
    return f"the firewall blocks {target} for {seconds} seconds"


class Bridge:
    def __init__(self, config, key, memory, hands=paper):
        self.c, self.key, self.hands, self.memory = config, key, hands, memory
        self.never = {ipaddress.ip_network(n): why for n, why in config["never"].items()}
        self.db = sqlite3.connect(memory, timeout=10, isolation_level=None)
        self.db.execute("PRAGMA synchronous = FULL")                    # "used" must be on the disk before we act, also if the power fails
        self.db.executescript(TABLES)

    def check(self, raw: bytes, clock) -> Order:
        """Seven questions, in this order. The first no ends it."""
        if os.path.exists(self.memory + ".STOP"): raise Bad("the bank has pulled the emergency stop")
        if len(raw) > 2000 or raw.count(b"\n") != 1: raise Bad("not an order")
        body, signature = raw.split(b"\n")
        if not hmac.compare_digest(seal(body, self.key).encode(), signature): raise Bad("signature: this is not what the desk signed")       # over the bytes as they came, before we read them
        try:
            d = json.loads(body)
            if not isinstance(d, dict) or set(d) != NAMES or canonical(d).encode() != body: raise Bad("form")
            o = Order(**d)
            if ipaddress.ip_address(o.target).version != 4: raise Bad("form")       # one spelling only: ::ffff:10.66.30.10 is the payment server too
        except (ValueError, RecursionError): raise Bad("form: a field is wrong, missing or too much") from None
        if o.org_id != self.c["org_id"]: raise Bad("this order is for another bank")
        if o.action not in self.c["actions"]: raise Bad(f"{o.action} is not on this bank's list")
        for net, why in self.never.items():
            if ipaddress.ip_address(o.target) in net: raise Bad(f"never touch {o.target}: {why}")
        issued, expires = parse(o.issued), parse(o.expires)
        if clock >= expires: raise Bad("too late")
        if issued > clock + SKEW: raise Bad("signed in the future")
        if expires - issued > timedelta(minutes=self.c["longest_life_minutes"]): raise Bad("this order would live too long")
        return o

    def take(self, o, clock):
        """Write "used" first, act afterwards. A crash in between means: not done, and never done twice."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute("SELECT 1 FROM used WHERE nonce = ? OR proposal_id = ?", (o.nonce, o.proposal_id)).fetchone(): raise Bad("used before")
            if self.db.execute("SELECT count(*) FROM used WHERE time > ?", (stamp(clock - timedelta(hours=1)),)).fetchone()[0] >= self.c["most_per_hour"]: raise Bad("too many actions in this hour, a person must look")
            self.db.execute("INSERT INTO used VALUES (?,?,?,?,?,'started')", (o.nonce, o.proposal_id, stamp(clock), o.action, o.target))
        except BaseException: self.db.execute("ROLLBACK"); raise
        self.db.execute("COMMIT")

    def run(self, raw, clock=None):
        clock = clock or datetime.now(timezone.utc)
        try:
            o = self.check(raw, clock); self.take(o, clock)
        except Exception as e:                                          # also a mistake in our own code: no
            reason = str(e) if isinstance(e, Bad) else f"the check itself broke ({type(e).__name__})"
            try: self.db.execute("INSERT INTO refused (time, reason) VALUES (?,?)", (stamp(clock), reason))
            except sqlite3.Error: reason += ". And the bridge can't write its list, a person must look"
            return "refused: " + reason
        try: result, state = self.hands(o.target, self.c["block_seconds"]), "done"
        except Exception as e: result, state = f"FAILED after it was started ({type(e).__name__}). A person must look. This order will not run again.", "failed"
        self.db.execute("UPDATE used SET state = ? WHERE nonce = ?", (state, o.nonce))
        return f"{state}: {result}"


def config(org_id="sitara"):
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", org_id): raise Bad("no such bank")
    with open(os.path.join(HOME, org_id + ".json"), encoding="utf-8") as f: return json.load(f)


def main():
    p = argparse.ArgumentParser(description="The bridge of Sitara Bank")
    p.add_argument("what", choices=("run", "log")); p.add_argument("file", nargs="?"); p.add_argument("--real", action="store_true"); p.add_argument("--seconds", type=int, choices=range(5, 601), metavar="5..600")
    p.add_argument("--memory", default=os.path.join(HERE, "data", "bridge-sitara.db"))
    a = p.parse_args(); c = config()
    if a.seconds: c["block_seconds"] = a.seconds
    b = Bridge(c, bank_key("sitara"), a.memory, firewall if a.real else paper)
    if a.what == "log":
        for r in b.db.execute("SELECT time, state, action, target, substr(proposal_id, 1, 8) FROM used UNION ALL SELECT time, 'refused', reason, '', '' FROM refused ORDER BY 1"): print(f"{r[0][11:19]}  {r[1]:<8} {r[2]} {r[3]} {r[4]}")
        return
    with open(a.file, "rb") as f: print(b.run(f.read(3000)))


if __name__ == "__main__":
    main()
