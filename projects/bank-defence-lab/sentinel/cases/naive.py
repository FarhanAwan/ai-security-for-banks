"""Two workers that look right, and ours. All three crash at every 100th alert and are started again. How many alerts are counted at the end?

    py -X utf8 -m sentinel.cases.naive

The crash is an exception here, always at the same place. kill_test.py kills a real process.
"""
from collections import Counter

from sentinel.cases.worker import work
from sentinel.door.door import run
from sentinel.door.hostile import CLOCK, SAMPLES
from sentinel.model import open_db, parse


class Crash(BaseException):
    """Not an Exception, so that no part of the program can catch it by accident."""


def next_job(db): return db.execute("SELECT * FROM queue JOIN alerts USING (org_id, alert_id) WHERE state = 'new' ORDER BY queue.rowid LIMIT 1").fetchone()
def done(db, job): db.execute("UPDATE queue SET state = 'done' WHERE alert_id = ?", (job["alert_id"],))
def count(db, job): db.execute("INSERT INTO cases VALUES (?,?,?,2,?,?,1,'open','worker') ON CONFLICT DO UPDATE SET alerts = alerts + 1", (job["org_id"], job["case_key"], "x", job["time"], job["time"]))


def done_first(db, crash):          # "take it off the list, then do it"
    while job := next_job(db): done(db, job); crash(); count(db, job)


def count_first(db, crash):         # "do it, then take it off the list"
    while job := next_job(db): count(db, job); crash(); done(db, job)


def ours(db, crash):                # a loan, a key, and one transaction
    db.execute("UPDATE queue SET taken_until = '2000' WHERE state = 'taken'")       # don't wait 10 seconds for the old loan
    work(db, "sitara", before_filing=lambda job: crash())


def play(worker):
    db = open_db(":memory:")
    with open(SAMPLES, "rb") as f: run(db, f, "suricata-hq", parse(CLOCK))
    steps, starts = Counter(), 0
    def crash():
        steps["n"] += 1
        if steps["n"] % 100 == 0: raise Crash
    while True:
        starts += 1
        try: worker(db, crash); break
        except Crash: pass
    return starts - 1, db.execute("SELECT sum(alerts) FROM cases").fetchone()[0]


if __name__ == "__main__":
    print("512 alerts wait in the queue.")
    for name, worker in (("done first, then count", done_first), ("count first, then done", count_first), ("ours", ours)):
        crashes, total = play(worker)
        print(f"  {name:<24} {crashes} crashes   {total} counted   " + ("right" if total == 512 else f"{abs(512 - total)} {'lost' if total < 512 else 'counted twice'}"))
