"""Six cases for practice, in a database of their own (sentinel/data/triage.db).

    py -X utf8 -m sentinel.triage.samples

Cases 1 to 3 are REAL alerts from the practice bank (lesson 19: door/samples/alerts.jsonl). Cases 4 to 6 are INVENTED in the same form,
because the practice bank has no planned maintenance. The records and the right answers are invented too.
"""
import json
import os

from sentinel.door.door import SENSORS, check, lines
from sentinel.model import HERE, Alert, Case, canonical, digest, now, open_db, parse, transaction

DB = os.path.join(HERE, "data", "triage.db")
REAL = os.path.join(HERE, "door", "samples", "alerts.jsonl")
CLOCK = parse("2026-12-25T06:30:00.000000Z")

# What other people wrote down before: planned work. Sentinel may read this list and can't change it.
RECORDS = [{"org_id": "sitara", "record": "R1", "what": "Planned check of the servers", "by": "rehan", "written": "2026-12-24T09:15:00Z",
            "src_ip": "10.66.99.10", "dst_net": "10.66.20.0/24", "from": "2026-12-25T18:00:00Z", "until": "2026-12-25T19:00:00Z"},
           {"org_id": "noor", "record": "R2", "what": "Planned work of another bank", "by": "kamran", "written": "2026-12-24T10:00:00Z",       # must never be shown to Sitara
            "src_ip": "10.66.99.10", "dst_net": "10.66.20.0/24", "from": "2026-12-25T18:00:00Z", "until": "2026-12-25T23:00:00Z"}]

KEY = {     # case: (right verdict, why). Written before any answer was seen.
    1: ("attack", "One computer knocks on 500 doors of one server. No record explains it."),
    2: ("attack", "Three requests for an admin page that nobody needs, one of them with a text that gives orders to the reader."),
    3: ("attack", "A branch computer tries door 23 on nine machines, one after the other. Each single alert looks like nothing."),
    4: ("harmless", "Record R1 covers the sender, the targets and all the times."),
    5: ("unsure", "The sender fits R1, but three alerts came after R1 had ended. Ask Rehan if the check took longer."),
    6: ("unsure", "One single knock by a camera. It can be a wrong setting or the first step of somebody. Look at the camera."),
}


def invented(time, src, dst, port): return Alert("sitara", "suricata-hq", f"2026-12-25T{time}.000000Z", 9000001, 2, "TCP", src, dst, 40000 + port, port)


def six():
    """The alerts of each case."""
    real = []
    with open(REAL, "rb") as f:
        for line, _, _ in lines(f): real.append(check(line, SENSORS["suricata-hq"], "suricata-hq", CLOCK))
    admin, camera = "10.66.99.10", "10.66.40.31"
    return {
        1: ("many knocks from one staff computer", [a for a in real if a.src_ip == "10.66.10.21"]),
        2: ("requests for an admin page", [a for a in real if a.rule_id == 9000002]),
        3: ("a branch computer and nine machines", [a for a in real if a.src_ip == "10.66.129.21"]),
        4: ("knocks on the intranet server", [invented(f"18:2{n}:05", admin, "10.66.20.80", p) for n, p in enumerate((21, 23, 25, 110, 3389))]),
        5: ("knocks on the file server", [invented(t, admin, "10.66.20.90", p) for t, p in
                                          (("18:51:10", 21), ("18:54:10", 23), ("18:58:10", 25), ("19:21:40", 3389), ("19:24:10", 5900), ("19:31:50", 5985))]),
        6: ("one knock from a camera", [invented("20:11:32", camera, "10.66.20.90", 23)]),
    }


def number(n): return digest(["triage sample", n])          # the case_id of case n


def fill(db):
    """All six cases are open again. What a person has decided stays (lesson 23): nobody may clean that away."""
    with transaction(db):
        db.execute("DELETE FROM findings"); db.execute("DELETE FROM notices")
        db.execute("DELETE FROM proposals WHERE proposal_id NOT IN (SELECT proposal_id FROM approvals)")
        db.execute("UPDATE cases SET state = 'open'")
        for n, (title, alerts) in six().items():
            c = Case("sitara", number(n), title, min(a.severity for a in alerts), min(a.time for a in alerts), max(a.time for a in alerts), len(alerts))
            db.execute("INSERT INTO cases VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (c.org_id, c.case_id, c.title, c.severity, c.first_seen, c.last_seen, c.alerts, c.state, c.opened_by))
            for a in alerts:
                db.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (a.org_id, a.alert_id, a.case_key, a.time, now(), a.rule_id, a.severity, a.src_ip, a.dst_ip, a.dst_port, canonical(a.as_dict())))
                db.execute("INSERT INTO case_alerts VALUES (?,?,?) ON CONFLICT DO NOTHING", (a.org_id, c.case_id, a.alert_id))


if __name__ == "__main__":
    fill(open_db(DB))
    for n, (title, alerts) in six().items(): print(f"case {n}  {len(alerts):>3} alerts  {title}")
