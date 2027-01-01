"""A person closes a case, with a name and a reason:

    py -X utf8 -m sentinel.cases.close 33b473e4 --by asma --because "Planned test of the web team, ticket 4711"

Was it a real attack, and the work on it is finished? Add --attack. Then the morning page says so.
"""
import argparse

from sentinel.model import DEFAULT_DB, Bad, Finding, canonical, now, open_db, transaction


def close_case(db, org, start, person, because, verdict="harmless"):
    """The reason, the new state and "I have seen the message": one transaction. So there is no closed case without a name."""
    if len(start) < 4: raise Bad("give at least 4 characters of the number")        # an empty one fits every case
    with transaction(db):
        rows = db.execute("SELECT case_id, title, state FROM cases WHERE org_id = ? AND substr(case_id, 1, ?) = ?", (org, len(start), start)).fetchall()
        if len(rows) != 1: raise Bad(f"{len(rows)} cases start with this number, and it must be one")
        case = rows[0]
        if case["state"] == "closed": raise Bad("this case is closed already")
        if len(because.strip()) < 10: raise Bad("write a reason that the next person understands")
        alerts = tuple(r[0] for r in db.execute("SELECT alert_id FROM case_alerts WHERE org_id = ? AND case_id = ? ORDER BY alert_id", (org, case["case_id"])))
        f = Finding(org, case["case_id"], verdict, because.strip(), alerts, person, now())
        db.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", (org, f.finding_id, f.case_id, f.verdict, f.made_by, f.time, canonical(f.as_dict())))
        db.execute("UPDATE cases SET state = 'closed' WHERE org_id = ? AND case_id = ?", (org, case["case_id"]))
        db.execute("UPDATE notices SET seen_by = ? WHERE org_id = ? AND about = ? AND seen_by IS NULL", (person, org, "case " + case["case_id"]))
    return case["title"]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("case", help="the first characters of its number"); p.add_argument("--by", required=True); p.add_argument("--because", required=True)
    p.add_argument("--attack", action="store_true", help="it was a real attack, and the work on it is finished")
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB)
    a = p.parse_args()
    try: print(f"closed by {a.by}: {close_case(open_db(a.db), a.org, a.case, a.by, a.because, "attack" if a.attack else "harmless")}")
    except Bad as e: raise SystemExit(f"not closed: {e}") from None
