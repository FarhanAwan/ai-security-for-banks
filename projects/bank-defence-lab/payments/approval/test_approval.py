"""Each protection has at least one test. The tests need SQL Server.   py -X utf8 -m unittest test_approval"""
import os
import threading
import unittest

import service
from db import connect, run_file, run_sql, short
from service import BILL, LANDLORD, MINE, STRANGER, Service

SCRIPT = os.environ.get("APPROVAL_SQL")         # break_it.py puts a damaged script here


class Approval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if SCRIPT:
            with open(SCRIPT, encoding="utf-8") as f: run_sql(f.read())
        else: run_file("02_right.sql")
        cls.admin = connect()                    # the owner of the database: may do everything
        service.fill(cls.admin)

    @classmethod
    def tearDownClass(cls): cls.admin.close()

    def setUp(self):
        self.admin.execute("UPDATE pay.customer SET open_tries = 0, phone_changed_at = NULL")
        self.s = Service()

    def tearDown(self): self.s.con.close()

    def paid(self, amount=1500, to=BILL):
        """A payment whose code is on the phone. Returns (payment, code)."""
        pid = self.s.new_payment(501, MINE, to, amount)
        self.assertEqual(self.s.send(501, pid), "sent")
        return pid, self.s.phone[-1][0]

    def left(self, pid):
        return self.admin.execute("SELECT to_account, amount FROM pay.released WHERE payment_id = ?", pid).fetchall()

    @staticmethod
    def wrong(code, i=1): return f"{(int(code) + i) % 1_000_000:06d}"

    def at_once(self, pid, codes):
        services, out = [Service() for _ in codes], [None] * len(codes)
        gate = threading.Barrier(len(codes))

        def one(i):
            gate.wait()
            try: out[i] = services[i].check(501, pid, codes[i])
            except Exception as ex: out[i] = short(ex)
        threads = [threading.Thread(target=one, args=(i,)) for i in range(len(codes))]
        for t in threads: t.start()
        for t in threads: t.join()
        for x in services: x.con.close()
        return out

    # --- the normal way
    def test_right_code_pays_once(self):
        pid, code = self.paid()
        self.assertEqual(self.s.check(501, pid, code), "approved")
        self.assertEqual([(r.to_account, float(r.amount)) for r in self.left(pid)], [(BILL, 1500.0)])

    def test_code_with_leading_zeros(self):
        real, service.new_code = service.new_code, lambda: "000417"
        try: pid, code = self.paid()
        finally: service.new_code = real
        self.assertEqual(self.s.check(501, pid, "417"), "wrong")
        self.assertEqual(self.s.check(501, pid, "000417"), "approved")

    # --- the code belongs to this payment, payee and amount
    def test_code_of_another_payment(self):
        first, code = self.paid(1500)
        second, _ = self.paid(40000)
        self.assertEqual(self.s.check(501, second, code), "wrong")
        self.assertEqual(self.left(second), [])

    def test_changed_content_kills_the_code(self):
        # somebody with all rights switches the trigger off and changes the row. The hash still notices.
        for change in (f"to_account = '{STRANGER}'", "amount = 450000", "to_holder = N'Somebody'"):
            pid, code = self.paid()
            self.admin.execute("ALTER TABLE pay.payment DISABLE TRIGGER ALL")
            try: self.admin.execute(f"UPDATE pay.payment SET {change} WHERE payment_id = ?", pid)
            finally: self.admin.execute("ALTER TABLE pay.payment ENABLE TRIGGER ALL")
            self.assertEqual(self.s.check(501, pid, code), "wrong", change)
            self.assertEqual(self.left(pid), [])

    def test_change_between_reading_and_checking(self):
        # the worst moment: the hash is already calculated, the procedure has not started yet
        pid, code = self.paid()

        def change():
            try: self.admin.execute(f"UPDATE pay.payment SET to_account = '{STRANGER}' WHERE payment_id = ?", pid)
            except Exception as ex: self.said = short(ex)
        self.said = "nothing stopped the change"
        self.s.check(501, pid, code, between=change)
        self.assertEqual(self.left(pid)[0].to_account, BILL, self.said)
        self.assertIn("50010", self.said)

    def test_another_customer(self):
        pid, code = self.paid()
        self.assertEqual(self.s.check(502, pid, code), "closed")

    # --- the tries
    def test_three_tries_then_closed(self):
        pid, code = self.paid()
        self.assertEqual([self.s.check(501, pid, self.wrong(code, i)) for i in (1, 2, 3)], ["wrong"] * 3)
        self.assertEqual(self.s.check(501, pid, code), "closed")          # even the right one

    def test_twenty_wrong_codes_at_once(self):
        pid, code = self.paid()
        out = self.at_once(pid, [self.wrong(code, i + 1) for i in range(20)])
        self.assertEqual((out.count("wrong"), out.count("closed")), (3, 17), out)

    def test_new_code_gives_no_new_tries(self):
        pid, code = self.paid()
        for i in (1, 2): self.s.check(501, pid, self.wrong(code, i))
        self.assertEqual(self.s.send(501, pid), "sent")
        code = self.s.phone[-1][0]
        self.assertEqual(self.s.check(501, pid, self.wrong(code)), "wrong")
        self.assertEqual(self.s.check(501, pid, code), "closed")

    def test_many_payments_one_customer(self):
        seen = []
        for _ in range(4):
            pid, code = self.paid()
            seen += [self.s.check(501, pid, self.wrong(code, i)) for i in (1, 2, 3)]
        self.assertEqual((seen.count("wrong"), seen.count("customer locked")), (9, 3), seen)

    def test_caller_cannot_take_the_try_back(self):
        # a program that forgets to commit, or rolls back on purpose: it must get no answer at all
        pid, code = self.paid()
        digest = service.bind(self.wrong(code), self.s._read(501, pid), self.s.key)
        con = connect("pay_app")
        con.autocommit = False
        try: said = con.execute("EXEC pay.check_code 501, ?, ?", pid, digest).fetchval()
        except Exception as ex: said = short(ex)
        con.rollback(); con.close()
        self.assertIn("50012", said, "an answer without a paid try")
        # the same for send_code: 'sent' lets a message go out, so nobody may take the count of messages back
        con = connect("pay_app")
        con.autocommit = False
        with self.assertRaises(Exception) as e: con.execute("EXEC pay.send_code 501, ?, ?", pid, digest)
        con.rollback(); con.close()
        self.assertIn("50012", short(e.exception))

    def test_implicit_transactions(self):
        # the same trap through a session setting: BEGIN TRAN then counts to 2, and one COMMIT is not enough
        pid, code = self.paid()
        digest = service.bind(self.wrong(code), self.s._read(501, pid), self.s.key)
        con = connect("pay_app")
        con.execute("SET IMPLICIT_TRANSACTIONS ON")
        self.assertEqual(con.execute("EXEC pay.check_code 501, ?, ?", pid, digest).fetchval(), "wrong")
        con.execute("IF @@TRANCOUNT > 0 ROLLBACK"); con.close()
        self.assertEqual(self.admin.execute("SELECT tries FROM pay.code WHERE payment_id = ?", pid).fetchval(), 1)

    def test_a_reader_cannot_take_the_try_back(self):
        # The report user may only SELECT, but a SELECT can hold a lock. If check_code fails on that lock AFTER the comparison,
        # the try comes back, and the line number of the error tells whether the code was right.
        pid, code = self.paid()
        p = self.s._read(501, pid)
        reader, con = connect("pay_reader"), connect("pay_app")
        reader.autocommit = False
        for table in ("pay.try_log", "pay.released"):
            reader.execute(f"SELECT COUNT(*) FROM {table} WITH (TABLOCK, HOLDLOCK)").fetchval()
        seen = [con.execute("SET NOCOUNT ON; SET LOCK_TIMEOUT 200; BEGIN TRY EXEC pay.check_code 501, ?, ? END TRY "
                            "BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK; SELECT CONCAT(ERROR_NUMBER(), ' in line ', ERROR_LINE()) END CATCH",
                            pid, service.bind(c, p, self.s.key)).fetchval() for c in (self.wrong(code), code)]
        reader.rollback(); reader.close(); con.close()
        self.assertTrue(seen[0].startswith("1222"), seen)
        self.assertEqual(seen[0], seen[1], "the error tells a wrong code from the right one, and no try was paid")

    # --- one use, short life
    def test_twenty_right_codes_at_once(self):
        pid, code = self.paid()
        out = self.at_once(pid, [code] * 20)
        self.assertEqual((out.count("approved"), out.count("closed")), (1, 19), out)
        self.assertEqual(len(self.left(pid)), 1)

    def test_expired(self):
        pid, code = self.paid()
        self.admin.execute("UPDATE pay.code SET expires_at = DATEADD(second, -1, SYSUTCDATETIME()) WHERE payment_id = ?", pid)
        self.assertEqual(self.s.check(501, pid, code), "closed")

    def test_customer_says_no(self):
        pid, code = self.paid()
        self.assertEqual(self.s.cancel(501, pid), "cancelled")
        self.assertEqual(self.s.check(501, pid, code), "closed")

    # --- cooling time
    def test_new_payee_and_large_amount_waits(self):
        pid = self.s.new_payment(501, MINE, LANDLORD, 90000)
        self.assertEqual((self.s.send(501, pid), self.s.phone), ("wait", []))
        self.admin.execute("UPDATE pay.payee SET added_at = DATEADD(hour, -25, SYSUTCDATETIME()) WHERE account = ?", LANDLORD)
        try: self.assertEqual(self.s.send(501, pid), "sent")              # the pause also ends
        finally: self.admin.execute("UPDATE pay.payee SET added_at = SYSUTCDATETIME() WHERE account = ?", LANDLORD)

    def test_new_phone_and_new_payee_waits(self):
        self.admin.execute("UPDATE pay.customer SET phone_changed_at = SYSUTCDATETIME() WHERE customer_id = 501")
        small = self.s.new_payment(501, MINE, LANDLORD, 900)
        old = self.s.new_payment(501, MINE, BILL, 90000)
        self.assertEqual((self.s.send(501, small), self.s.send(501, old)), ("wait", "sent"))

    # --- what is stored, sent and allowed
    def test_table_holds_no_code(self):
        pid, code = self.paid()
        row = self.admin.execute("SELECT * FROM pay.code WHERE payment_id = ?", pid).fetchone()
        p = self.s._read(501, pid)
        self.assertNotIn(code, [str(x) for x in row])
        self.assertNotEqual(row.code_hash, service.bind(code, p, b"a guess"))

    def test_message_says_what_happens(self):
        self.paid(1500)
        code, text = self.s.phone[-1]
        for part in ("1,500.00", "City Power", "1500", code): self.assertIn(part, text)
        self.assertLess(text.index("PAY"), text.index(code))
        self.assertLessEqual(len(text), 160)

    def test_application_has_only_its_doors(self):
        for sql in ("SELECT * FROM pay.code", "UPDATE pay.payment SET amount = 1", "UPDATE pay.code SET tries = 0",
                    "INSERT pay.released (payment_id, to_account, amount) VALUES (1, 'x', 1)"):
            with self.assertRaises(Exception, msg=sql) as e: self.s.con.execute(sql)
            self.assertIn("denied", str(e.exception))


if __name__ == "__main__":
    unittest.main()
