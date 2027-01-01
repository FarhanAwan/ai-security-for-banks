"""A sign of life for each part of Sentinel, and a watcher that stands outside of them.

    py -X utf8 -m sentinel.cases.pulse          look once. A scheduler on ANOTHER machine starts this every minute. Exit code 1: somebody is silent

A worker that has died can't say so, and an empty list looks like a quiet night. So each part writes down when it last FINISHED something,
and this program asks: is that too long ago? "I looked, and there was nothing to do" is finished work too. Without it every quiet night rings.
"""
import argparse
import os
import sqlite3
import sys

from sentinel.model import DEFAULT_DB, now, parse, transaction

LIMITS = {"worker": 60, "sweep": 35 * 60}       # seconds of silence before we ring. The sweep starts every 15 minutes: time for two rounds, and a little more
AHEAD = 5                                       # a sign may come from the future by this many seconds. More means: one of the clocks is wrong
TABLE = """CREATE TABLE IF NOT EXISTS heartbeats (      -- one row per part and minute, so a day is at most 1,440 rows for each part
  org_id TEXT NOT NULL, part TEXT NOT NULL, minute TEXT NOT NULL, first TEXT NOT NULL, last TEXT NOT NULL,
  did TEXT NOT NULL,                                    -- what it finished last
  oldest_open TEXT,                                     -- since when does the oldest open case wait?
  PRIMARY KEY (org_id, part, minute))"""


def prepare(db):
    """Safe to run again and again. A database from before this table gets it here, and keeps all its rows."""
    db.execute(TABLE)


def beat(db, org, part, did, at=None):
    """Call this AFTER the work is committed. A crash in between makes the sign too old, never too young: a mistake rings, it doesn't hide."""
    at = at or now()
    db.execute("""INSERT INTO heartbeats VALUES (?,?,?,?,?,?,(SELECT min(first_seen) FROM cases WHERE org_id = ? AND state <> 'closed'))
                  ON CONFLICT (org_id, part, minute) DO UPDATE SET last = excluded.last, did = excluded.did, oldest_open = excluded.oldest_open""",
               (org, part, at[:16], at, at, did, org))


def last_sign(db, org, part):
    return db.execute("SELECT * FROM heartbeats WHERE org_id = ? AND part = ? ORDER BY minute DESC LIMIT 1", (org, part)).fetchone()


def length(seconds):
    s = int(seconds)
    return f"{s} s" if s < 120 else f"{s // 60} min" if s < 7200 else f"{s // 3600} h {s % 3600 // 60} min"


def state(db, org, part, at):
    """(is it alive?, the sentence for a person)"""
    r = last_sign(db, org, part)
    if r is None: return False, "never gave a sign"
    age = (parse(at) - parse(r["last"])).total_seconds()
    if age < -AHEAD: return False, f"its last sign lies {length(-age)} in the future: one of the clocks is wrong"
    text = f"last sign {length(max(age, 0))} ago, limit {length(LIMITS[part])}. It finished: {r['did']}"
    return age <= LIMITS[part], text


def look(path, org, at=None):
    """Returns (part, alive, sentence) for each part. If we can't look at all, that is an alarm too, never "all fine"."""
    at = at or now()
    if not os.path.exists(path): return [("database", False, "it is not there")]       # connect() would make an empty one and find no trouble in it
    db = sqlite3.connect(path, timeout=10, isolation_level=None); db.row_factory = sqlite3.Row
    try:
        prepare(db)
        answers = [(part, *state(db, org, part, at)) for part in LIMITS]
        with transaction(db):       # for the morning: the message, once per silence, and our own sign of life
            for part, alive, text in answers:
                if not alive:
                    r = last_sign(db, org, part)
                    db.execute("INSERT INTO notices (org_id, about, reason, time) VALUES (?,?,?,?) ON CONFLICT DO NOTHING", (org, f"{part} since {r['last'] if r else 'ever'}", "no sign of life", at))
            beat(db, org, "watcher", f"looked, {sum(not a for _, a, _ in answers)} silent", at)
        return answers
    except sqlite3.Error as e:
        return [("database", False, f"it can't be read ({type(e).__name__})")]
    finally: db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB)
    a = p.parse_args()
    answers = look(a.db, a.org)
    for part, alive, text in answers: print(f"{part:<9} {'alive ' if alive else 'SILENT'}  {text}")
    silent = [part for part, alive, _ in answers if not alive]
    if silent: print(f"\nMESSAGE TO THE PERSON ON CALL ({a.org}): no sign of life: {', '.join(silent)}. An empty list means nothing now.")
    sys.exit(1 if silent else 0)
