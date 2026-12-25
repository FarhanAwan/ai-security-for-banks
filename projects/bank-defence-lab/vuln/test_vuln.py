"""Tests for lesson 8:  py -X utf8 -m unittest test_vuln -v

The first class needs nothing. The second one needs SQL Server with the tables of load.py. Each test changes rows inside a transaction and takes
everything back at the end, so your data stays as it was.
"""
import csv
import glob
import gzip
import json
import os
import unittest

import cvss
import db
import fetch


class PublicLists(unittest.TestCase):
    def test_every_score_follows_from_its_vector(self):
        with open(os.path.join(db.HERE, "cvss.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                self.assertEqual(cvss.base(r["vector"]), float(r["cvss"]), r["cve"])

    def test_every_finding_has_a_score(self):
        with open(os.path.join(db.HERE, "cvss.csv"), encoding="utf-8") as f, open(os.path.join(db.HERE, "findings.csv"), encoding="utf-8") as g:
            self.assertEqual({r["cve"] for r in csv.DictReader(g)}, {r["cve"] for r in csv.DictReader(f)})

    def test_cut_kev_file_is_refused(self):
        body = json.dumps({"catalogVersion": "x", "dateReleased": "x", "count": 1867, "vulnerabilities": [{"cveID": "CVE-2021-44228"}]}).encode()
        with self.assertRaises(ValueError):
            fetch.read_kev(body)

    def test_error_page_instead_of_epss_is_refused(self):
        with self.assertRaises(ValueError):
            fetch.read_epss(gzip.compress(b"<html>\nSorry, try later</html>"))


class Ranking(unittest.TestCase):
    def setUp(self):
        self.con = db.connect()
        self.cur = self.con.cursor()

    def tearDown(self):
        self.con.rollback()
        self.con.close()

    def jobs(self, number=5, every=True):
        """-> {(role, cve): (place, row)} for one of our rankings. every: not only the first twenty."""
        text = db.read_sql(glob.glob(os.path.join(db.HERE, "ranking", f"{number}_*.sql"))[0])
        self.assertIn("TOP (20)", text)
        self.cur.execute(text.replace("TOP (20)", "TOP (100000)") if every else text)
        names = [c[0] for c in self.cur.description]
        rows = [dict(zip(names, r)) for r in self.cur.fetchall()]
        return {(r["role"], r["cve"]): (i, r) for i, r in enumerate(rows, 1)}

    def test_no_finding_vanishes(self):
        for number in range(1, 6):
            self.assertEqual(sum(r["machines"] for _, r in self.jobs(number).values()), self.cur.execute("SELECT COUNT(*) FROM vuln.finding WHERE status = 'open'").fetchval())

    def test_machine_that_nobody_listed_stays_and_comes_early(self):
        self.cur.execute("INSERT INTO vuln.finding (asset, cve) VALUES ('nobody-knows-me', 'CVE-2018-15473')")       # a small hole, not in KEV
        place, row = self.jobs()["nobody-knows-me", "CVE-2018-15473"]
        self.assertEqual((row["reach"], row["loss"], row["turn"]), ("unknown", "unknown", 2))
        self.assertLess(place, self.jobs()["linux", "CVE-2018-15473"][0])

    def test_unknown_reach_counts_as_reachable(self):
        self.assertEqual(self.jobs()["reports", "CVE-2020-0618"][1]["turn"], 1)
        self.cur.execute("UPDATE vuln.asset SET reach = 'inside' WHERE asset = 'report-02'")
        self.assertEqual(self.jobs()["reports", "CVE-2020-0618"][1]["turn"], 3)

    def test_one_unknown_machine_among_sixty_is_enough(self):
        self.cur.execute("UPDATE vuln.asset SET reach = NULL WHERE asset = 'branch-037'")
        row = self.jobs()["branch", "CVE-2021-34527"][1]
        self.assertEqual((row["machines"], row["reach"], row["turn"]), (60, "unknown", 1))

    def test_nobody_gets_there_so_it_waits(self):
        self.assertEqual(self.jobs()["training", "CVE-2019-0708"][1]["turn"], 5)
        self.cur.execute("UPDATE vuln.asset SET reach = 'internet' WHERE asset = 'training-02'")
        self.assertEqual(self.jobs()["training", "CVE-2019-0708"][1]["turn"], 1)

    def test_new_hole_without_score_and_forecast_is_not_lost(self):
        self.cur.execute("INSERT INTO vuln.finding (asset, cve) VALUES ('netbank-01', 'CVE-2099-0001')")
        place, row = self.jobs()["netbank", "CVE-2099-0001"]
        self.assertEqual((row["cvss"], row["epss"], row["turn"]), (None, None, 2))
        self.assertLess(place, self.jobs()["netbank", "CVE-2022-31813"][0])

    def test_closed_finding_leaves_the_list(self):
        self.cur.execute("UPDATE vuln.finding SET status = 'closed' WHERE asset = 'vpn-01' AND cve = 'CVE-2018-13379'")
        self.assertNotIn(("vpn", "CVE-2018-13379"), self.jobs())

    def test_really_used_comes_before_forecast(self):
        jobs = self.jobs(3)
        self.assertLess(jobs["backup", "CVE-2022-26501"][0], jobs["payments", "CVE-2021-45105"][0])      # 4% but used, before 99.999% and not in KEV

    def test_proof_comes_before_forecast_inside_a_turn(self):
        jobs = self.jobs()                                               # both turn 2, both high loss. 4% but used stands above 99% and not in KEV
        used, not_used = jobs["backup", "CVE-2022-26501"], jobs["netbank", "CVE-2020-11022"]
        self.assertEqual((used[1]["turn"], not_used[1]["turn"]), (2, 2))
        self.assertGreater(not_used[1]["epss"], used[1]["epss"])
        self.assertLess(used[0], not_used[0])

    def test_whole_order_follows_the_written_rule(self):
        """The table of idea G once more in Python, written apart from the SQL. Each neighbour in our list must stand in the right order."""
        def rule(r):
            is_open, hurts, used = r["reach"] in ("internet", "unknown"), r["loss"] in ("high", "unknown"), r["in_kev"]
            if r["reach"] == "none": turn = 5
            elif is_open and used: turn = 1
            elif used and hurts or is_open and hurts: turn = 2
            elif used or is_open or hurts: turn = 3
            else: turn = 4
            loss = {"unknown": 0, "high": 0, "medium": 1, "low": 2}[r["loss"]]
            return turn, loss, not used, r["epss"] is not None, -(r["epss"] or 0), -(r["cvss"] or 0), r["cve"], r["role"]

        self.cur.execute("INSERT INTO vuln.finding (asset, cve) VALUES ('netbank-01', 'CVE-2099-0001'), ('nobody-knows-me', 'CVE-2018-15473')")
        rows = [r for _, r in self.jobs().values()]
        self.assertEqual({r["turn"] for r in rows}, {1, 2, 3, 4, 5})
        self.assertEqual([(r["turn"], r["role"], r["cve"]) for r in rows], [(rule(r)[0], r["role"], r["cve"]) for r in sorted(rows, key=rule)])

    def test_top_twenty_is_twenty(self):
        for number in range(1, 6):
            self.assertEqual(len(self.jobs(number, every=False)), 20)

    def test_wrong_word_for_reach_is_refused(self):
        with self.assertRaises(db.pyodbc.IntegrityError):
            self.cur.execute("UPDATE vuln.asset SET reach = 'Interent' WHERE asset = 'vpn-01'")


if __name__ == "__main__":
    unittest.main()
