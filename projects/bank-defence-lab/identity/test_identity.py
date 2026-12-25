"""py -X utf8 test_identity.py            (needs SQL Server for the last two classes)

Vault runs without a database. Spraying and Paths build the invented data new first.
"""
import datetime as dt
import unittest

import pyodbc

import hashes
import ident_db
import store


class Vault(unittest.TestCase):
    def test_right_and_wrong_password(self):
        stored = store.make("seven blue trucks waiting")
        self.assertTrue(store.check("seven blue trucks waiting", stored))
        self.assertFalse(store.check("seven blue trucks waitin", stored))

    def test_same_password_looks_different(self):
        self.assertNotEqual(store.make("mango season in june"), store.make("mango season in june"))
        self.assertEqual(sorted(hashes.groups({w: hashes.sha(p) for w, p in hashes.PEOPLE.items()})), [2, 3])

    def test_old_numbers_still_work_but_are_noticed(self):
        old = store.make("mango season in june", log_n=14)
        self.assertTrue(store.check("mango season in june", old))
        self.assertTrue(store.is_old(old))
        self.assertFalse(store.is_old(store.make("mango season in june")))

    def test_policy(self):
        self.assertFalse(store.allowed("Sitara2026!"))
        self.assertFalse(store.allowed("SitaraBank2026Sitara"))          # long, but on the list
        self.assertTrue(store.allowed("cricket under lights"))


class WithDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ident_db.setup()
        cls.con = pyodbc.connect(ident_db.CONNECT, autocommit=True)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def column(self, sql, *values):
        return {row[0] for row in self.con.execute(sql, *values)}


class Spraying(WithDatabase):
    def test_a_rule_per_account_misses_it(self):
        self.assertEqual(self.column("SELECT account FROM ident.alarm_account"), {"s017", "s200"})

    def test_a_rule_per_source_sees_it_but_also_a_branch(self):
        self.assertEqual(self.column("SELECT source FROM ident.alarm_source"), {"203.0.113.50", "10.66.11.1"})

    def test_the_better_rule_leaves_the_branch_alone(self):
        self.assertEqual(self.column("SELECT source FROM ident.alarm_source_better"), {"203.0.113.50"})

    def test_the_patient_one_is_seen_only_by_the_rule_for_the_whole_bank(self):
        self.assertFalse(self.column("SELECT source FROM ident.alarm_source WHERE source LIKE '192.0.2.%'"))
        hours = self.con.execute("SELECT COUNT(*), MIN(accounts) FROM ident.alarm_slow WHERE sources = 12").fetchone()
        self.assertEqual(tuple(hours), (14, 15))

    def test_the_edges_of_the_windows(self):
        """12 guesses from inside Multan in the evening of its honest Monday, and 7 + 7 around a full hour from 14 addresses."""
        con = pyodbc.connect(ident_db.CONNECT, autocommit=False)
        try:
            evening, night = dt.datetime(2026, 12, 21, 20), dt.datetime(2026, 12, 22, 2, 46)
            strangers = [a for a in ident_db.STAFF if ident_db.address(a) != "10.66.11.1"][:14]
            rows = [(evening + dt.timedelta(seconds=20 * n), "10.66.11.1", a) for n, a in enumerate(strangers[:12])]
            rows += [(night + dt.timedelta(minutes=2 * n), f"198.51.100.{100 + n}", a) for n, a in enumerate(strangers)]
            con.cursor().executemany("INSERT ident.signin VALUES (?, ?, ?, ?, 0)", [(90000 + n, *row) for n, row in enumerate(rows)])
            self.assertIn("10.66.11.1", {r.source for r in con.execute("SELECT source FROM ident.alarm_source_better")})
            self.assertEqual(con.execute("SELECT MAX(accounts) FROM ident.alarm_slow WHERE hour_utc >= '2026-12-22'").fetchval(), 14)
        finally:
            con.rollback()
            con.close()

    def test_no_alarm_on_the_quiet_days(self):
        self.assertFalse(self.column("SELECT 1 FROM ident.alarm_source_better WHERE first_at < '2026-12-21'"))
        self.assertFalse(self.column("SELECT 1 FROM ident.alarm_slow WHERE hour_utc < '2026-12-21'"))


class Paths(WithDatabase):
    PEOPLE = "SELECT name FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND kind = 'person'"

    def test_before_and_after_the_cut(self):
        self.assertEqual(len(self.column(self.PEOPLE)), 244)
        with open(ident_db.HERE + "/cut.sql", encoding="utf-8") as file:
            self.con.execute(file.read())
        self.assertEqual(self.column(self.PEOPLE), {"admin-rehan", "admin-saba"})
        self.assertIn("svc-backup", self.column("SELECT name FROM ident.ways_to('Backup readers', NULL)"))


if __name__ == "__main__":
    unittest.main()
