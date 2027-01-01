"""Lesson 31: 420 invented laptops of Sitara Bank. "All of them are encrypted." Can you prove it for one of them, on one day?

    py -X utf8 fleet.py make               the database run/fleet.db: laptops, their daily reports, the recovery keys
    py -X utf8 fleet.py claim              the easy sum, and the honest one
    py -X utf8 fleet.py list               every laptop that can't be proven today, with the reason
    py -X utf8 fleet.py lost LT-0147 --at 2027-01-14T18:40     the page for the morning after
    py -X utf8 fleet.py delete LT-0147     what a tidy colleague does with a lost laptop. Look at the proof again after it

Everything is invented. The time of this lab is always 14 January 2027, 20:00. Standard library only.
"""
import argparse
import random
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

DB = Path(__file__).resolve().parent / "run" / "fleet.db"
NOW = datetime(2027, 1, 14, 20, 0)
FRESH = 3                                             # a report older than this many days proves nothing about today
SCHEMA = """
CREATE TABLE laptops (laptop TEXT PRIMARY KEY, team TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'in use');
CREATE TABLE reports (laptop TEXT NOT NULL REFERENCES laptops ON DELETE CASCADE, at TEXT NOT NULL,
                      percent INTEGER NOT NULL, protection TEXT NOT NULL, pin INTEGER NOT NULL, key_id TEXT NOT NULL, PRIMARY KEY (laptop, at));
CREATE TABLE keys (laptop TEXT NOT NULL REFERENCES laptops ON DELETE CASCADE, key_id TEXT NOT NULL, stored_at TEXT NOT NULL, PRIMARY KEY (laptop, key_id));
"""


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M")


def connect(path=DB):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def make(path=DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    dice, db = random.Random(31), connect(path)
    db.executescript(SCHEMA)
    names = [f"LT-{n:04d}" for n in range(1, 421)]
    special = dice.sample([n for n in names if n not in ("LT-0147", "LT-0212", "LT-0305")], 20)
    silent, stale, paused, half, no_key, wrong_clock = special[:3], special[3:8], special[8:11] + ["LT-0212"], special[11:13], special[13:19], special[19:]
    for name in names:
        db.execute("INSERT INTO laptops (laptop, team) VALUES (?, ?)", (name, dice.choice(["branch visits", "sales", "audit", "IT", "cash machine service"])))
        key_id = f"{dice.randrange(16**8):08x}"
        db.execute("INSERT INTO keys VALUES (?, ?, ?)", (name, key_id if name not in no_key else "0" * 8, "2026-09-01T10:00"))
        if name in silent:
            continue
        last = NOW - timedelta(days=dice.randrange(9, 40) if name in stale else 0, hours=2, minutes=dice.randrange(600))
        for day in range(20):
            percent, protection = 100, "on"
            if name in half: percent = 41
            if name in paused and day < 2: protection = "suspended"
            db.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?)", (name, stamp(last - timedelta(days=day)), percent, protection, int(name not in paused), key_id))
        if name in wrong_clock:
            db.execute("UPDATE reports SET at = '2031' || substr(at, 5) WHERE laptop = ?", (name,))
    db.execute("DELETE FROM reports WHERE laptop = 'LT-0305' AND at >= '2027-01-14'")
    db.execute("INSERT INTO reports SELECT laptop, '2027-01-14T19:25', percent, protection, pin, key_id FROM reports WHERE laptop = 'LT-0305' ORDER BY at DESC LIMIT 1")
    db.commit()
    return db


LATEST = """
SELECT l.laptop, l.team, l.status, r.at, r.percent, r.protection, r.pin, r.key_id,
       EXISTS (SELECT 1 FROM keys k WHERE k.laptop = l.laptop AND k.key_id = r.key_id) AS key_here
FROM laptops l
LEFT JOIN (SELECT *, ROW_NUMBER() OVER (PARTITION BY laptop ORDER BY at DESC) AS n FROM reports WHERE at <= ?) r ON r.laptop = l.laptop AND r.n = 1
"""


def proof(row, at):
    """Reasons why this laptop is not proven at this moment. An empty list is the proof."""
    _, _, _, last, percent, protection, _, _, key_here = row
    if last is None:
        return ["no report before this moment"]
    why = []
    age = at - datetime.fromisoformat(last)
    if age > timedelta(days=FRESH): why.append(f"last report is {age.days} days old")
    if percent < 100: why.append(f"only {percent}% of the disk is encrypted")
    if protection != "on": why.append("protection was suspended: the key lay open on the disk")
    return why


def look(db, at=NOW):
    return [(row, proof(row, at)) for row in db.execute(LATEST + " ORDER BY l.laptop", (stamp(at),))]


def claim(db):
    easy = db.execute("SELECT count(DISTINCT laptop), count(DISTINCT CASE WHEN percent = 100 THEN laptop END) FROM reports").fetchone()
    print(f"the easy sum:    {easy[1]} of {easy[0]} laptops that reported are encrypted = {easy[1] / easy[0]:.1%}")
    rows = look(db)
    good = sum(not why for _, why in rows)
    print(f"the honest one:  {good} of {len(rows)} laptops that we own are proven today = {good / len(rows):.1%}")
    print(f"and for {sum(not why and not r[-1] for r, why in rows)} of the proven ones the bank has no recovery key that fits")


def lost(db, laptop, at):
    if at > NOW:                                      # a report with a wrong clock would become a proof
        raise ValueError(f"the loss can't be later than now, {stamp(NOW)}")
    row = next(iter(db.execute(LATEST + " WHERE l.laptop = ?", (stamp(at), laptop))), None)
    if row is None:
        print(f"{laptop}: not in our list. No team, no report, no key: nothing can be proven")
        return None
    why = proof(row, at)
    print(f"LOST LAPTOP {laptop}, team {row[1]}, lost about {at:%d %b %H:%M}\n")
    print(f"1. THE PROOF: {'NOT PROVEN. Treat the data as read' if why else 'PROVEN at the last report before the loss'}")
    if row[3]:
        print(f"   last report {row[3]}: {row[4]}% encrypted, protection {row[5]}, PIN at the start: {'yes' if row[6] else 'no'}")
    for reason in why:
        print("   - " + reason)
    if not why and row[6]:
        print("   it covers a laptop that was switched off. On or asleep, only the lock screen stood between a stranger and the data")
    elif not why:
        print("   it covers the disk alone. There is no PIN: with the whole laptop, the disk opens by itself and only the Windows password is left")
    later = db.execute("SELECT at FROM reports WHERE laptop = ? AND at > ? AND at <= ? ORDER BY at", (laptop, stamp(at), stamp(NOW))).fetchall()
    print("\n2. SINCE THEN: " + (f"IT REPORTED AGAIN at {later[-1][0]}. Somebody has switched it on, and it is on a network" if later else "silence"))
    ahead = db.execute("SELECT count(*) FROM reports WHERE laptop = ? AND at > ?", (laptop, stamp(NOW))).fetchone()[0]
    if ahead:
        print(f"   ! {ahead} reports carry a time in the future. Its clock is wrong: nobody can say when it really spoke")
    print("\n3. TONIGHT")
    for line in ("end all sessions of the owner and change the password", "block the laptop's certificate at the VPN and the mail", "ask the owner: on, asleep or off? Was a PIN or a password written on it?",
                 "set the status to 'lost'. Do NOT delete the laptop from the list"):
        print("   [ ] " + line)
    if not row[3]:
        print("   ! no usable report says which recovery key this laptop needs. Look into the safe by hand")
    elif not row[-1]:
        print("   ! the bank has no recovery key that fits: if it is found, nobody here can open it without the chip")
    return why


def moment(text):
    """A time of this lab: local, without a zone. --at is typed by somebody in a hurry."""
    at = datetime.fromisoformat(text)
    if at.tzinfo or len(text) < 16:
        raise argparse.ArgumentTypeError("day and time, please, like 2027-01-14T18:40")
    return at


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["make", "claim", "list", "lost", "delete"])
    p.add_argument("laptop", nargs="?", type=lambda text: text.strip().upper())
    p.add_argument("--at", type=moment, help="only for lost: the time of the loss")
    a = p.parse_args()
    if (a.what == "lost") != (a.at is not None):      # without it, a report from after the loss could count as the proof
        p.error("lost needs --at, the time of the loss. The other commands always look at now")
    if a.what == "make":
        db = make()
        print("run/fleet.db: {} laptops, {} reports, {} keys".format(*(db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("laptops", "reports", "keys"))))
        return
    if not DB.exists():
        sys.exit("First: py -X utf8 fleet.py make")
    db = connect()
    if a.what == "claim":
        claim(db)
    elif a.what == "list":
        bad = [(r, why) for r, why in look(db) if why]
        for r, why in bad:
            print(f"{r[0]}  {r[1]:<22}{'; '.join(why)}")
        print(f"{len(bad)} laptops")
    elif not a.laptop:
        sys.exit("Which laptop?")
    elif a.what == "lost":
        try:
            lost(db, a.laptop, a.at)
        except ValueError as e:
            sys.exit(str(e))
    elif a.what == "delete":
        gone = db.execute("DELETE FROM laptops WHERE laptop = ?", (a.laptop,)).rowcount
        db.commit()
        if not gone:
            sys.exit(f"{a.laptop}: not in our list. Nothing was deleted")
        print(f"{a.laptop} is gone from the list, and with it:", ", ".join(f"{db.execute(f'SELECT count(*) FROM {t} WHERE laptop = ?', (a.laptop,)).fetchone()[0]} {t} left" for t in ("reports", "keys")))


if __name__ == "__main__":
    main()
