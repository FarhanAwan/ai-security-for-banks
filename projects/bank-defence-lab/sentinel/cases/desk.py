"""The desk: asks a model to explain each case, inside a daily budget. If there is no good answer, a person is told.

    py -X utf8 -m sentinel.cases.desk --model down          the model is not reachable
    py -X utf8 -m sentinel.cases.desk --model fake --budget 2

There is no real model in this lesson. "fake" writes a fixed sentence, "down" and "silent" play the two ways to fail. Lesson 22 puts a real one behind ask().
"""
import argparse
import threading
import time

from sentinel.cases.worker import tell
from sentinel.model import DEFAULT_DB, Finding, canonical, now, open_db, transaction


def fake(case): return f"FAKE MODEL, a fixed sentence: {case['alerts']} alerts belong to this case."
def down(case): raise ConnectionError("no connection")
def silent(case): time.sleep(3600)
def empty(case): return ""


MODELS = {"fake": fake, "down": down, "silent": silent, "empty": empty}

# Cases without an explanation. The worst first. A small case is left out if a sweep has put all its alerts into a bigger one.
TODO = """
SELECT * FROM cases c WHERE org_id = ? AND state <> 'closed'
  AND NOT EXISTS (SELECT 1 FROM findings f WHERE f.org_id = c.org_id AND f.case_id = c.case_id)
  AND (opened_by = 'sweep' OR EXISTS (
        SELECT 1 FROM case_alerts x WHERE x.org_id = c.org_id AND x.case_id = c.case_id AND NOT EXISTS (
          SELECT 1 FROM case_alerts y JOIN cases s ON s.org_id = y.org_id AND s.case_id = y.case_id
          WHERE s.opened_by = 'sweep' AND y.org_id = x.org_id AND y.alert_id = x.alert_id)))
ORDER BY severity, alerts DESC, case_id"""


def spend(db, org, limit):
    """Take one question from today's budget, or say no. One statement, so two desks can't both take the last one."""
    return db.execute("INSERT INTO budget VALUES (?,?,1) ON CONFLICT (org_id, day) DO UPDATE SET used = used + 1 WHERE used < ?", (org, now()[:10], limit)).rowcount == 1


def ask_in_time(ask, case, seconds):
    """A model that never answers is no error. So we need our own clock."""
    box = {}
    def call():
        try: box["answer"] = ask(case)
        except Exception as e: box["error"] = type(e).__name__
    t = threading.Thread(target=call, daemon=True); t.start(); t.join(seconds)
    if t.is_alive(): return None, "the model did not answer in time"
    if "answer" not in box: return None, "the model can't be reached"
    if not isinstance(box["answer"], str) or not box["answer"].strip() or len(box["answer"]) > 500: return None, "the model gave a useless answer"
    return box["answer"], None


def desk(db, org, ask, name="fake", limit=20, seconds=30):
    """Each case ends in one of two ways: a stored explanation, or a person who knows about it."""
    explained, told = [], []
    for row in db.execute(TODO, (org,)).fetchall():
        case, answer = dict(row), None
        if limit < 1 or not spend(db, org, limit): why = "today's budget is used up"
        else: answer, why = ask_in_time(ask, case, seconds)
        with transaction(db):
            if answer:
                f = Finding(org, case["case_id"], "unsure", answer, (), name + "-model", now())
                db.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?)", (org, f.finding_id, f.case_id, f.verdict, f.made_by, f.time, canonical(f.as_dict())))
                explained.append(case)
            else:       # never "harmless", never silence
                db.execute("UPDATE cases SET state = 'waiting_for_person' WHERE org_id = ? AND case_id = ?", (org, case["case_id"]))
                tell(db, org, "case " + case["case_id"], why)
                told.append((case, why))
    return explained, told


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="sitara"); p.add_argument("--db", default=DEFAULT_DB); p.add_argument("--model", choices=MODELS, default="fake")
    p.add_argument("--budget", type=int, default=20); p.add_argument("--seconds", type=float, default=3)
    a = p.parse_args()
    explained, told = desk(open_db(a.db), a.org, MODELS[a.model], a.model, a.budget, a.seconds)
    print(f"{len(explained)} explained, {len(told)} for a person")
    for case in explained: print(f"  explained   {case['title']}")
    if told:            # one message for many cases: forty messages at night are none
        print(f"\nMESSAGE TO THE PERSON ON CALL ({a.org}): not explained: {len(told)}. Please look.")
        for case, why in told: print(f"  severity {case['severity']}, {case['alerts']:3} alerts   {case['title']}   ({why})")
