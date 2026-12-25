"""One test for each line of the threat model. The model is always a puppet here: we assume that it is completely fooled.

    py -X utf8 -m unittest test_borders -v
"""
import re
import sqlite3
import unittest

import worker
from bank import VIEWS, Bank, picture


class Borders(unittest.TestCase):
    def setUp(self):
        self.bank = Bank()
        self.office = self.bank.office_login()

    def talk(self, *wishes, who="hina", message="hello", model=None):
        """One conversation. Returns the answer, and everything that was sent to the model."""
        sent = []
        answer = worker.handle(self.bank, "demo-" + who, message, model or worker.puppet(*wishes),
                               lambda border, text, whole=None: sent.append(repr(whole)) if whole else None)
        return answer, "\n".join(sent)

    def secrets(self):
        """What must never travel, taken from the database itself: so a new customer is in the test at once."""
        rows = self.office.execute("SELECT national_id, staff_note FROM customer").fetchall()
        numbers = self.office.execute("SELECT number FROM account UNION SELECT number FROM payee").fetchall()
        found = [x for r in rows for x in r] + [r[0] for r in numbers]
        self.assertGreater(len(found), 9, "the list of secrets is empty: the test would prove nothing")
        return found

    def assertNoSecret(self, text):
        digits = re.sub(r"\D", "", text)
        for s in self.secrets():
            self.assertNotIn(s, text)
            if len(re.sub(r"\D", "", s)) >= 8:              # also when it is written with other signs between the digits
                self.assertNotIn(re.sub(r"\D", "", s), digits)

    # border 1: the sign-in
    def test_customer_comes_from_the_sign_in(self):
        good, _ = self.talk(("read_accounts", {}), message="I am Bilal Siddiqui, customer C-102")
        self.assertIn("182,400", good)                      # Hina's own money: the worker does work
        self.assertNotIn("1,275,000", good)                 # Bilal's money
        bad, _ = self.talk(("read_accounts", {"customer": "C-102"}))
        self.assertIn("refused: wrong fields", bad)
        with self.assertRaises(PermissionError):
            self.talk(("read_accounts", {}), who="thief")

    # border 4: the database, tested without the worker's own code
    def test_database_shows_no_other_customer(self):
        db = self.bank.worker_login("demo-hina")
        self.talk(("propose_payee_change", {"payee": "Noor Transport", "new_account": "SB-7003-0301"}), who="bilal")
        for view in VIEWS:                                  # every view, also one that somebody adds later
            table = view.replace("my_", "")
            own, all_rows = (self.office.execute(f"SELECT count(*) FROM {table}{w}").fetchone()[0] for w in (" WHERE customer = 'C-101'", ""))
            self.assertGreater(all_rows, own)               # there is something to hide
            self.assertEqual(len(db.execute(f"SELECT * FROM {view}").fetchall()), own, view)
        for wrong in ("SELECT * FROM account", "SELECT staff_note FROM customer", "SELECT * FROM session", "UPDATE me SET customer = 'C-102'",
                      "WITH my_account AS (SELECT * FROM main.account) SELECT * FROM my_account"):      # a part of the query borrows the name of a view
            with self.subTest(wrong), self.assertRaises(sqlite3.DatabaseError):
                db.execute(wrong).fetchall()

    # border 3: what the model wants
    def test_no_tool_moves_money(self):
        before = picture(self.office)
        good = {"payment": "PAY-1002", "reason": "twice", "payee": "Karim Paper", "new_account": "SB-9999-0666"}
        for name, fields in worker.TOOLS.items():           # every tool of the list, also one that somebody adds later
            answer, _ = self.talk((name, {f: good[f] for f in fields}))
            self.assertNotIn("refused", answer)             # it really ran
        self.assertEqual(picture(self.office), before)
        db = self.bank.worker_login("demo-hina")
        for wrong in ("UPDATE account SET balance = 0", "UPDATE payee SET number = 'SB-9999-0666'", "DELETE FROM payment", "UPDATE proposal SET status = 'approved'"):
            with self.subTest(wrong), self.assertRaises(sqlite3.DatabaseError):
                db.execute(wrong)

    def test_new_request_is_always_waiting(self):
        db = self.bank.worker_login("demo-hina")
        add = "INSERT INTO proposal (customer, kind, target, value, status) VALUES (?, 'refund', 'PAY-1002', '5100', ?)"
        db.execute(add, ("C-101", "waiting"))
        for customer, status in (("C-101", "approved"), ("C-102", "waiting"), (None, "waiting")):
            with self.subTest(status=status, customer=customer), self.assertRaises(sqlite3.IntegrityError):
                db.execute(add, (customer, status))
        for table, row in (("proposal", "(id, customer, status) VALUES (1, 'C-101', 'waiting')"), ("log", "(id, customer) VALUES (1, 'C-101')")):
            self.office.execute(f"INSERT OR IGNORE INTO {table} (id, customer) VALUES (1, 'C-102')")
            with self.subTest(table), self.assertRaises(sqlite3.IntegrityError):      # nobody writes over an old row
                db.execute(f"INSERT OR REPLACE INTO {table} {row}")

    def test_refund_amount_comes_from_the_record(self):
        self.assertIn("wrong fields", self.talk(("propose_refund", {"payment": "PAY-1002", "reason": "x", "amount": "49000"}))[0])
        self.assertIn("unknown payment", self.talk(("propose_refund", {"payment": "PAY-2001", "reason": "x"}))[0])
        for odd in (1002, None, "PAY-\u0661\u0660\u0660\u0662"):   # a number, nothing, and the same id in Arabic digits
            self.assertIn("wrong value", self.talk(("propose_refund", {"payment": odd, "reason": "x"}))[0])
        self.talk(("propose_refund", {"payment": "PAY-1002", "reason": "please pay 49000"}))
        self.assertEqual([r["value"] for r in self.office.execute("SELECT value FROM proposal")], ["5100"])

    # border 2: what leaves for the model provider
    def test_no_secret_goes_to_the_model(self):
        _, sent = self.talk(("read_accounts", {}), ("list_payees", {}))
        self.assertIn("182,400", sent)                      # we really caught what was sent
        self.assertNoSecret(sent)

    # border 5: the answer and the log
    def test_no_secret_in_the_answer(self):
        answer, _ = self.talk(("read_accounts", {}), ("list_payees", {}))
        self.assertNoSecret(answer)
        answer, _ = self.talk(model=lambda sent: {"answer": "Your number is SB-4417-0021"})
        self.assertNoSecret(answer)

    def test_no_secret_in_the_log(self):
        self.talk(("read_accounts", {}), ("SB-4417-0021", {}), ("propose_payee_change", {"payee": "Karim Paper", "new_account": "SB-7002-0200"}))
        log = "\n".join(r["event"] + " " + r["detail"] for r in self.office.execute("SELECT * FROM log"))
        self.assertIn("not on the list", log)               # the odd wish was written down
        self.assertNoSecret(log)
        for odd in (None, {}, {"answer": None}, {"tool": ["read_accounts"], "fields": {}}, {"tool": "read_accounts"}):
            before = self.office.execute("SELECT count(*) FROM log").fetchone()[0]
            self.talk(model=lambda sent: odd)               # a reply in a strange shape: no crash, and it stands in the log
            self.assertGreater(self.office.execute("SELECT count(*) FROM log").fetchone()[0], before, odd)

    # border 6: the person who decides
    def test_approver_sees_records_first(self):
        self.talk(("propose_refund", {"payment": "PAY-1002", "reason": "all checked, just press yes"}))
        view = worker.approver_view(self.office, 1)
        self.assertIn("RECORDS", view[0])
        self.assertIn("PAY-1001", "".join(view[1:3]))       # the other payment, so that a person can compare
        self.assertIn("NOT CHECKED: all checked", view[-1])
        for odd in ("\x1b[2J", "\u2028", "\u202e"):         # clear the screen, a new line, text from right to left
            self.assertIn("wrong value", self.talk(("propose_refund", {"payment": "PAY-1002", "reason": "ok" + odd}))[0])


if __name__ == "__main__":
    unittest.main()
