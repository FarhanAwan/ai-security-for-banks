"""Tests of the front door. No network and no Linux needed:  py -X utf8 -m unittest sentinel.door.test_door -v"""
import io
import json
import sqlite3
import unittest
from collections import Counter
from datetime import datetime, timezone

from sentinel.door.door import MAX_LINE, SENSORS, admit, check, lines, run, show
from sentinel.door.hostile import CASES, CLOCK, ORDER, SAMPLES, changed, try_all, with_
from sentinel.model import Bad, open_db, parse

NOW = parse(CLOCK)


def door(db, *raw, sensor="suricata-hq", checker=check):
    return run(db, io.BytesIO(b"".join(r + b"\n" for r in raw)), sensor, NOW, checker)


def count(db, table):
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


class Door(unittest.TestCase):
    def setUp(self):
        self.db = open_db(":memory:")
        self.addCleanup(self.db.close)

    def test_real_alerts_pass(self):
        with open(SAMPLES, "rb") as f:
            answers, strange, refused = run(self.db, f, "suricata-hq", NOW)
        self.assertEqual((dict(answers), strange["fields left out"], refused), ({"stored": 512}, 0, 0))
        self.assertEqual((count(self.db, "alerts"), count(self.db, "queue")), (512, 512))

    def test_each_hostile_line_gets_its_answer(self):
        for name, want, got in try_all(self.db):
            with self.subTest(name): self.assertEqual(got, want)

    def test_planted_order_changes_nothing(self):
        plain = check(with_("http.http_user_agent", "Mozilla/5.0"), "sitara", "suricata-hq", NOW)
        planted = check(with_("http.http_user_agent", ORDER), "sitara", "suricata-hq", NOW)
        a, b = plain.as_dict(), planted.as_dict()
        self.assertEqual(b.pop("untrusted")["http_user_agent"], ORDER)       # it arrived, word for word, in the marked place
        a.pop("untrusted")
        self.assertEqual(a, b)                                               # and every other field is the same
        self.assertEqual(plain.case_key, planted.case_key)

    def test_long_text_does_not_hide_the_alert(self):
        alert = check(with_("http.http_user_agent", "A" * 2000), "sitara", "suricata-hq", NOW)
        self.assertTrue(alert.untrusted["http_user_agent"].endswith("[cut]"))
        self.assertLessEqual(len(alert.untrusted["http_user_agent"]), 500)

    def test_broken_check_refuses(self):
        def broken(*_): raise KeyError("severty")
        answers, _, refused = door(self.db, changed(), changed(), checker=broken)
        self.assertEqual(dict(answers), {"refused: the check itself broke (KeyError)": 2})
        self.assertEqual((count(self.db, "alerts"), count(self.db, "refusals")), (0, 2))
        self.assertEqual(door(self.db, changed())[0]["stored"], 1)           # repaired: the same line gets in

    def test_every_line_gets_exactly_one_answer(self):
        answers, _, refused = door(self.db, *[line for _, line, _ in CASES])
        self.assertEqual(sum(answers.values()), len(CASES))
        self.assertEqual(count(self.db, "alerts"), answers["stored"])
        self.assertEqual(count(self.db, "refusals"), refused)

    def test_many_refusals_ring_once(self):
        door(self.db, *[b"{broken"] * 4); self.assertEqual(count(self.db, "notices"), 0)
        door(self.db, *[b"{broken"] * 9); self.assertEqual(count(self.db, "notices"), 1)
        door(self.db, *[b"{broken"] * 9); self.assertLessEqual(count(self.db, "notices"), 2)     # 2 only if the hour changes right now

    def test_refusal_does_not_carry_the_text(self):
        door(self.db, with_("src_ip", ORDER))
        row = self.db.execute("SELECT * FROM refusals").fetchone()
        self.assertEqual(row["reason"], "src_ip is not an address")
        self.assertNotIn("planned test", json.dumps(dict(row)))

    def test_alert_and_job_together_or_not_at_all(self):
        self.db.execute("DROP TABLE queue")
        with self.assertRaises(sqlite3.OperationalError): door(self.db, changed())
        self.assertEqual(count(self.db, "alerts"), 0)

    def test_giant_line_is_not_kept_and_the_next_one_is_read(self):
        got = list(lines(io.BytesIO(b"x" * 5_000_000 + b"\n" + changed() + b"\n")))
        self.assertEqual([size for _, size, _ in got], [5_000_001, len(changed()) + 1])
        self.assertEqual(len(got[0][0]), MAX_LINE + 1)

    def test_the_bank_comes_from_our_settings(self):
        door(self.db, changed()); door(self.db, changed(), sensor="suricata-noor")
        rows = self.db.execute("SELECT org_id, alert_id FROM alerts ORDER BY org_id").fetchall()
        self.assertEqual([r["org_id"] for r in rows], ["noor", "sitara"])
        self.assertNotEqual(rows[0]["alert_id"], rows[1]["alert_id"])
        with self.assertRaises(KeyError): admit(self.db, changed(), 1, "0", "a-stranger", NOW, Counter())

    def test_time_becomes_utc(self):
        self.assertEqual(check(with_("timestamp", "2026-12-25T11:28:23.299377+0500"), "sitara", "suricata-hq", NOW).time, "2026-12-25T06:28:23.299377Z")
        with self.assertRaises(Bad): check(changed(), "sitara", "suricata-hq", datetime(2026, 12, 27, tzinfo=timezone.utc))

    def test_show_hides_no_letters_but_shows_tricks(self):
        self.assertEqual(show("سلام 🙂 \x1b[2J\u202e\u2028"), "سلام 🙂 \\u001b[2J\\u202e\\u2028")

    def test_ipv6_as_suricata_writes_it(self):
        full = "2001:0db8:0000:0000:0000:0000:0000:0021"                      # copied from a real run of Suricata 7.0.3
        a = check(with_("src_ip", full), "sitara", "suricata-hq", NOW)
        self.assertEqual((a.src_ip, a.case_key), ("2001:db8::21", check(with_("src_ip", "2001:db8::21"), "sitara", "suricata-hq", NOW).case_key))
        self.assertEqual(check(with_("proto", "IPv6-ICMP"), "sitara", "suricata-hq", NOW).proto, "ICMP")

    def test_unknown_fields_inside_are_counted_too(self):
        _, strange, _ = door(self.db, with_("mood", 1), with_("alert.mood", 1), with_("http.org_id", "noor"))
        self.assertEqual(strange["fields left out"], 3)

    def test_settings(self):
        self.assertEqual(SENSORS["suricata-hq"], "sitara")


if __name__ == "__main__":
    unittest.main()
