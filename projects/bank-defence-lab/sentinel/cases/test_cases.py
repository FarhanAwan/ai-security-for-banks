"""Tests of the queue, the worker, the sweep and the desk:  py -X utf8 -m unittest sentinel.cases.test_cases -v"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from sentinel.cases import naive, pulse
from sentinel.cases.close import close_case
from sentinel.cases.desk import MODELS, desk, spend
from sentinel.cases.handover import collect, page
from sentinel.cases.sweep import MANY, stuck, sweep
from sentinel.cases.worker import MAX_TRIES, file_alert, take, wake, work
from sentinel.door.door import run
from sentinel.door.hostile import CLOCK, ORDER, SAMPLES, with_
from sentinel.door.test_door import count, door
from sentinel.model import HERE, Bad, now, open_db, parse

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
        unseen = lambda: one(self.db, "SELECT count(*) FROM notices WHERE reason = 'new alerts after the case was closed' AND seen_by IS NULL")
        for port in (83, 84):                                                 # closed and woken again: the person must hear it each time
            self.assertEqual(unseen(), 1)
            close_case(self.db, "sitara", one(self.db, "SELECT case_id FROM cases"), "asma", "Planned test, ticket 4711"); self.assertEqual(unseen(), 0)
            door(self.db, with_("dest_port", port)); work(self.db, "sitara")
        self.assertEqual(unseen(), 1)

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

    # ---- the sign of life
    def file(self):
        """A database on disk, because the watcher opens it by itself."""
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        path = os.path.join(d.name, "night.db"); db = open_db(path); self.addCleanup(db.close); pulse.prepare(db)
        return path, db

    def alive(self, path, at): return {part: ok for part, ok, _ in pulse.look(path, "sitara", at)}

    def test_a_quiet_night_is_alive_and_a_dead_worker_is_not(self):
        path, db = self.file()
        work(db, "sitara"); self.assertEqual(one(db, "SELECT did FROM heartbeats WHERE part = 'worker'"), "looked at the queue, nothing to do")
        pulse.beat(db, "sitara", "worker", "x", "2026-12-25T01:00:00.000000Z"); db.execute("DELETE FROM heartbeats WHERE minute > '2026-12-25T01:00'")
        pulse.beat(db, "sitara", "sweep", "x", "2026-12-25T01:00:00.000000Z")
        self.assertEqual(self.alive(path, "2026-12-25T01:01:00.000000Z"), {"worker": True, "sweep": True})
        self.assertEqual(self.alive(path, "2026-12-25T01:01:01.000000Z"), {"worker": False, "sweep": True})
        self.assertEqual(stuck(db, "sitara"), 0)                              # no alert waits, so the net of the sweep sees nothing
        door(db, with_("dest_port", 81))                                      # work that fails is no sign of life
        def fails(job): raise OSError("disk full")
        with mock.patch("sentinel.cases.worker.beat") as signs: work(db, "sitara", wait=False, before_filing=fails)
        self.assertEqual([c for c in signs.call_args_list if c.args[3].startswith("alert")], [])

    def test_silence_is_told_once_and_a_new_silence_again(self):
        path, db = self.file(); pulse.beat(db, "sitara", "sweep", "x", "2026-12-25T01:00:00.000000Z")
        told = lambda: one(db, "SELECT count(*) FROM notices WHERE reason = 'no sign of life'")
        pulse.beat(db, "sitara", "worker", "x", "2026-12-25T01:00:00.000000Z")
        for m in (5, 6, 7): self.alive(path, f"2026-12-25T01:0{m}:00.000000Z")
        self.assertEqual(told(), 1)
        pulse.beat(db, "sitara", "worker", "x", "2026-12-25T01:08:00.000000Z"); self.alive(path, "2026-12-25T01:12:00.000000Z")
        self.assertEqual(told(), 2)

    def test_never_future_missing_and_broken_all_ring(self):
        path, db = self.file()
        self.assertEqual(self.alive(path, "2026-12-25T01:00:00.000000Z"), {"worker": False, "sweep": False})
        pulse.beat(db, "sitara", "worker", "x", "2026-12-25T09:00:00.000000Z")              # a clock that is eight hours wrong would hide a dead worker until the morning
        self.assertFalse(self.alive(path, "2026-12-25T01:00:00.000000Z")["worker"])
        self.assertEqual(self.alive(path + "x", now()), {"database": False}); self.assertFalse(os.path.exists(path + "x"))
        with open(path + "y", "wb") as f: f.write(b"this is no database" * 100)
        self.assertEqual(self.alive(path + "y", now()), {"database": False})

    def test_an_old_database_gets_the_table_and_keeps_its_rows(self):
        path, db = self.file(); door(db, with_("dest_port", 81), with_("dest_port", 82)); db.execute("DROP TABLE heartbeats")
        self.alive(path, now()); self.alive(path, now())
        self.assertEqual((count(db, "alerts"), one(db, "SELECT count(*) FROM heartbeats WHERE part = 'watcher'") > 0), (2, True))

    def test_a_process_that_hangs_falls_silent_and_a_timer_lies(self):
        for extra, beats in (([], False), (["--timer"], True)):
            with self.subTest(extra):
                path, db = self.file(); door(db, *[with_("dest_port", n) for n in range(1, 31)])
                p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "sentinel.cases.worker", "--db", path, "--hang-after", "20", *extra], cwd=os.path.dirname(HERE), stdout=subprocess.PIPE, text=True)
                try:
                    p.stdout.readline()
                    done = "SELECT count(*) FROM queue WHERE state = 'done'"
                    for _ in range(600):
                        if one(db, done) == 20: break
                        threading.Event().wait(0.1)
                    threading.Event().wait(2); hangs = now(); threading.Event().wait(6)
                    self.assertIsNone(p.poll()); self.assertEqual(one(db, done), 20)         # the process is there, and nothing moves
                    self.assertEqual(one(db, "SELECT max(last) FROM heartbeats WHERE part = 'worker'") > hangs, beats)
                finally: p.kill(); p.communicate()

    # ---- the morning handover
    def morning(self, db=None): return collect(db or self.db, "sitara", "2000-01-01T00:00:00.000000Z", "2999-01-01T00:00:00.000000Z")

    def test_handover_adds_up_at_every_moment_of_the_night(self):
        def parts(): d = self.morning(); self.assertTrue(d["adds_up"]); return d["came"], tuple(d["parts"].values())
        real(self.db); door(self.db, b"no JSON")
        self.assertEqual(parts(), (513, (0, 0, 512, 0, 1)))                   # nobody worked
        take(self.db, "sitara"); self.assertEqual(parts(), (513, (0, 0, 512, 0, 1)))
        self.db.execute("UPDATE queue SET state = 'failed' WHERE state = 'taken'"); work(self.db, "sitara")
        self.assertEqual(parts(), (513, (0, 511, 0, 1, 1)))
        sweep(self.db, "sitara", DAY); desk(self.db, "sitara", MODELS["down"])
        close_case(self.db, "sitara", self.admin(), "asma", "Planned test of the web team, ticket 4711")
        self.assertEqual(parts(), (513, (3, 508, 0, 1, 1)))                   # an alert in two cases is counted once

    def admin(self): return one(self.db, "SELECT case_id FROM cases WHERE title LIKE 'Request for an admin page%'")

    def test_handover_notices_lost_alerts(self):
        for harm in ("DELETE FROM queue WHERE rowid = 1", "UPDATE queue SET state = 'done' WHERE rowid = 1"):       # no job for it; or done, and in no case
            with self.subTest(harm):
                self.db = open_db(":memory:"); real(self.db); self.db.execute(harm)
                d = self.morning(); self.assertFalse(d["adds_up"]); self.assertIn("DON'T ADD UP: 512 came in, and 511", page(d))
                self.db.close()

    def test_handover_names_who_closed_and_shouts_without_a_reason(self):
        self.ready(); close_case(self.db, "sitara", self.admin(), "asma", "Planned test of the web team, ticket 4711")
        d = self.morning(); self.assertEqual([(r["made_by"], r["alerts"]) for r in d["closed"]], [("asma", 3)]); self.assertIn("by asma", page(d))
        self.db.execute("UPDATE cases SET state = 'closed' WHERE alerts = 500")
        d = self.morning(); self.assertEqual([r["alerts"] for r in d["no_reason"]], [500]); self.assertIn("closed without a reason (500 alerts)", page(d))
        # opened again by a new alert, then closed by hand in the database: the old reason knows nothing of the new alert
        wake(self.db, "sitara", self.admin()); self.db.execute("UPDATE cases SET state = 'closed' WHERE alerts = 3")
        d = self.morning(); self.assertEqual((sorted(r["alerts"] for r in d["no_reason"]), d["closed"]), ([3, 500], []))
        wake(self.db, "sitara", self.admin()); close_case(self.db, "sitara", self.admin(), "asma", "Password changed, machine cleaned, ticket 4712", "attack")
        d = self.morning(); self.assertEqual((len(d["closed"]), len(d["no_reason"])), (1, 1)); self.assertIn("A REAL ATTACK, by asma", page(d))

    def test_old_open_cases_stay_on_the_page_and_small_ones_are_only_counted(self):
        self.ready(); d = collect(self.db, "sitara", "2998-01-01T00:00:00.000000Z", "2999-01-01T00:00:00.000000Z")
        self.assertEqual((d["came"], len(d["open"]), len(d["covered"])), (0, 3, 9))
        self.db.execute("UPDATE cases SET state = 'closed' WHERE opened_by = 'sweep'")       # the big case is closed: now nothing covers the small ones
        self.assertEqual((len(self.morning()["open"]), len(self.morning()["covered"])), (11, 0))

    def test_handover_shows_the_dead_worker_and_the_hole_in_the_night(self):
        pulse.prepare(self.db)
        for t in ("01:00:10", "01:00:50", "01:01:20", "04:30:00", "04:30:40"): pulse.beat(self.db, "sitara", "worker", "x", f"{DAY}T{t}.000000Z")
        at = lambda to: collect(self.db, "sitara", f"{DAY}T00:00:00.000000Z", f"{DAY}T{to}.000000Z")
        d = at("04:31:00"); self.assertTrue(d["now"][0][1]); self.assertEqual(d["gaps"], [("worker", f"{DAY}T01:01:20.000000Z", f"{DAY}T04:30:00.000000Z")])
        self.assertIn("no sign of life from 25 Dec 06:01 to 25 Dec 09:30 (3 h 28 min)", page(d))
        d = at("05:00:00"); self.assertFalse(d["now"][0][1]); self.assertIn("worker is SILENT", page(d)); self.assertIn("the watcher has never looked", page(d))

    def test_two_nights_share_no_alert(self):
        real(self.db); self.db.execute("UPDATE alerts SET received = '2026-12-25T03:00:00.000000Z'")
        night = lambda a, b: collect(self.db, "sitara", f"2026-12-25T0{a}:00:00.000000Z", f"2026-12-25T0{b}:00:00.000000Z")
        self.assertEqual([(d["came"], d["adds_up"]) for d in (night(1, 3), night(3, 5))], [(0, True), (512, True)])

    def test_a_busy_worker_cant_move_the_numbers_while_we_count(self):
        path, db = self.file(); door(db, *[with_("dest_port", n) for n in range(1, 6)]); worker = open_db(path); self.addCleanup(worker.close)
        class Busy:                                     # after each question of the page, the worker files one more alert
            def execute(_, *q):
                r = db.execute(*q)
                if q[0].lstrip().startswith("SELECT") and (job := take(worker, "sitara")): file_alert(worker, "sitara", job)
                return r
        d = collect(Busy(), "sitara", "2000-01-01T00:00:00.000000Z", "2999-01-01T00:00:00.000000Z")
        self.assertEqual((d["adds_up"], d["came"], d["parts"]["not read yet"]), (True, 5, 5))
        self.assertEqual(one(worker, "SELECT count(*) FROM queue WHERE state = 'done'"), 5)

    def test_a_case_is_closed_only_with_a_name_and_a_reason(self):
        self.ready(); case = self.admin(); desk(self.db, "sitara", MODELS["down"])
        for start, who, why in (("", "asma", "Planned test, ticket 4711"), (case, "Asma Khan", "Planned test, ticket 4711"), (case, "asma", "ok"), ("zz", "asma", "Planned test, ticket 4711")):
            with self.subTest(why), self.assertRaises(Bad): close_case(self.db, "sitara", start, who, why)
        self.assertEqual(one(self.db, "SELECT count(*) FROM cases WHERE state = 'closed'"), 0)
        close_case(self.db, "sitara", case[:8], "asma", "Planned test, ticket 4711")
        self.assertEqual(one(self.db, "SELECT seen_by FROM notices WHERE about = ?", "case " + case), "asma")
        self.assertEqual(len(json.loads(one(self.db, "SELECT body FROM findings"))["evidence"]), 3)
        with self.assertRaises(Bad): close_case(self.db, "sitara", case, "asma", "Planned test, ticket 4711")
        self.db = open_db(":memory:"); door(self.db, with_("dest_port", 81)); work(self.db, "sitara")       # only one case: an empty number must not find it
        with self.assertRaises(Bad): close_case(self.db, "sitara", "", "asma", "Planned test, ticket 4711")
        self.db.close()


if __name__ == "__main__":
    unittest.main()
