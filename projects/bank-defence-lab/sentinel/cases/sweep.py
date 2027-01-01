"""The sweep: looks at one whole day at once and finds what no single alert shows. Start it by a clock, for example every 15 minutes.

    py -X utf8 -m sentinel.cases.sweep --day 2026-12-25
"""
import argparse

from datetime import timedelta

from sentinel.cases.pulse import beat, prepare
from sentinel.cases.worker import tell, wake
from sentinel.model import DEFAULT_DB, digest, now, open_db, parse, stamp, transaction

MANY = 5        # one sender, the same door, on this many machines
PATIENCE = 60   # seconds that a job may wait before we say that nobody takes it

PATTERN = """
SELECT src_ip, dst_port, count(DISTINCT dst_ip) AS machines, min(time) AS first, max(time) AS last
FROM alerts
WHERE org_id = ? AND substr(time, 1, 10) = ?
GROUP BY src_ip, dst_port
HAVING count(DISTINCT dst_ip) >= ?
ORDER BY src_ip, dst_port"""


def sweep(db, org, day):
    """Returns the cases that this sweep opened. A second sweep over the same day opens nothing, but adds late alerts."""
    opened = []
    with transaction(db):
        for r in db.execute(PATTERN, (org, day, MANY)).fetchall():
            case_id = digest([org, "one door on many machines", r["src_ip"], r["dst_port"], day])
            title = f"One door on many machines: {r['src_ip']} tried port {r['dst_port']} on {r['machines']} machines"
            if db.execute("INSERT INTO cases VALUES (?,?,?,1,?,?,0,'open','sweep') ON CONFLICT DO NOTHING", (org, case_id, title, r["first"], r["last"])).rowcount:
                opened.append(title)
            late = db.execute("""INSERT INTO case_alerts SELECT org_id, ?, alert_id FROM alerts
                          WHERE org_id = ? AND substr(time, 1, 10) = ? AND src_ip = ? AND dst_port = ? ON CONFLICT DO NOTHING""",
                       (case_id, org, day, r["src_ip"], r["dst_port"])).rowcount
            db.execute("""UPDATE cases SET title = ?, first_seen = ?, last_seen = ?, alerts = (SELECT count(*) FROM case_alerts c WHERE c.org_id = cases.org_id AND c.case_id = cases.case_id)
                          WHERE org_id = ? AND case_id = ?""", (title, r["first"], r["last"], org, case_id))
            if late: wake(db, org, case_id)         # the attack goes on after somebody closed the case
    return opened


def stuck(db, org):
    """The safety net: jobs that no worker has finished. If the worker is off, nothing else would say so."""
    since = stamp(parse(now()) - timedelta(seconds=PATIENCE))
    n = db.execute("""SELECT count(*) FROM queue q JOIN alerts a USING (org_id, alert_id)
                      WHERE org_id = ? AND ((q.state = 'new' AND a.received < ?) OR (q.state = 'taken' AND q.taken_until < ?))""", (org, since, since)).fetchone()[0]
    if n: tell(db, org, f"queue {now()[:13]}", "alerts wait and no worker takes them")
    return n


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB); p.add_argument("--day", default=now()[:10])
    a = p.parse_args()
    db = open_db(a.db)
    found = sweep(db, a.org, a.day)
    print(f"sweep over {a.day}: {len(found)} new case" + ("" if len(found) == 1 else "s"))
    for title in found: print("  " + title)
    n = stuck(db, a.org)
    prepare(db); beat(db, a.org, "sweep", f"looked at {a.day}")      # somebody must notice too when the sweep itself stays away
    if n: print(f"WARNING: {n} alerts wait in the queue and no worker takes them. A person is told.")
