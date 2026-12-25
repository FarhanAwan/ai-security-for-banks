"""Each control has at least one test. The tests need SQL Server.   py -X utf8 -m unittest test_controls"""
import os
import threading
import time
import unittest

import watch
from db import HERE, connect, run_file, run_sql, short

SCRIPT = os.environ.get("CONTROLS_SQL")          # break_it.py puts a damaged script here
APPROVE = "EXEC ctl.approve ?, ?, ?"


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if SCRIPT:
            with open(SCRIPT, encoding="utf-8") as f: run_sql(f.read())
        else: run_file("02_controls.sql")
        cls.admin = connect()
        for who in ("bilal", "hina", "omar_desk", "omar_admin", "job", "audit"): setattr(cls, who, connect("ctl_" + who))

    @classmethod
    def tearDownClass(cls):
        for who in ("bilal", "hina", "omar_desk", "omar_admin", "job", "audit", "admin"): getattr(cls, who).close()

    def ask(self, who=None, limit=500000):
        return (who or self.bilal).execute("EXEC ctl.ask 'SITA-0042', ?, N'A reason for the test'", limit).fetchval()

    def row(self, rid): return self.admin.execute("SELECT * FROM ctl.request WHERE request_id = ?", rid).fetchone()

    def last(self): return self.audit.execute("SELECT TOP (1) * FROM ctl.admin_log ORDER BY seq DESC").fetchone()

    def denied(self, con, sql, *args):
        with self.assertRaises(Exception, msg=sql) as e: con.execute(sql, *args)
        self.assertIn("denied", short(e.exception))

    # --- two people
    def test_normal_way(self):
        rid = self.ask()
        self.assertEqual(self.hina.execute(APPROVE, rid, "SITA-0042", 500000).fetchval(), "approved")
        self.assertEqual(self.job.execute("EXEC ctl.apply_request ?", rid).fetchval(), "applied")
        r = self.admin.execute("SELECT limit_pkr, request_id FROM ctl.customer_limit WHERE account = 'SITA-0042'").fetchone()
        self.assertEqual((int(r.limit_pkr), r.request_id), (500000, rid))
        self.assertEqual(self.job.execute("EXEC ctl.apply_request ?", rid).fetchval(), "nothing to apply")

    def test_two_logins_are_one_person(self):
        rid = self.ask(self.omar_desk)
        self.assertEqual(self.omar_admin.execute(APPROVE, rid, "SITA-0042", 500000).fetchval(), "refused: same person")
        self.assertIsNone(self.row(rid).approved_by)

    def test_the_table_itself_refuses(self):
        rid = self.ask()
        with self.assertRaises(Exception) as e:          # even the owner of the database gets this answer
            self.admin.execute("UPDATE ctl.request SET approved_by = made_by, approved_at = SYSUTCDATETIME() WHERE request_id = ?", rid)
        self.assertIn("two_people", short(e.exception))

    def test_two_checkers_at_once(self):
        rid, out, gate = self.ask(), [None] * 10, threading.Barrier(10)
        cons = [connect("ctl_hina") for _ in out]

        def one(i):
            gate.wait()
            try: out[i] = cons[i].execute(APPROVE, rid, "SITA-0042", 500000).fetchval()
            except Exception as ex: out[i] = short(ex)
        threads = [threading.Thread(target=one, args=(i,)) for i in range(10)]
        for t in threads: t.start()
        for t in threads: t.join()
        for c in cons: c.close()
        self.assertEqual((out.count("approved"), out.count("refused: closed")), (1, 9), out)

    # --- a changed request
    def test_change_removes_the_approval(self):
        rid = self.ask()
        self.hina.execute(APPROVE, rid, "SITA-0042", 500000).fetchval()
        self.bilal.execute("UPDATE ctl.request SET new_limit = 5000000 WHERE request_id = ?", rid)
        self.assertIsNone(self.row(rid).approved_by)
        self.assertEqual(self.job.execute("EXEC ctl.apply_request ?", rid).fetchval(), "nothing to apply")
        self.assertEqual(self.last().action, "apply")

    def test_who_changes_becomes_the_maker(self):
        rid = self.ask()                                 # Bilal asks, Omar changes the number and approves with his second login
        self.omar_desk.execute("UPDATE ctl.request SET new_limit = 3000000 WHERE request_id = ?", rid)
        self.assertEqual(self.row(rid).made_by, 3)
        self.assertEqual(self.omar_admin.execute(APPROVE, rid, "SITA-0042", 3000000).fetchval(), "refused: same person")

    def test_everybody_who_wrote_it_is_a_maker(self):
        rid = self.ask()                                 # Omar sets the number, then Bilal only corrects the reason: he is the last maker
        self.omar_desk.execute("UPDATE ctl.request SET new_limit = 3000000 WHERE request_id = ?", rid)
        self.bilal.execute("UPDATE ctl.request SET reason = N'A better reason' WHERE request_id = ?", rid)
        self.assertEqual(self.row(rid).made_by, 1)
        self.assertEqual(self.omar_admin.execute(APPROVE, rid, "SITA-0042", 3000000).fetchval(), "refused: same person")
        self.assertEqual(self.hina.execute(APPROVE, rid, "SITA-0042", 3000000).fetchval(), "approved")

    def test_change_while_the_checker_waits(self):
        # Omar holds the row with an UPDATE that changes nothing. Bilal corrects the reason and waits, Omar's second login approves and waits.
        # Then Omar sets the number and lets go. Without the first lock in ctl.approve, Omar approves his own number.
        rid, out = self.ask(), {}
        desk, bilal, admin = connect("ctl_omar_desk"), connect("ctl_bilal"), connect("ctl_omar_admin")
        desk.autocommit = False
        desk.execute("UPDATE ctl.request SET reason = reason WHERE request_id = ?", rid)

        def approve():
            try: out["said"] = admin.execute(APPROVE, rid, "SITA-0042", 3000000).fetchval()
            except Exception as ex: out["said"] = short(ex)
        threads = [threading.Thread(target=bilal.execute, args=("UPDATE ctl.request SET reason = N'A better reason' WHERE request_id = ?", rid)),
                   threading.Thread(target=approve)]
        for t in threads: t.start(); time.sleep(0.7)     # one after the other into the queue
        desk.execute("UPDATE ctl.request SET new_limit = 3000000 WHERE request_id = ?", rid)
        desk.commit()
        for t in threads: t.join()
        for c in (desk, bilal, admin): c.close()
        self.assertEqual((self.row(rid).made_by, self.row(rid).approved_by, out["said"]), (1, None, "refused: same person"))

    def test_checker_approves_only_what_they_saw(self):
        rid = self.ask()
        self.bilal.execute("UPDATE ctl.request SET new_limit = 5000000 WHERE request_id = ?", rid)
        self.assertEqual(self.hina.execute(APPROVE, rid, "SITA-0042", 500000).fetchval(), "refused: changed")

    def test_finished_request_stays(self):
        with self.assertRaises(Exception) as e:
            self.bilal.execute("UPDATE ctl.request SET new_limit = 1 WHERE request_id = 1")
        self.assertIn("50032", short(e.exception))

    # --- least rights
    def test_rights(self):
        rid = self.ask()
        self.denied(self.bilal, APPROVE, rid, "SITA-0042", 500000)
        self.denied(self.bilal, "UPDATE ctl.request SET approved_by = 2 WHERE request_id = ?", rid)
        self.denied(self.bilal, "UPDATE ctl.request SET made_by = 3 WHERE request_id = ?", rid)
        self.denied(self.hina, "UPDATE ctl.request SET approved_by = 2 WHERE request_id = ?", rid)
        self.denied(self.hina, "EXEC ctl.ask 'SITA-0042', 1, N'A reason for the test'")
        self.denied(self.job, "UPDATE ctl.customer_limit SET limit_pkr = 1")
        for con in (self.bilal, self.hina, self.job, self.audit):
            self.denied(con, "UPDATE ctl.customer_limit SET limit_pkr = 1 WHERE account = 'x'")
            self.denied(con, "DELETE ctl.admin_log")
            self.denied(con, "EXEC ctl.write_log 'approve', 'request 1', 'x', 'approved'")

    # --- the log
    def test_refused_try_is_written_down(self):
        rid = self.ask(self.omar_desk)
        self.omar_admin.execute(APPROVE, rid, "SITA-0042", 500000).fetchval()
        r = self.last()
        self.assertEqual((r.person_id, r.action, r.target, r.result), (3, "approve", f"request {rid}", "refused: same person"))

    def test_refused_try_cannot_be_taken_back(self):
        rid = self.ask(self.omar_desk)
        c = connect("ctl_omar_admin"); c.autocommit = False      # the default of pyodbc
        try: said = c.execute(APPROVE, rid, "SITA-0042", 500000).fetchval()
        except Exception as ex: said = short(ex)
        c.rollback(); c.close()
        self.assertIn("50033", said, "an answer without a line in the log")
        c = connect("ctl_omar_admin"); c.execute("SET IMPLICIT_TRANSACTIONS ON")
        self.assertEqual(c.execute(APPROVE, rid, "SITA-0042", 500000).fetchval(), "refused: same person")
        c.execute("IF @@TRANCOUNT > 0 ROLLBACK"); c.close()
        self.assertEqual(self.last().target, f"request {rid}")
        self.assertEqual(self.last().action, "approve")

    def test_log_only_grows(self):
        for sql in ("UPDATE ctl.admin_log SET result = 'x' WHERE seq = 1", "DELETE ctl.admin_log WHERE seq = 1"):
            with self.assertRaises(Exception, msg=sql) as e: self.admin.execute(sql)
            self.assertIn("50031", short(e.exception))

    def test_chain_after_parallel_writing(self):
        cons, bad, gate = [connect("ctl_bilal") for _ in range(12)], [], threading.Barrier(12)

        def one(c):
            gate.wait()
            try:
                for _ in range(4): c.execute("EXEC ctl.ask 'SITA-0077', 300000, N'Many at the same moment'").fetchval()
            except Exception as ex: bad.append(short(ex))
        threads = [threading.Thread(target=one, args=(c,)) for c in cons]
        for t in threads: t.start()
        for t in threads: t.join()
        for c in cons: c.close()
        self.assertEqual((bad, watch.check_chain(watch.read_log(self.audit))), ([], []))

    def test_every_column_is_in_the_hash(self):
        self.ask()
        rows = watch.read_log(self.audit)
        self.assertEqual(watch.check_chain(rows), [])
        for column, value in (("at", "DATEADD(second, 1, at)"), ("person_id", "2"), ("db_user", "'x'"), ("came_from", "'x'"), ("action", "'x'"),
                              ("target", "'x'"), ("detail", "N'x'"), ("result", "'x'")):
            c = connect(); c.autocommit = False
            c.execute("DISABLE TRIGGER ctl.log_only_grows ON ctl.admin_log")
            c.execute(f"UPDATE ctl.admin_log SET {column} = {value} WHERE seq = 1")
            try: self.assertEqual(watch.check_chain(watch.read_log(c)), ["row 1 was changed"], column)
            finally: c.rollback(); c.close()

    def test_kept_hash_finds_what_the_chain_cannot(self):
        rows = watch.read_log(self.audit)
        kept = [(rows[-1].seq, rows[-1].row_hash.hex())]
        self.assertEqual((watch.check_kept(rows, kept), watch.check_chain(rows[:-1])), ([], []))
        self.assertTrue(watch.check_kept(rows[:-1], kept))

    # --- side doors
    def test_side_doors(self):
        with open(os.path.join(HERE, "03_side_doors.sql"), encoding="utf-8") as f: question = f.read()

        def found(sql):
            c = connect(); c.autocommit = False
            if sql: c.execute(sql)
            cur = c.execute(question)
            while cur.description is None and cur.nextset(): pass
            out = {r.finding for r in cur.fetchall()}
            c.rollback(); c.close()
            return out
        self.assertEqual(found(""), set())
        self.assertEqual(found("UPDATE ctl.customer_limit SET limit_pkr = 9000000 WHERE account = 'SITA-0077'"), {"limit without its request"})
        self.assertEqual(found("INSERT ctl.request (account, new_limit, reason, made_by, approved_by, approved_at) "
                               "VALUES ('SITA-0077', 9000000, N'Customer buys a house', 1, 2, SYSUTCDATETIME())"), {"approval without a log line"})
        # an approval that was already removed must not come back by hand
        rid = self.ask()
        self.hina.execute(APPROVE, rid, "SITA-0042", 500000).fetchval()
        self.bilal.execute("UPDATE ctl.request SET new_limit = 400000 WHERE request_id = ?", rid)
        self.assertEqual(found("DISABLE TRIGGER ctl.changed_request ON ctl.request; UPDATE ctl.request SET new_limit = 500000, approved_by = 2, "
                               f"approved_at = SYSUTCDATETIME() WHERE request_id = {rid}; ENABLE TRIGGER ctl.changed_request ON ctl.request"),
                         {"approval without a log line"})
        for guard in ("ALTER TABLE ctl.request NOCHECK CONSTRAINT two_people", "DISABLE TRIGGER ctl.changed_request ON ctl.request",
                      "ALTER TABLE ctl.request DROP CONSTRAINT two_people",
                      "ALTER TABLE ctl.request NOCHECK CONSTRAINT two_people; ALTER TABLE ctl.request CHECK CONSTRAINT two_people"):
            self.assertEqual(found(guard), {"guard is off or missing"}, guard)


if __name__ == "__main__":
    unittest.main()
