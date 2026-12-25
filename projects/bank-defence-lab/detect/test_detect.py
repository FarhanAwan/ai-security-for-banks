"""Tests of Lesson 13.   py -X utf8 -m unittest test_detect -v
The database tests write invented rows and take them back (rollback). Without SQL Server they are skipped, and say so."""
import os
import unittest

import base_rate as b
import collect
import load

XML = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='Service Control Manager' Guid='{1}'/>"
       "<EventID Qualifiers='16384'>7045</EventID><Level>4</Level><TimeCreated SystemTime='2026-12-24T19:30:00.1234567Z'/>"
       "<EventRecordID>77</EventRecordID><Computer>pc-1</Computer></System><EventData><Data>&lt;Event xmlns='x'&gt;&lt;System&gt;"
       "&lt;EventID&gt;1&lt;/EventID&gt; secret-name</Data></EventData></Event>")


class Collector(unittest.TestCase):
    def test_reads_one_event(self):
        self.assertEqual(list(collect.parse(XML, "System")), [{"log": "System", "record": 77, "utc": "2026-12-24T19:30:00.123Z",
                                                              "source": "Service Control Manager", "event": 7045, "level": 4}])

    def test_keeps_no_text_and_no_computer_name(self):
        kept = str(list(collect.parse(XML, "System")))
        self.assertNotIn("secret-name", kept)
        self.assertNotIn("pc-1", kept)

    def test_text_inside_an_event_makes_no_second_event(self):
        self.assertEqual(len(list(collect.parse(XML * 2, "System"))), 2)

    def test_an_event_without_a_time_is_an_error(self):
        with self.assertRaises(ValueError):
            list(collect.parse(XML.replace("SystemTime=", "Other="), "System"))


class Arithmetic(unittest.TestCase):
    def test_right_99_times_and_mostly_wrong(self):
        true, false = b.alerts(1_566_000, 10, 0.99, 0.01)
        self.assertEqual((round(true, 1), round(false, 1)), (9.9, 15659.9))
        self.assertLess(b.precision(true, false), 0.001)

    def test_same_rule_where_attacks_are_common(self):
        self.assertGreater(b.precision(*b.alerts(435, 10, 0.99, 0.01)), 0.69)

    def test_budget(self):
        self.assertEqual(b.budget(6, 15, 8), 16)
        self.assertEqual(b.budget(1, 15, 8), 0)

    def test_silent_rule_has_no_precision(self):
        self.assertIsNone(b.precision(0, 0))

    def test_dice_agree_with_the_formula(self):
        self.assertAlmostEqual(b.dice(500_000, 10, 0.99, 0.01)[1], 5000, delta=300)


def row(record, utc, event=18456, log="TEST", source="MSSQL$TEST"):
    return {"log": log, "record": record, "utc": utc, "source": source, "event": event, "level": 0}


class Database(unittest.TestCase):
    def setUp(self):
        try:
            self.cn = load.pyodbc.connect(load.CONN, timeout=5)
        except load.pyodbc.Error as e:
            self.skipTest(f"no SQL Server: {e.args[0]}")
        self.cur = self.cn.cursor()
        load.run_script(self.cur, os.path.join(load.HERE, "schema.sql"))
        self.cn.commit()

    def tearDown(self):
        if hasattr(self, "cn"):
            self.cn.rollback()
            self.cn.close()

    def bursts(self, limit=5, seconds=60):
        return [r[0] for r in self.cur.execute("SELECT failures FROM detect.signin_bursts(?, ?) WHERE source = 'MSSQL$TEST'", limit, seconds)]

    def test_second_load_adds_nothing(self):
        rows = [row(1, "2030-01-01T10:00:00.000Z"), row(2, "2030-01-01T10:00:01.000Z")]
        self.assertEqual(load.load(self.cur, rows)[0], 2)
        self.assertEqual(load.load(self.cur, rows)[0], 0)

    def test_numbers_that_begin_again_are_noticed_and_the_events_kept(self):
        load.load(self.cur, [row(500, "2030-01-01T10:00:00.000Z"), row(1, "2029-12-01T10:00:00.000Z")])
        new, warnings = load.load(self.cur, [row(1, "2030-01-01T11:00:00.000Z")])
        self.assertEqual(new, 1)
        self.assertIn("begin again", warnings[0])

    def test_a_new_log_that_already_grew_past_the_old_one_is_noticed_once(self):
        load.load(self.cur, [row(i, f"2030-01-01T10:00:0{i}.000Z") for i in range(1, 4)])
        self.assertIn("begin again", load.load(self.cur, [row(i, f"2030-01-01T11:00:0{i}.000Z") for i in range(1, 6)])[1][0])
        self.assertEqual(load.load(self.cur, [row(i, f"2030-01-01T11:00:0{i}.000Z") for i in range(1, 8)]), (2, []))

    def test_lost_events_are_counted(self):
        load.load(self.cur, [row(10, "2030-01-01T10:00:00.000Z")])
        self.assertIn(" 9 events", load.load(self.cur, [row(20, "2030-01-01T11:00:00.000Z")])[1][0])

    def test_six_failures_ring_once(self):
        load.load(self.cur, [row(i, f"2030-01-01T10:00:0{i}.000Z") for i in range(6)])
        self.assertEqual(self.bursts(), [5])

    def test_burst_over_the_full_minute_is_not_cut(self):
        load.load(self.cur, [row(i, t) for i, t in enumerate(("2030-01-01T10:00:57.000Z", "2030-01-01T10:00:58.000Z", "2030-01-01T10:00:59.000Z",
                                                             "2030-01-01T10:01:00.000Z", "2030-01-01T10:01:01.000Z"))])
        self.assertEqual(self.bursts(), [5])

    def test_one_failure_every_five_minutes_stays_silent(self):
        load.load(self.cur, [row(i, f"2030-01-01T10:{i * 5:02}:00.000Z") for i in range(12)])
        self.assertEqual(self.bursts(), [])


if __name__ == "__main__":
    unittest.main()
