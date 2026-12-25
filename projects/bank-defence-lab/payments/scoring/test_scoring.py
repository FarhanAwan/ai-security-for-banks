"""Tests of lesson 16: py -X utf8 -m unittest test_scoring -v

They need the data (make_data.py). Every test works inside a transaction and rolls it back, so your tables stay as they are.
"""
import re
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import make_data

HERE = Path(__file__).resolve().parent
SIGNS = sorted((HERE / "signs").glob("*.sql"))
T = datetime(2026, 12, 2, 12, 0)                                 # a Wednesday in the tuning week


class Data(unittest.TestCase):
    def test_same_seed_same_bank(self):
        make_data.PEOPLE, old = 1100, make_data.PEOPLE
        try:
            self.assertEqual(make_data.Bank(5).build(), make_data.Bank(5).build())
        finally:
            make_data.PEOPLE = old

    def test_no_sign_reads_the_answers(self):
        for path in SIGNS:
            code = re.sub(r"--.*", "", path.read_text(encoding="utf-8"))
            code = re.sub(r"EXEC score\.both_numbers.*", "", code)
            self.assertNotRegex(code, r"truth|payments|story|kind", path.name)


class Signs(unittest.TestCase):
    def setUp(self):
        self.db = make_data.connect()
        self.c = self.db.cursor()
        self.n = 90_000_000
        if "future" not in self.id():                            # small cases need an empty bank. The rollback brings yours back
            self.c.execute("TRUNCATE TABLE score.transfers; TRUNCATE TABLE score.signins; TRUNCATE TABLE score.hits")

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def sign_in(self, who, at, device="dA", city="Karachi", ok=1):
        self.n += 1
        self.c.execute("INSERT score.signins VALUES (?,?,?,?,?,?)", self.n, who, at, device, city, ok)
        return self.n

    def pay(self, who, to, amount, at, signin):
        self.n += 1
        self.c.execute("INSERT score.transfers VALUES (?,?,?,?,?,?)", self.n, who, to, amount, at, signin)
        return self.n

    def hits(self, number, only=90_000_000, before=None):
        for _ in make_data.run_file(self.c, next(p for p in SIGNS if p.name.startswith(str(number)))):
            pass
        sql = "SELECT h.transfer_id FROM score.hits h JOIN score.transfers t ON t.transfer_id = h.transfer_id WHERE h.sign LIKE ? AND h.transfer_id > ?"
        name = re.search(r"\d_(\w+)\.sql", next(p.name for p in SIGNS if p.name.startswith(str(number)))).group(1)
        rows = self.c.execute(sql + (" AND t.at < ?" if before else ""), *([name, only] + ([before] if before else []))).fetchall()
        return {r[0] for r in rows}

    def test_new_device(self):
        self.sign_in("T1", T - timedelta(days=9))
        old = self.pay("T1", "T9", 100, T, self.sign_in("T1", T))
        new = self.pay("T1", "T9", 100, T, self.sign_in("T1", T, "dB"))
        self.sign_in("T2", T - timedelta(days=9), "dC", ok=0)              # a failed try doesn't make a device known
        tried = self.pay("T2", "T9", 100, T, self.sign_in("T2", T, "dC"))
        self.assertEqual(self.hits(1), {new, tried})
        self.assertNotIn(old, self.hits(1))

    def test_many_failures(self):
        for who, n in (("T1", 5), ("T2", 4)):
            for k in range(n):
                self.sign_in(who, T - timedelta(minutes=k + 1), f"x{k}", None, 0)
        five = self.pay("T1", "T9", 100, T, self.sign_in("T1", T))
        self.pay("T2", "T9", 100, T, self.sign_in("T2", T))
        self.assertEqual(self.hits(2), {five})

    def test_travel(self):
        for who, first, hours in (("T1", "Dubai", 1), ("T2", "Dubai", 9), ("T3", None, 1), ("T4", "Karachi", 0)):
            self.sign_in(who, T - timedelta(hours=hours), city=first)
        got = {who: self.pay(who, "T9", 100, T, self.sign_in(who, T)) for who in ("T1", "T2", "T3", "T4")}
        self.assertEqual(self.hits(3), {got["T1"]})

    def test_new_receiver(self):
        s = self.sign_in("T1", T)
        self.pay("T1", "T8", 100, T - timedelta(hours=30), s)
        self.pay("T1", "T8", 100, T, s)                                    # known since 30 hours
        first, second = self.pay("T1", "T9", 100, T, s), self.pay("T1", "T9", 100, T + timedelta(minutes=2), s)
        self.pay("T1", "ELECTRIC", 100, T, s)
        got = self.hits(4)
        self.assertTrue({first, second} <= got)                            # the second payment to a stranger is still new
        self.assertEqual(len(got), 3)                                      # and the very first one, 30 hours ago

    def test_large_amount(self):
        s = self.sign_in("T1", T)
        first = self.pay("T1", "T8", 30000, T - timedelta(days=5), s)      # no history yet, so 30,000 is large
        double = self.pay("T1", "T8", 60000, T, s)
        big = self.pay("T1", "T8", 60001, T + timedelta(minutes=1), s)
        bigger = self.pay("T1", "T8", 70000, T + timedelta(minutes=2), s)  # a large one a minute ago doesn't make this one normal
        self.assertEqual(self.hits(5), {first, big, bigger})
        self.assertNotIn(double, self.hits(5))

    def test_many_new_payers_only_looks_back(self):
        pays = [self.pay(f"T{k}", "T9", 100, T + timedelta(minutes=k), self.sign_in(f"T{k}", T)) for k in range(1, 6)]
        self.assertEqual(self.hits(6), set(pays[3:]))                      # payer 1 to 3 pass: nobody can know it yet

    def test_no_sign_knows_the_future(self):
        """Delete everything after the attack night's 3 o'clock. What was decided before must stay the same."""
        cut = datetime(2026, 12, 3, 3, 0)
        before = {number: self.hits(number, 0, cut) for number in range(1, 7)}
        self.c.execute("DELETE score.transfers WHERE at >= ?; DELETE score.signins WHERE at >= ?", cut, cut)
        for number in before:
            with self.subTest(sign=number):
                self.assertEqual(self.hits(number, 0, cut), before[number])


if __name__ == "__main__":
    unittest.main()
