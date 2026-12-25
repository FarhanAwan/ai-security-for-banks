"""Tests of Lesson 14. No network, no database: they use the small extract.   py -X utf8 -m unittest test_rules -v"""
import io
import os
import tempfile
import unittest
import zipfile

import fetch
import score
import sigma_mini as sm
from load_exercise import diary, extract, normal, to_row

ATTACK, QUIET = extract(), normal()


class Fetching(unittest.TestCase):
    def archive(self, *names):
        box = io.BytesIO()
        with zipfile.ZipFile(box, "w") as z:
            for n in names:
                z.writestr(n, "x" * 100)
        return zipfile.ZipFile(box)

    def test_one_changed_byte_is_refused(self):
        with self.assertRaises(ValueError):
            fetch.check_hash(b"something else")

    def test_archive_must_hold_one_plain_json(self):
        self.assertEqual(fetch.the_json(self.archive("a.json")).filename, "a.json")
        for names in (("a.json", "b.json"), ("../a.json",), ("a.exe",), ("c:a.json",)):
            with self.assertRaises(ValueError):
                fetch.the_json(self.archive(*names))

    def test_a_giant_file_is_refused_before_unpacking(self):
        with self.assertRaises(ValueError):
            fetch.the_json(self.archive("a.json"), limit=10)


class Clock(unittest.TestCase):
    def test_local_time_becomes_utc_and_travel_time_is_not_the_zone(self):
        e = {"EventTime": "2020-10-22 04:29:57", "@timestamp": "2020-10-22T08:30:07.500Z", "Hostname": "X.lab", "EventID": 1, "SourceName": "s"}
        self.assertEqual(to_row(1, e)["utc"], "2020-10-22T08:29:57")


class Rules(unittest.TestCase):
    def test_textbook_rule_misses_the_real_attack(self):
        self.assertEqual(score.spray("1_textbook", ATTACK, QUIET)[:2], (False, 2))

    def test_grouping_by_computer_finds_it(self):
        self.assertEqual(score.spray("2_by_computer", ATTACK, QUIET)[:2], (True, 3))

    def test_tuned_rule_finds_it_without_false_alarms(self):
        self.assertEqual(score.spray("3_tuned", ATTACK, QUIET)[:2], (True, 0))

    def test_an_alert_that_names_nobody_is_not_a_hit(self):
        with open(score.path("1_textbook"), encoding="utf-8") as f:
            text = f.read().replace("gte: 10", "gte: 5")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.yml")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            self.assertEqual([x["place"] for x in sm.run(p, ATTACK)], ["-"])        # it rings
            self.assertFalse(score.spray(p, ATTACK, QUIET)[0])

    def test_known_gap_attacker_who_stops_after_four(self):
        few = [r for r in ATTACK if r["event_id"] == 4625][:4]
        self.assertFalse(any(sm.run(score.path(n), few) for n, _ in score.SPRAY))

    def test_known_gap_slow_attacker(self):
        slow = score.changed(ATTACK, slow=120)
        self.assertEqual([bool(sm.run(score.path(n), slow)) for n, _ in score.SPRAY], [False, True, False])

    def test_known_gap_shared_server(self):
        self.assertFalse(sm.run(score.path("3_tuned"), score.changed(ATTACK, place="CALLCENTRE-SRV")))

    def test_tickets(self):
        self.assertEqual(score.tickets("4_tickets_first", ATTACK)[:3], (5, 0, 12))
        self.assertEqual(score.tickets("5_tickets", ATTACK)[:3], (5, 0, 0))

    def test_diary(self):
        self.assertEqual(len(diary()), 20)


class Reader(unittest.TestCase):
    ROW = {"source": "Microsoft-Windows-Security-Auditing", "event_id": 4625, "workstation": "PC-1", "target_user": "a", "utc": "2030-01-01T10:00:00", "line_no": 1}

    def ask(self, text, **names):
        return sm.condition(text, names)(self.ROW)

    def test_and_or_not_brackets(self):
        yes, no = {"EventID": 4625}, {"EventID": 1}
        self.assertTrue(self.ask("a and not b", a=yes, b=no))
        self.assertTrue(self.ask("b and b or a", a=yes, b=no))         # "and" binds more tightly than "or"
        self.assertFalse(self.ask("b and (b or a)", a=yes, b=no))

    def test_list_and_capitals(self):
        self.assertTrue(sm.fits(self.ROW, {"WorkstationName|startswith": ["xx", "pc-"]}))

    def test_wildcards(self):
        for text, fit in (("PC-*", True), ("pc-?", True), ("PC-??", False), ("*", True), ("PC", False), ("PC-\\*", False), ("P.*", False)):
            self.assertEqual(sm.fits(self.ROW, {"WorkstationName": text}), fit, text)
        self.assertTrue(sm.fits(dict(self.ROW, process="C:\\Windows\\a.exe"), {"NewProcessName|endswith": "\\a.exe"}))
        self.assertTrue(sm.fits(dict(self.ROW, service_name="a*b"), {"ServiceName|contains": "\\*"}))

    def test_null_means_the_field_is_missing(self):
        self.assertTrue(sm.fits(self.ROW, {"ServiceName": None}))
        self.assertFalse(sm.fits(self.ROW, {"WorkstationName": None}))

    def test_one_name_in_two_spellings_is_one_account(self):
        rows = [dict(self.ROW, line_no=i, target_user=u) for i, u in enumerate(("Ali", "ali", "ALI"))]
        c = {"type": "value_count", "group-by": ["WorkstationName"], "timespan": "1m", "condition": {"gte": 2, "field": "TargetUserName"}}
        self.assertEqual(sm.correlate(c, rows), [])

    def test_a_missing_field_does_not_fit(self):
        self.assertFalse(sm.fits(self.ROW, {"ServiceName|endswith": "$"}))

    def test_unknown_things_are_errors_not_silence(self):
        for bad in (lambda: sm.fits(self.ROW, {"EventID|re": "4.*"}), lambda: sm.fits(self.ROW, {"Evil": 1}), lambda: self.ask("1 of them", a={"EventID": 1}),
                    lambda: self.ask("a a", a={"EventID": 1}), lambda: self.ask("(a", a={"EventID": 1}), lambda: sm.correlate({"type": "temporal"}, [])):
            with self.assertRaises(sm.SigmaError):
                bad()

    def test_a_correlation_must_name_an_existing_rule(self):
        with open(score.path("1_textbook"), encoding="utf-8") as f:
            text = f.read().replace("- failed_signin", "- faild_signin")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.yml")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            with self.assertRaises(sm.SigmaError):
                sm.run(p, ATTACK)

    def test_window_moves_with_the_events(self):
        rows = [dict(self.ROW, line_no=i, target_user=f"u{i}", utc=f"2030-01-01T10:{m}") for i, m in enumerate(("00:40", "00:50", "00:59", "01:05", "01:10"))]
        c = {"type": "value_count", "group-by": ["WorkstationName"], "timespan": "1m", "condition": {"gte": 5, "field": "TargetUserName"}}
        self.assertEqual(len(sm.correlate(c, rows)), 1)


if __name__ == "__main__":
    unittest.main()
