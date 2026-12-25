"""Tests of the queue, the worker, the sweep and the desk:  py -X utf8 -m unittest sentinel.cases.test_cases -v"""
import os
import tempfile
import threading
import unittest

from sentinel.cases import naive
from sentinel.cases.desk import MODELS, desk, spend
from sentinel.cases.sweep import MANY, stuck, sweep
from sentinel.cases.worker import MAX_TRIES, file_alert, take, work
from sentinel.door.door import run
from sentinel.door.hostile import CLOCK, ORDER, SAMPLES, with_
from sentinel.door.test_door import count, door
from sentinel.model import open_db, parse

DAY = "2026-12-25"


def one(db, sql, *values): return db.execute(sql, values).fetchone()[0]


def real(db):
    with open(SAMPLES, "rb") as f: run(db, f, "suricata-hq", parse(CLOCK))
    return db


class Cases(unittest.TestCase):
    def setUp(self):
        self.db = open_db(":memory:")
        self.addCleanup(self.db.close)

    # ---- one case per event
    def test_512_real_alerts_become_11_cases(self):
        real(self.db); c = work(self.db, "sitara")
        self.assertEqual((c["opened"], c["joined"]), (11, 501))
        self.assertEqual(one(self.db, "SELECT max(alerts) FROM cases"), 500)
        self.assertEqual(one(self.db, "SELECT sum(alerts) FROM cases"), 512)

    def test_first_and_last_time_are_right_in_any_order(self):
        real(self.db); work(self.db, "sitara")
        for c in self.db.execute("SELECT * FROM cases").fetchall():
            want = self.db.execute("SELECT min(time), max(time) FROM alerts WHERE case_key = ?", (c["case_id"],)).fetchone()
            self.assertEqual((c["first_seen"], c["last_seen"]), tuple(want))

    def test_same_job_twice_changes_nothing(self):
        door(self.db, with_("dest_port", 81)); job = take(self.db, "sitara")
        self.assertEqual([file_alert(self.db, "sitara", job) for _ in range(3)], ["opened", "known", "known"])
        self.assertEqual(one(self.db, "SELECT alerts FROM cases"), 1)

    def test_new_alert_wakes_a_closed_case(self):
        door(self.db, with_("dest_port", 81)); work(self.db, "sitara")
        self.db.execute("UPDATE cases SET state = 'closed'")
        door(self.db, with_("dest_port", 82)); work(self.db, "sitara")
        self.assertEqual(tuple(self.db.execute("SELECT state, alerts FROM cases").fetchone()), ("open", 2))

    def test_title_holds_no_outside_text(self):
        door(self.db, with_("http.http_user_agent", ORDER)); work(self.db, "sitara")
        self.assertEqual(one(self.db, "SELECT title FROM cases"), "Request for an admin page: 10.66.10.22 to 10.66.20.80")

    def test_two_banks_never_share_a_case(self):
        door(self.db, with_("dest_port", 81)); door(self.db, with_("dest_port", 81), sensor="suricata-noor")
        work(self.db, "sitara")
        self.assertEqual(count(self.db, "cases"), 1)
        work(self.db, "noor")
        self.assertEqual([r[0] for r in self.db.execute("SELECT org_id FROM cases ORDER BY org_id")], ["noor", "sitara"])

    # ---- the worker dies
    def test_crash_at_each_place_loses_and_doubles_nothing(self):
        self.assertEqual([naive.play(w) for w in (naive.done_first, naive.count_first, naive.ours)], [(5, 507), (5, 517), (5, 512)])

    def test_crash_inside_the_transaction_leaves_nothing_behind(self):
        door(self.db, with_("dest_port", 81)); job = take(self.db, "sitara")
        self.db.execute("CREATE TRIGGER bang BEFORE UPDATE OF state ON queue WHEN NEW.state = 'done' BEGIN SELECT RAISE(FAIL, 'power cut'); END")
        with self.assertRaises(Exception): file_alert(self.db, "sitara", job)
        self.assertEqual((count(self.db, "cases"), count(self.db, "case_alerts")), (0, 0))

    def test_a_loan_protects_until_it_ends(self):
        door(self.db, with_("dest_port", 81))
        self.assertIsNotNone(take(self.db, "sitara")); self.assertIsNone(take(self.db, "sitara"))
        self.db.execute("UPDATE queue SET taken_until = '2000-01-01T00:00:00.000000Z'")
        self.assertIsNotNone(take(self.db, "sitara"))

    def test_poison_goes_to_a_person_and_stops_nobody(self):
        door(self.db, with_("dest_port", 81), with_("src_ip", "10.66.10.21"))
        bad = one(self.db, "SELECT alert_id FROM alerts ORDER BY rowid LIMIT 1")
        def trouble(job):
            if job["alert_id"] == bad: raise RuntimeError
        for _ in range(MAX_TRIES + 1):
            work(self.db, "sitara", wait=False, before_filing=trouble)
            self.db.execute("UPDATE queue SET taken_until = '2000-01-01T00:00:00.000000Z' WHERE state = 'taken'")
        self.assertEqual({r[0]: r[1] for r in self.db.execute("SELECT state, count(*) FROM queue GROUP BY state")}, {"done": 1, "failed": 1})
        self.assertEqual(one(self.db, "SELECT reason FROM notices"), "filing failed 3 times")

    def test_two_workers_at_the_same_time(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "two.db"); real(open_db(path)).close()
            got = []
            def go():
                db = open_db(path); got.append(work(db, "sitara")); db.close()
            ts = [threading.Thread(target=go) for _ in range(2)]
            for t in ts: t.start()
            for t in ts: t.join()
            db = open_db(path); total = (count(db, "cases"), one(db, "SELECT sum(alerts) FROM cases"), one(db, "SELECT max(tries) FROM queue")); db.close()
        self.assertEqual(total, (11, 512, 1))
        self.assertEqual(sum(c["opened"] for c in got), 11)

    # ---- the sweep
    def test_sweep_finds_the_slow_one_once(self):
        real(self.db); work(self.db, "sitara")
        self.assertEqual(sweep(self.db, "sitara", DAY), ["One door on many machines: 10.66.129.21 tried port 23 on 9 machines"])
        self.assertEqual(sweep(self.db, "sitara", DAY), [])
        self.assertEqual(sweep(self.db, "noor", DAY), [])
        self.assertEqual(one(self.db, "SELECT alerts FROM cases WHERE opened_by = 'sweep'"), 9)

    def test_sweep_stays_quiet_below_the_limit(self):
        door(self.db, *[with_("dest_ip", f"10.66.20.{i}") for i in range(1, MANY)])
        self.assertEqual(sweep(self.db, "sitara", DAY), [])
        door(self.db, with_("dest_ip", "10.66.20.99"))
        self.assertEqual(len(sweep(self.db, "sitara", DAY)), 1)

    def test_late_alert_joins_the_case_of_the_sweep(self):
        door(self.db, *[with_("dest_ip", f"10.66.20.{i}") for i in range(1, MANY + 1)]); sweep(self.db, "sitara", DAY)
        door(self.db, with_("dest_ip", "10.66.20.99"))
        self.assertEqual(sweep(self.db, "sitara", DAY), [])
        self.assertEqual([r[0] for r in self.db.execute("SELECT alerts FROM cases")], [MANY + 1])

    def test_attack_goes_on_after_the_sweep_case_was_closed(self):
        door(self.db, *[with_("dest_ip", f"10.66.20.{i}") for i in range(1, MANY + 1)]); work(self.db, "sitara"); sweep(self.db, "sitara", DAY)
        self.db.execute("UPDATE cases SET state = 'closed'")
        sweep(self.db, "sitara", DAY)                                        # nothing new: it stays closed
        self.assertEqual(one(self.db, "SELECT count(*) FROM cases WHERE state = 'open'"), 0)
        door(self.db, with_("dest_ip", "10.66.20.99")); work(self.db, "sitara"); sweep(self.db, "sitara", DAY)
        self.assertEqual(one(self.db, "SELECT state FROM cases WHERE opened_by = 'sweep'"), "open")
        self.assertEqual(one(self.db, "SELECT reason FROM notices"), "new alerts after the case was closed")

    def test_nobody_works_and_a_person_hears_it(self):
        real(self.db)
        self.assertEqual(stuck(self.db, "sitara"), 0)                         # they have just arrived: no reason to shout
        self.db.execute("UPDATE alerts SET received = '2000-01-01T00:00:00.000000Z'")
        self.assertEqual(stuck(self.db, "sitara"), 512)
        self.assertEqual(one(self.db, "SELECT reason FROM notices"), "alerts wait and no worker takes them")

    # ---- the desk
    def ready(self):
        real(self.db); work(self.db, "sitara"); sweep(self.db, "sitara", DAY)

    def test_three_questions_for_512_alerts(self):
        self.ready(); asked = []
        desk(self.db, "sitara", lambda case: asked.append(case["title"]) or "text")
        self.assertEqual(len(asked), 3); self.assertTrue(asked[0].startswith("One door"))
        desk(self.db, "sitara", lambda case: asked.append(case["title"]) or "text")
        self.assertEqual(len(asked), 3)

    def test_every_way_to_fail_ends_with_a_person(self):
        for name, why in (("down", "the model can't be reached"), ("silent", "the model did not answer in time"), ("empty", "the model gave a useless answer")):
            with self.subTest(name):
                self.db = open_db(":memory:"); self.ready()
                explained, told = desk(self.db, "sitara", MODELS[name], seconds=0.1)
                self.assertEqual((len(explained), {w for _, w in told}), (0, {why}))
                self.assertEqual(one(self.db, "SELECT count(*) FROM cases WHERE state = 'waiting_for_person'"), 3)
                self.assertEqual(one(self.db, "SELECT count(*) FROM cases WHERE state = 'closed'"), 0)
                self.assertEqual(count(self.db, "findings"), 0)
                self.db.close()

    def test_budget_ends_and_the_worst_case_came_first(self):
        self.ready()
        explained, told = desk(self.db, "sitara", MODELS["fake"], limit=1)
        self.assertEqual((explained[0]["severity"], [w for _, w in told]), (1, ["today's budget is used up"] * 2))
        self.assertEqual(one(self.db, "SELECT used FROM budget"), 1)

    def test_budget_is_per_bank(self):
        self.assertEqual([spend(self.db, "sitara", 2) for _ in range(3)], [True, True, False])
        self.assertTrue(spend(self.db, "noor", 2))


if __name__ == "__main__":
    unittest.main()
