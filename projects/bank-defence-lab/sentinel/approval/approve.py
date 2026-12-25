"""A person decides about exactly one proposal, and only then an order is signed.

    $s = py -X utf8 sentinel/tenants/signin.py saba             sign in as the approver (PowerShell keeps the token in $s)
    py -X utf8 -m sentinel.approval.approve $s list
    py -X utf8 -m sentinel.approval.approve $s show d8f133fd    read what you would allow
    py -X utf8 -m sentinel.approval.approve $s yes d8f133fd     allow exactly this. Writes a signed order to sentinel/data/orders/
    py -X utf8 -m sentinel.approval.approve $s no d8f133fd
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from sentinel.model import HERE, Approval, Bad, Order, Proposal, canonical, open_db, parse, stamp, transaction
from sentinel.tenants import signin
from sentinel.triage.samples import DB

ORDER_LIFE = timedelta(minutes=10)              # an order that waits longer is dead, and somebody must decide again
UNKNOWN = "no such proposal"                    # the same words for foreign and missing (lesson 21)
WHAT_IT_DOES = {"block_address": "The firewall drops everything that this machine sends, for some minutes. Whoever works there can't work.",
                "watch_address": "Record more about this machine. Nothing changes for the person there.", "isolate_machine": "The machine is cut off until somebody connects it again."}
LOG = """CREATE TABLE IF NOT EXISTS decision_log (id INTEGER PRIMARY KEY, time TEXT NOT NULL, org_id TEXT NOT NULL, person TEXT NOT NULL, what TEXT NOT NULL, about TEXT NOT NULL, outcome TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS log_no_change BEFORE UPDATE ON decision_log BEGIN SELECT RAISE(ABORT, 'the log only grows'); END;
CREATE TRIGGER IF NOT EXISTS log_no_delete BEFORE DELETE ON decision_log BEGIN SELECT RAISE(ABORT, 'the log only grows'); END;"""


def bank_key(org_id, make=False, folder=os.path.join(HERE, "data", "keys")):
    """One secret for each bank, known to the desk and to that bank's bridge. Kept out of git."""
    path = os.path.join(folder, org_id + ".key")
    if make and not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        with open(path, "x") as f: f.write(secrets.token_hex(32))
    with open(path) as f: return bytes.fromhex(f.read())


def seal(body: bytes, key: bytes) -> str: return hmac.new(key, body, hashlib.sha256).hexdigest()


def load(db, org_id, start):
    """The proposal of MY bank whose number starts like this. Its content must still fit its number."""
    if not re.fullmatch(r"[0-9a-f]{8,64}", start): raise Bad(UNKNOWN)
    rows = db.execute("SELECT proposal_id, body FROM proposals WHERE org_id = ? AND substr(proposal_id, 1, ?) = ?", (org_id, len(start), start)).fetchall()
    if len(rows) != 1: raise Bad(UNKNOWN)
    p = Proposal(**json.loads(rows[0]["body"]))
    if p.proposal_id != rows[0]["proposal_id"] or p.org_id != org_id: raise Bad("the proposal was changed after it was made")
    return p


def decide(db, caller, start, decision, clock=None, key=None, people=signin.PEOPLE):
    """Returns the signed Order for a yes, None for a no. Every try is written down, also the refused ones."""
    person, org_id, role = caller; clock = clock or datetime.now(timezone.utc)
    db.executescript(LOG)
    def note(outcome): db.execute("INSERT INTO decision_log (time, org_id, person, what, about, outcome) VALUES (?,?,?,?,?,?)", (stamp(clock), org_id, person, decision, start[:64] if re.fullmatch(r"[0-9a-f]+", start) else "?", outcome))
    try:
        if people.get(person) != (org_id, role): raise Bad("your role has changed, sign in again")      # the token is some hours old. Ask the sign-in service what is true now
        if role != "approver": raise Bad("your role can't decide this")
        p = load(db, org_id, start)
        if p.made_by == person: raise Bad("nobody approves their own proposal")
        if clock >= parse(p.expires): raise Bad("the proposal is too old, look at the case again")
        a = Approval(org_id, p.proposal_id, person, decision, stamp(clock))
        order = None
        with transaction(db):                                   # decision, order and record: all or nothing
            if db.execute("SELECT 1 FROM approvals WHERE org_id = ? AND proposal_id = ?", (org_id, p.proposal_id)).fetchone(): raise Bad("somebody has already decided")
            db.execute("INSERT INTO approvals VALUES (?,?,?,?,?)", (a.org_id, a.proposal_id, a.approver, a.decision, a.time))
            if decision == "yes":
                plain = Order(org_id, p.proposal_id, p.action, p.target, person, stamp(clock), stamp(min(clock + ORDER_LIFE, parse(p.expires))), secrets.token_hex(16))
                order = Order(**{**plain.as_dict(), "signature": seal(plain.body(), key or bank_key(org_id, make=True))})
                db.execute("INSERT INTO orders VALUES (?,?,?,?,?)", (org_id, p.proposal_id, order.nonce, order.issued, canonical(order.as_dict())))
            note("order signed" if order else "no")
        return order
    except Bad as e:
        note(f"refused: {e}")
        raise


def envelope(order): return order.body() + b"\n" + order.signature.encode()          # line 1: the exact bytes that were signed. Line 2: the seal


def main():
    p = argparse.ArgumentParser(description="The approval desk")
    p.add_argument("token"); p.add_argument("what", choices=("list", "show", "yes", "no", "log")); p.add_argument("number", nargs="?", default=""); p.add_argument("--db", default=DB)
    a = p.parse_args()
    try: caller = signin.read(a.token)
    except signin.NotSignedIn as e: raise SystemExit(f"refused: {e}") from None
    person, org_id, role = caller; db = open_db(a.db); db.executescript(LOG)
    print(f"[{person}, {role}, bank: {org_id}]", flush=True)
    try:
        if a.what == "list":
            for r in db.execute("SELECT p.proposal_id, p.body, a.decision FROM proposals p LEFT JOIN approvals a ON a.org_id = p.org_id AND a.proposal_id = p.proposal_id WHERE p.org_id = ? ORDER BY p.created", (org_id,)):
                q = json.loads(r["body"]); print(f"{r['proposal_id'][:8]}  {q['action']} {q['target']:<14} until {q['expires'][11:16]} UTC  {r['decision'] or 'waits for a person'}")
        elif a.what == "log":
            for r in db.execute("SELECT * FROM decision_log WHERE org_id = ? ORDER BY id", (org_id,)): print(f"{r['time'][11:19]}  {r['person']:<7} {r['what']:<4} {r['about'][:8]:<9} {r['outcome']}")
        elif a.what == "show":
            q = load(db, org_id, a.number)
            print(f"fingerprint  {q.proposal_id}\nbank         {q.org_id}\naction       {q.action}\ntarget       {q.target}\nreason       {q.reason}\nmade by      {q.made_by}\nvalid until  {q.expires}\neffect       {WHAT_IT_DOES[q.action]}")
        else:
            order = decide(db, caller, a.number, a.what)
            if order is None: return print("no. Nothing will happen, and nobody can turn this into a yes later.")
            path = os.path.join(HERE, "data", "orders", order.proposal_id[:8] + ".order"); os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f: f.write(envelope(order))
            print(f"signed: {order.action} {order.target}, once, until {order.expires[11:19]} UTC\n{os.path.relpath(path).replace(os.sep, '/')}")
    except Bad as e: raise SystemExit(f"refused: {e}") from None


if __name__ == "__main__":
    main()
