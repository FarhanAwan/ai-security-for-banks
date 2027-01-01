"""The worker: takes one job after the other from the queue and files its alert under a case.

    py -X utf8 -m sentinel.cases.worker                 work until the queue is empty
    py -X utf8 -m sentinel.cases.worker --slow 0.05     the same, slowly, so that you can kill it in the middle
    py -X utf8 -m sentinel.cases.worker --stay 5        stay for the night: look again every 5 seconds
    ... --hang-after 200                                stand still after 200 alerts, for the lab: the process lives, the work is dead
    ... --hang-after 200 --timer                        the same with a WRONG sign of life, given by a clock and not by the work

A job moves new -> taken -> done. "taken" is a loan with an end time: if the worker dies, the loan ends and another worker takes the job again.
So a job may be done twice. The keys in the database make the second time harmless.
"""
import argparse
import json
import os
import threading
import time
from datetime import timedelta

from sentinel.cases.pulse import beat, prepare
from sentinel.model import DEFAULT_DB, Alert, now, open_db, parse, stamp, transaction

LOAN = 10               # seconds that a worker may keep a job
MAX_TRIES = 3           # after that the job goes to a person
PAUSE = 0.002           # seconds after each job. Without it a second worker can wait more than 10 seconds for its turn to write, and die of "database is locked"
NAMES = {9000001: "Knocks on closed doors", 9000002: "Request for an admin page"}


def tell(db, org, about, reason):
    """A person must look. The same reason about the same thing is told once, and again if somebody has seen it since."""
    return db.execute("""INSERT INTO notices (org_id, about, reason, time) VALUES (?,?,?,?)
                         ON CONFLICT DO UPDATE SET time = excluded.time, seen_by = NULL WHERE seen_by IS NOT NULL""", (org, about, reason, now())).rowcount


def wake(db, org, case_id):
    """New alerts for a case that somebody has closed: open it again and tell a person. Use it inside a transaction."""
    if db.execute("UPDATE cases SET state = 'open' WHERE org_id = ? AND case_id = ? AND state = 'closed'", (org, case_id)).rowcount:
        tell(db, org, "case " + case_id, "new alerts after the case was closed")


def take(db, org):
    """Borrow the next job: a new one, or one whose worker didn't come back in time."""
    t = now()
    with transaction(db):
        job = db.execute("""SELECT rowid, alert_id, tries FROM queue WHERE org_id = ? AND (state = 'new' OR (state = 'taken' AND taken_until < ?))
                            ORDER BY rowid LIMIT 1""", (org, t)).fetchone()
        if job is None: return None
        if job["tries"] >= MAX_TRIES:
            db.execute("UPDATE queue SET state = 'failed', note = 'given up' WHERE rowid = ?", (job["rowid"],))
            tell(db, org, "alert " + job["alert_id"], f"filing failed {MAX_TRIES} times")
            return "gave up"
        until = stamp(parse(t) + timedelta(seconds=LOAN))
        db.execute("UPDATE queue SET state = 'taken', tries = tries + 1, taken_until = ? WHERE rowid = ?", (until, job["rowid"]))
        return {"alert_id": job["alert_id"], "until": until}


def file_alert(db, org, job):
    """One transaction: the case, the link, the count and "done". Either all of it is true afterwards, or nothing."""
    body = db.execute("SELECT body FROM alerts WHERE org_id = ? AND alert_id = ?", (org, job["alert_id"])).fetchone()["body"]
    a = Alert(**json.loads(body))
    title = f"{NAMES.get(a.rule_id, f'Rule {a.rule_id}')}: {a.src_ip} to {a.dst_ip}"        # our words and checked addresses, no outside text
    with transaction(db):
        fresh = db.execute("INSERT INTO cases VALUES (?,?,?,?,?,?,0,'open','worker') ON CONFLICT (org_id, case_id) DO NOTHING",
                           (org, a.case_key, title, a.severity, a.time, a.time)).rowcount
        new = db.execute("INSERT INTO case_alerts VALUES (?,?,?) ON CONFLICT DO NOTHING", (org, a.case_key, a.alert_id)).rowcount
        if new:         # count only what is really new, and wake a case that was closed too early
            db.execute("""UPDATE cases SET alerts = alerts + 1, severity = min(severity, ?), first_seen = min(first_seen, ?), last_seen = max(last_seen, ?)
                          WHERE org_id = ? AND case_id = ?""", (a.severity, a.time, a.time, org, a.case_key))
            wake(db, org, a.case_key)
        db.execute("UPDATE queue SET state = 'done', taken_until = NULL WHERE org_id = ? AND alert_id = ?", (org, a.alert_id))
    return "opened" if fresh else "joined" if new else "known"


def work(db, org, slow=0.0, wait=True, say=lambda text: None, before_filing=lambda job: None):
    """Until no job is left. Returns how many alerts opened a case, joined one, or were known already."""
    count = {"opened": 0, "joined": 0, "known": 0, "gave up": 0, "error": 0}
    prepare(db); told = 0.0
    while True:
        job = take(db, org)
        if job is None:
            lent = db.execute("SELECT count(*) FROM queue WHERE org_id = ? AND state = 'taken'", (org,)).fetchone()[0]
            if not lent or not wait:
                beat(db, org, "worker", "looked at the queue, nothing to do")       # a quiet night is work too
                return count
            say(f"{lent} job is still lent to a worker that may be dead. Waiting for the end of the loan ..."); time.sleep(1); continue
        if job == "gave up": count["gave up"] += 1; continue
        if slow: time.sleep(slow)
        how = None
        try:
            before_filing(job)
            how = file_alert(db, org, job); count[how] += 1
        except Exception as e:              # this one alert makes trouble. Leave it on loan, go on with the others.
            count["error"] += 1; say(f"alert {job['alert_id'][:8]}: {type(e).__name__}")
        if how and time.monotonic() - told > 1:         # after the work, and at most once a second
            beat(db, org, "worker", f"alert {job['alert_id'][:8]}, {how}"); told = time.monotonic()
        time.sleep(PAUSE)


def hang_after(n):
    """For the lab: the job number n + 1 never ends. No error, no message."""
    seen = []
    def wait(job):
        seen.append(job)
        while len(seen) > n: time.sleep(1)
    return wait


def timer(path, org):
    """WRONG on purpose: a second thread that says "alive" by the clock. It goes on when the work has stopped."""
    db = open_db(path)
    while True: beat(db, org, "worker", "the clock ticked"); time.sleep(5)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB); p.add_argument("--slow", type=float, default=0.0)
    p.add_argument("--stay", type=float, metavar="SECONDS"); p.add_argument("--hang-after", type=int, metavar="ALERTS"); p.add_argument("--timer", action="store_true")
    a = p.parse_args()
    db = open_db(a.db); prepare(db)
    print(f"worker {os.getpid()} starts", flush=True)
    if a.timer: threading.Thread(target=timer, args=(a.db, a.org), daemon=True).start()
    trouble = {"before_filing": hang_after(a.hang_after)} if a.hang_after is not None else {}
    try:
        while True:
            t = time.time()
            c = work(db, a.org, a.slow, say=lambda text: print(text, flush=True), **trouble)
            if a.stay is None or any(c.values()): print(f"queue empty after {time.time() - t:.1f} s: " + ", ".join(f"{n} {k}" for k, n in c.items() if n or k in ("opened", "joined")), flush=True)
            if a.stay is None: break
            time.sleep(a.stay)
    except KeyboardInterrupt: print("worker stopped by hand")
