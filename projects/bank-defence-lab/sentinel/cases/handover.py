"""The morning handover: one page for the person who comes at 8:00, made from the database and from nobody's memory.

    py -X utf8 -m sentinel.cases.handover                                the last 12 hours
    py -X utf8 -m sentinel.cases.handover --since 2026-12-31T20:00       since the last handover, in the time of the bank

It only reads. It needs no worker and no model, so it is also true after a night in which everything stopped. Exit code 1: the numbers don't add up.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from sentinel.cases.pulse import LIMITS, length, prepare, state
from sentinel.door.door import show
from sentinel.model import DEFAULT_DB, now, open_db, parse, stamp

BANK = timezone(timedelta(hours=5), "Karachi")      # Pakistan has one time all year
WATCHER = 5 * 60                                    # the watcher looks every minute. If it was silent for longer, that stands on the page too

IN_CASE = "SELECT 1 FROM case_alerts x JOIN cases c ON c.org_id = x.org_id AND c.case_id = x.case_id WHERE x.org_id = a.org_id AND x.alert_id = a.alert_id"
JOB = "SELECT count(*) FROM alerts a JOIN queue q ON q.org_id = a.org_id AND q.alert_id = a.alert_id WHERE a.org_id = ? AND a.received >= ? AND a.received < ? AND "
# Each part has its own question. One CASE ... ELSE over all rows would always add up, also when something is wrong.
PARTS = {
    "closed": JOB + f"q.state = 'done' AND EXISTS ({IN_CASE}) AND NOT EXISTS ({IN_CASE} AND c.state <> 'closed')",
    "open": JOB + f"q.state = 'done' AND EXISTS ({IN_CASE} AND c.state <> 'closed')",
    "not read yet": JOB + "q.state IN ('new', 'taken')",
    "given up": JOB + "q.state = 'failed'",
    "refused": "SELECT count(*) FROM refusals a WHERE a.org_id = ? AND a.received >= ? AND a.received < ?",
}
# A small case is not listed if an OPEN case of the sweep holds all its alerts.
OPEN = """
SELECT c.*, (SELECT reason FROM notices n WHERE n.org_id = c.org_id AND n.about = 'case ' || c.case_id AND n.seen_by IS NULL ORDER BY time DESC LIMIT 1) AS why,
       c.opened_by <> 'sweep' AND NOT EXISTS (
         SELECT 1 FROM case_alerts x WHERE x.org_id = c.org_id AND x.case_id = c.case_id AND NOT EXISTS (
           SELECT 1 FROM case_alerts y JOIN cases s ON s.org_id = y.org_id AND s.case_id = y.case_id
           WHERE s.opened_by = 'sweep' AND s.state <> 'closed' AND y.org_id = x.org_id AND y.alert_id = x.alert_id)) AS covered
FROM cases c WHERE org_id = ? AND state <> 'closed' ORDER BY severity, alerts DESC, case_id"""
# The reason must be newer than the last new alert that opened the case again. An old reason knows nothing of the new alerts.
CLOSED = """
SELECT c.case_id, c.title, c.alerts, f.made_by, f.verdict, f.time, f.body
FROM cases c LEFT JOIN findings f ON f.org_id = c.org_id AND f.finding_id = (
  SELECT finding_id FROM findings g WHERE g.org_id = c.org_id AND g.case_id = c.case_id AND g.time > coalesce((
    SELECT max(time) FROM notices n WHERE n.org_id = c.org_id AND n.about = 'case ' || c.case_id AND n.reason = 'new alerts after the case was closed'), '')
  ORDER BY time DESC, finding_id LIMIT 1)
WHERE c.org_id = ? AND c.state = 'closed' ORDER BY f.time, c.case_id"""
# The time between the end of one sign and the start of the next one, for each part.
GAPS = """
SELECT part, before, first FROM (
  SELECT part, first, LAG(last) OVER (PARTITION BY part ORDER BY minute) AS before FROM heartbeats WHERE org_id = ? AND first < ?)
WHERE before IS NOT NULL AND first >= ? ORDER BY before"""


def clock(text): return parse(text).astimezone(BANK).strftime("%d %b %H:%M")


def collect(db, org, since, to):
    """Everything that the page needs, read in ONE transaction: a worker that is busy at this moment can't move an alert from one number to the other."""
    prepare(db)
    db.execute("BEGIN")
    try:
        window = (org, since, to)
        d = {"org": org, "since": since, "to": to}
        d["came"] = sum(db.execute(f"SELECT count(*) FROM {t} WHERE org_id = ? AND received >= ? AND received < ?", window).fetchone()[0] for t in ("alerts", "refusals"))
        d["parts"] = {name: db.execute(sql, window).fetchone()[0] for name, sql in PARTS.items()}
        d["adds_up"] = d["came"] == sum(d["parts"].values())
        rows = [dict(r) for r in db.execute(OPEN, (org,))]                      # all that is open, also from the week before. Work has no night
        d["open"], d["covered"] = [r for r in rows if not r["covered"]], [r for r in rows if r["covered"]]
        closed = [dict(r) for r in db.execute(CLOSED, (org,))]
        d["no_reason"] = [r for r in closed if r["verdict"] in (None, "unsure")]
        d["closed"] = [r for r in closed if r not in d["no_reason"] and since <= r["time"] < to]
        d["waiting"] = db.execute("SELECT count(*) FROM queue WHERE org_id = ? AND state IN ('new', 'taken')", (org,)).fetchone()[0]
        d["refused"] = [tuple(r) for r in db.execute("SELECT reason, count(*) FROM refusals WHERE org_id = ? AND received >= ? AND received < ? GROUP BY reason ORDER BY 2 DESC, 1", window)]
        d["notices"] = [tuple(r) for r in db.execute("SELECT reason, count(*) FROM notices WHERE org_id = ? AND time >= ? AND time < ? AND seen_by IS NULL GROUP BY reason ORDER BY 1", window)]
        d["now"] = [(part, *state(db, org, part, to)) for part in LIMITS]
        limits = {**LIMITS, "watcher": WATCHER}
        d["gaps"] = [(r["part"], r["before"], r["first"]) for r in db.execute(GAPS, (org, to, since)) if (parse(r["first"]) - parse(r["before"])).total_seconds() > limits.get(r["part"], 60)]
        r = db.execute("SELECT max(last) FROM heartbeats WHERE org_id = ? AND part = 'watcher'", (org,)).fetchone()[0]
        d["watcher"] = (r, r is not None and (parse(to) - parse(r)).total_seconds() <= WATCHER)
        return d
    finally: db.execute("ROLLBACK")         # nothing was written


def page(d):
    """Open things first, numbers last. Each sentence has a case number or a name, so that somebody can look it up."""
    out = [f"HANDOVER {d['org']}   {clock(d['since'])} to {clock(d['to'])} ({BANK})", "", "1. LOOK AT THIS FIRST"]
    first = []
    if not d["adds_up"]: first.append(f"THE NUMBERS DON'T ADD UP: {d['came']} came in, and {sum(d['parts'].values())} are explained. Trust no list below until you know why.")
    first += [f"{part} is SILENT: {text}" for part, alive, text in d["now"] if not alive]
    if not d["watcher"][1]: first.append("nobody watches: the watcher " + (f"last looked at {clock(d['watcher'][0])}" if d["watcher"][0] else "has never looked"))
    if d["waiting"]: first.append(f"{d['waiting']} alerts are in the queue, and nobody has read them")
    first += [f"case {r['case_id'][:8]} is closed without a reason ({r['alerts']} alerts): {r['title']}" for r in d["no_reason"]]
    first += [f"case {r['case_id'][:8]}, severity 1: {r['title']}" for r in d["open"] if r["severity"] == 1]
    out += [f"   - {x}" for x in first or ["nothing special"]]
    out += ["", f"2. STILL OPEN: {len(d['open'])}"]
    for r in d["open"]:
        who = f"a person must decide ({r['why'] or 'asked before'})" if r["state"] == "waiting_for_person" else "nobody has it yet" + (f" ({r['why']})" if r["why"] else "")
        out.append(f"   {r['case_id'][:8]}  severity {r['severity']}, {r['alerts']:3} alerts, since {clock(r['first_seen'])}  {r['title']}\n             {who}")
    if d["covered"]: out.append(f"   and {len(d['covered'])} small ones whose alerts are all in an open case of the sweep")
    out += ["", f"3. CLOSED: {len(d['closed'])}"]
    out += [f"   {r['case_id'][:8]}  {r['alerts']:3} alerts, {'A REAL ATTACK, ' if r['verdict'] == 'attack' else ''}by {r['made_by']} at {clock(r['time'])}: {show(json.loads(r['body'])['claim'])}" for r in d["closed"]]
    out += ["", "4. NOT DONE, NOT READ, NOT SEEN"]
    missing = [f"{n} x {reason}" for reason, n in d["notices"]] + [f"{n} lines refused at the door: {reason}" for reason, n in d["refused"]]
    if d["parts"]["given up"]: missing.append(f"{d['parts']['given up']} alerts given up after several tries")
    missing += [f"{part}: no sign of life from {clock(a)} to {clock(b)} ({length((parse(b) - parse(a)).total_seconds())})" for part, a, b in d["gaps"]]
    out += [f"   - {x}" for x in missing or ["nothing"]]
    out += ["", "5. THE COUNT", f"   {d['came']} came in = " + " + ".join(f"{n} {name}" for name, n in d["parts"].items()) + ("" if d["adds_up"] else "   WRONG")]
    out += ["", f"Taken over by: ____________  at: ______   The next one starts with: --since {d['to']}"]
    return "\n".join(out)


def moment(text):
    """A time of the bank ("2026-12-31T20:00"), or one of our own UTC stamps from the page before."""
    t = datetime.fromisoformat(text)
    return stamp(t if t.tzinfo else t.replace(tzinfo=BANK))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB); p.add_argument("--since", type=moment)
    a = p.parse_args()
    if not os.path.exists(a.db): sys.exit(f"{a.db} is not there. No database is not a quiet night.")       # open_db would make an empty one
    to = now()
    d = collect(open_db(a.db), a.org, a.since or stamp(parse(to) - timedelta(hours=12)), to)
    print(page(d))
    sys.exit(0 if d["adds_up"] else 1)
