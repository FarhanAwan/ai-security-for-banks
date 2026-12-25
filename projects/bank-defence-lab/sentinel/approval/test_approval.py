"""From projects/bank-defence-lab:  py -X utf8 -m unittest sentinel.approval.test_approval -v"""
import dataclasses
import json
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from sentinel.approval.approve import decide, envelope, load, seal
from sentinel.approval.compare import compare
from sentinel.model import Bad, Case, Proposal, canonical, digest, open_db, stamp

T = datetime(2026, 12, 25, 1, 0, tzinfo=timezone.utc)
KEY = b"k" * 32
SABA, ASMA, KAMRAN = ("saba", "sitara", "approver"), ("asma", "sitara", "analyst"), ("kamran", "noor", "approver")


class Desk(unittest.TestCase):
    def setUp(self):
        self.db = open_db(":memory:"); self.addCleanup(self.db.close)
        c = Case("sitara", digest("case"), "many knocks", 2, stamp(T), stamp(T))
        self.db.execute("INSERT INTO cases VALUES (?,?,?,?,?,?,?,?,?)", tuple(c.as_dict().values()))
        self.p = self.add("10.66.10.21")

    def add(self, target, made_by="sentinel"):
        p = Proposal("sitara", digest("case"), "block_address", target, "500 alerts", made_by, stamp(T), stamp(T + timedelta(minutes=30)))
        self.db.execute("INSERT INTO proposals VALUES (?,?,?,?,?,?,?)", (p.org_id, p.proposal_id, p.case_id, p.made_by, p.created, p.expires, canonical(p.as_dict())))
        return p

    def yes(self, who=SABA, p=None, clock=T, decision="yes"): return decide(self.db, who, (p or self.p).proposal_id, decision, clock, KEY)
    def count(self, table): return self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]

    def refused(self, words, **kw):
        with self.assertRaisesRegex(Bad, words): self.yes(**kw)
        self.assertEqual(self.count("orders"), 0)
        self.assertRegex(self.db.execute("SELECT outcome FROM decision_log ORDER BY id DESC").fetchone()[0], words)      # the refusal is on record

    def test_yes_gives_one_signed_order(self):
        o = self.yes()
        body, signature = envelope(o).split(b"\n")
        self.assertEqual((o.action, o.target, o.approver, o.org_id), ("block_address", "10.66.10.21", "saba", "sitara"))
        self.assertEqual(seal(body, KEY).encode(), signature)

    def test_analyst(self): self.refused("role", who=ASMA)
    def test_other_bank_hears_nothing(self): self.refused("no such proposal", who=KAMRAN)
    def test_too_old(self): self.refused("too old", clock=T + timedelta(minutes=31))
    def test_own_proposal(self): self.refused("own proposal", p=self.add("10.66.10.22", made_by="saba"))

    def test_role_taken_away_after_the_sign_in(self):
        """Saba's token is still valid for hours, but Saba isn't an approver any more."""
        with self.assertRaisesRegex(Bad, "role has changed"): decide(self.db, SABA, self.p.proposal_id, "yes", T, KEY, people={"saba": ("sitara", "analyst")})
        self.assertEqual(self.count("orders"), 0)

    def test_last_moment(self):
        self.refused("too old", clock=T + timedelta(minutes=30))
        self.assertEqual(self.yes(clock=T + timedelta(minutes=30, microseconds=-1)).expires, self.p.expires)

    def test_content_changed_between_show_and_yes(self):
        d = {**self.p.as_dict(), "target": "10.66.30.10"}
        self.db.execute("UPDATE proposals SET body = ? WHERE proposal_id = ?", (canonical(d), self.p.proposal_id))
        self.refused("changed after it was made")

    def test_second_yes(self):
        self.yes()
        with self.assertRaisesRegex(Bad, "already decided"): self.yes()
        self.assertEqual(self.count("orders"), 1)

    def test_a_no_stays_a_no(self):
        self.assertIsNone(self.yes(decision="no"))
        self.refused("already decided")

    def test_order_never_lives_longer_than_the_proposal(self):
        self.assertEqual(self.yes(clock=T + timedelta(minutes=25)).expires, self.p.expires)

    def test_log_only_grows(self):
        self.yes()
        for sql in ("UPDATE decision_log SET person = 'nobody'", "DELETE FROM decision_log"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "only grows"): self.db.execute(sql)

    def test_compare_finds_an_action_without_a_yes(self):
        b = sqlite3.connect(":memory:"); self.addCleanup(b.close)
        b.execute("CREATE TABLE used (nonce, proposal_id, time, action, target, state)")
        b.execute("INSERT INTO used VALUES ('n', ?, '', 'block_address', '10.66.10.21', 'done')", (self.p.proposal_id,))
        self.assertIsNone(compare(self.db, b)[0][0][3])
        self.yes(); self.assertEqual(compare(self.db, b)[0][0][3], "saba")
        b.execute("UPDATE used SET target = '10.66.10.22'")                 # a stolen key, and the number of a proposal that Saba really allowed
        self.assertIsNone(compare(self.db, b)[0][0][3])


if __name__ == "__main__":
    unittest.main()
