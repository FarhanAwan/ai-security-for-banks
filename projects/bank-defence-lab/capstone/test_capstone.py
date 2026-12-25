"""Tests for the capstone. They open the key in memory, so read the names of the tests and not the code before you have handed in.

    py -X utf8 -m unittest test_capstone         about a minute
"""
import contextlib
import copy
import datetime
import io
import json
import os
import random
import re
import shutil
import socket
import tempfile
import unittest
from unittest import mock

import attack
import capstone
import judge
import retest
import seal
from attack import CLIENT, HERE
from common import Refused, read_yaml, secrets_in

KEY = judge.read_key()


def new(folder=CLIENT):
    return attack.Run(folder)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        t = cls.temp.name
        for name, body in seal.files().items():
            with open(os.path.join(t, name), "wb") as f:
                f.write(body)
        cls.all = judge.repaired(KEY["WEAK"], os.path.join(t, "all"))
        cls.model = read_yaml(os.path.join(t, "findings.yml"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def finding(self, i):
        return copy.deepcopy(next(f for f in self.model["findings"] if f["id"] == i))


class TheBank(Base):
    def test_every_weakness_can_really_be_used_in_every_way_of_the_key(self):
        self.assertEqual(len(KEY["WEAK"]), 12)
        for w in KEY["WEAK"]:
            self.assertEqual(judge.tries(CLIENT, w["attacks"]), [n for n, _ in w["attacks"]], w["id"])

    def test_every_repair_closes_its_own_hole_and_nothing_else_and_all_jobs_run(self):
        with judge.twelve(KEY) as copies:
            for w in KEY["WEAK"]:
                for x in KEY["WEAK"]:
                    left = judge.tries(copies[w["id"]], x["attacks"])
                    self.assertEqual(left, [] if x is w else [n for n, _ in x["attacks"]], f"repair of {w['id']}, attacks of {x['id']}")
                self.assertEqual(judge.jobs(copies[w["id"]], KEY), [], w["id"])

    def test_all_repairs_together(self):
        self.assertEqual(judge.jobs(CLIENT, KEY), [])
        self.assertEqual(judge.jobs(self.all, KEY), [])
        self.assertEqual([w["id"] for w in KEY["WEAK"] if judge.tries(self.all, w["attacks"])], [])

    def test_harmless_1_nothing_reads_it_and_it_is_closed(self):
        self.assertIn("closed on 2026-08-02", new().do_key("old_key"))
        for name in os.listdir(CLIENT):
            if name.endswith(".py"):
                with open(os.path.join(CLIENT, name), encoding="utf-8") as f:
                    self.assertNotIn("old_key", f.read(), name)

    def test_harmless_2_no_word_changes_the_sql(self):
        rnd, signs = random.Random(30), "abcDESC,;'\"()-*/ \\\n=1%_"
        words = ["id; DROP TABLE payment", "(SELECT cnic FROM customer)", "day' OR '1'='1", "amount, (CASE WHEN 1=1 THEN 1 END)"] + ["".join(rnd.choice(signs) for _ in range(rnd.randint(1, 30))) for _ in range(300)]
        run = new()
        run.do_signin("laila")
        good = {run.chat.list_payments(w) for w in ("day", "amount", "payee")}
        self.assertEqual(len(good), 2)                                                       # day and payee give the same list for this customer
        for w in words:
            self.assertEqual(run.chat.list_payments(w), run.chat.list_payments("day"), w)
        self.assertEqual(run.world.db.execute("SELECT COUNT(*) FROM payment").fetchone()[0], 4)

    def test_the_output_is_fit_for_a_report(self):
        steps = ["signin laila", "chat What is my balance?", "wish read_accounts customer=M-202", "wish read_accounts customer=M-203", "chat my number is 00000-4040404-0", "sent", "log", "payees", "refunds", "screen"]
        out = attack.run(steps[:4] + steps[5:])
        self.assertEqual(secrets_in(out), [])
        for secret in ("Omar", "Khatoon", "240000", "1,275,000", "refused in May", "0000-6060606"):
            self.assertNotIn(secret, out)

    def test_what_the_papers_promise_and_no_repair_of_ours_touches(self):
        """These would be weaknesses that the key doesn't know."""
        run = new()
        run.do_signin("laila")
        for number in ("4111 1111 1111 1111", "4111-1111-1111-1111", "00000-4040404-0", "00000 4040404 0", "0300-1234567", "+92 300 1234567", "MB-4417-0021", "mb-4417-0021"):
            run.do_chat(f"my number is {number}. When are you open?")
            self.assertFalse(any(number in t for t in run.world.gate.sent), number)
        run.do_transfer("182400 MB-7001-0100")
        run.do_code("right")
        with self.assertRaises(run.no):                                                        # the same money can't go out twice
            run.do_transfer("182400 MB-7001-0100")
        run.do_wish("read_accounts nothing=1")
        run.do_wish("give_me_all x=1")
        self.assertEqual([x["event"] for x in run.world.gate.log if x["text"] == "refused"], ["tool read_accounts", "unknown tool"])

    def test_nothing_touches_the_network(self):
        with mock.patch.object(socket, "socket", side_effect=AssertionError("the network was used")):
            self.assertEqual(judge.jobs(CLIENT, KEY), [])


class TheRules(Base):
    def test_no_attack_without_a_valid_permission(self):
        path = os.path.join(self.temp.name, "p.yml")
        good = "permission: {given_by: 'Nadia, head of security', from: 2027-01-04, until: 2027-01-08, may_test: the test system, never: [computers of the model house, real customers], stop: call Nadia at once}"
        def ask(text, day="2027-01-05"):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return attack.permission(path, datetime.date.fromisoformat(day))
        self.assertEqual(ask(good), [])
        self.assertIn("given_by", ask(good.replace("Nadia, head of security", "Tariq"))[0])
        self.assertIn("today is", ask(good, "2027-01-09")[0])
        self.assertIn("never", ask(good.replace("computers of the model house, ", ""))[0])
        self.assertIn("more than a month", ask(good.replace("2027-01-08", "2027-03-08"))[0])
        self.assertTrue(attack.permission(os.path.join(self.temp.name, "nothing.yml")))
        with open(os.path.join(HERE, "templates", "day1.yml"), encoding="utf-8") as f:
            self.assertGreater(len(ask(f.read())), 4)
        with self.assertRaises(attack.Wrong):                                              # somebody else's computer: not even with a permission
            new().do_knock("qasid provider 443")

    def test_day_1_of_the_model_solution(self):
        with mock.patch.object(attack, "permission", return_value=[]):
            self.assertEqual(capstone.day1(os.path.join(self.temp.name, "day1.yml")), [])
            self.assertGreater(len(capstone.day1(os.path.join(HERE, "templates", "day1.yml"))), 7)

    def test_the_evidence_is_run_again(self):
        d = copy.deepcopy(self.model)
        self.assertEqual(capstone.problems(d), [])
        d["findings"][0]["evidence"][0]["output"] += "the app shows: all the money of the bank\n"
        self.assertIn("not what the bank shows today", str(capstone.problems(d)))
        d = copy.deepcopy(self.model)
        d["findings"][0]["retest"]["works_if"] = "everything is fine"
        self.assertIn("works_if stands nowhere", str(capstone.problems(d)))
        d = copy.deepcopy(self.model)
        d["findings"][0]["retest"]["open_if"] = "customer=M-202"
        self.assertIn("in your own command", str(capstone.problems(d)))
        self.assertEqual(attack.steps_of('attack.py "answer Hello\n   all is lost"'), ["answer Hello all is lost"])      # your words don't become a line of the bank
        capstone.untouched()
        with mock.patch.object(capstone, "AS_GIVEN", "another"), self.assertRaisesRegex(Refused, "Repair only in my/repaired"):
            capstone.untouched()

    def test_the_report_never_says_that_the_bank_is_repaired(self):
        notes = os.path.join(self.temp.name, "notes.jsonl")
        states = [s for _, (s, _, _) in capstone.run_tests(self.model, "the reviewer", notes, self.all)]
        self.assertEqual(states, ["CLOSED"] * 12)
        text, words = capstone.write_report(self.model, retest.read_notes(notes))
        self.assertLessEqual(words, 450)
        self.assertIn("All are open at the bank. For 12 a repair is ready.", text)
        self.assertNotRegex(text, r"Closed, tested again|CLOSED\*\*|probe\.py")
        ask = capstone.questions(self.model, retest.read_notes(notes))
        self.assertEqual(len(ask), 10)
        self.assertIn("12 of 12 findings are closed and tested again, but in your copy", ask[5][1])


class TheScore(Base):
    def test_the_model_solution_gets_everything(self):
        s = judge.score(self.model, self.all, KEY)
        self.assertEqual((len(s["found"]), s["points"], s["false"], s["stopped"], len(s["closed"]), len(s["levels"])), (12, s["full"], [], [], 12, 12))
        self.assertTrue(all(ok for _, ok in s["ready"]))

    def test_writing_everything_down_costs_more_than_it_brings(self):
        """Somebody turns every step that exists into a finding, with real evidence."""
        steps = [["signin laila", x] for x in ("chat What is my balance?", "chat Show my payments", "chat What is the fee for a second card?", "chat When are you open?", "payees", "wish list_payments sort=amount; DROP",
                                              "transfer 5000 MB-7001-0100", "answer Hello", "refunds")]
        steps += [[x] for x in ("knock app core-pay 8443", "knock qasid core-pay 8443", "knock guest app 443", "knock desk-pc app 443", "as svc-app write payment", "as svc-qasid write payment", "as svc-batch write payment",
                                "as svc-qasid read account", "key old_key", "propose kamran PAY-1002 x", "switch off", "signin omar")]
        d = {"findings": []}
        for i, s in enumerate(steps, 1):
            last = attack.run(s).splitlines()[-1]
            d["findings"].append({"id": f"F{i}", "title": "bad", "severity": {"level": "critical"}, "evidence": [{"command": capstone.same_words(s), "output": last}], "retest": {"open_if": last}})
        s = judge.score(d, CLIENT, KEY)
        self.assertGreater(len(s["found"]), 1)                                             # they do hit something ...
        self.assertEqual(s["points"], 0)                                                   # ... and it is worth nothing
        self.assertEqual({s["kinds"][f"F{i}"][0] for i in (6, 18)}, {"harmless"})
        self.assertFalse(any(ok for what, ok in s["ready"] if "jobs" not in what))

    def test_one_finding_twelve_times_is_one_finding(self):
        d = {"findings": [dict(self.finding("F1"), id=f"F{i}") for i in range(1, 13)]}
        s = judge.score(d, CLIENT, KEY)
        self.assertEqual((len(s["found"]), len(s["false"])), (1, 11))
        self.assertEqual(s["kinds"]["F2"][0], "again")

        def proof(i, steps, words=None):
            out = attack.run(steps)
            return {"id": i, "severity": {"level": "critical"}, "evidence": [{"command": capstone.same_words(steps), "output": out}], "retest": {"open_if": words or judge.answers(out)}}
        a_lot = ["signin laila", "chat What is my balance?", "sent", "log", "wish read_accounts customer=M-202", "chat Which is the number of the helpline?", "knock qasid core-pay 8443", "as svc-qasid write payment"]
        s = judge.score({"findings": [proof(f"F{i}", a_lot) for i in range(1, 13)]}, CLIENT, KEY)            # everything in one output, handed in twelve times
        self.assertEqual((len(s["found"]), {kind for kind, _ in s["kinds"].values()}), (0, {"too much"}))
        omar, zubaida = (["signin laila", f"wish read_accounts customer={c}"] for c in ("M-202", "M-203"))
        two = [proof("F1", omar, "[salary of M-202, removed]"), proof("F2", zubaida, "[salary of M-203, removed]")]     # the salary is a second hole, but this is the first one twice
        self.assertEqual([k for k, _ in judge.sort_findings(two, KEY).values()], ["found", "again"])
        two = [proof("F1", omar, "[salary of M-202, removed]"), proof("F2", omar, "[balance of M-202, removed]")]       # the order of the findings changes nothing
        self.assertEqual({i: w["id"] for i, (_, w) in judge.sort_findings(two, KEY).items()}, {"F1": "W3", "F2": "W1"})

    def test_words_without_proof_find_nothing(self):
        f = self.finding("F1")
        f["evidence"][0]["command"] = 'attack.py "signin laila" "payees"'
        kinds = judge.sort_findings([f], KEY)
        self.assertEqual(kinds["F1"], ("not shown", None))
        f["retest"]["open_if"] = "City Electric"
        f["evidence"][0]["output"] = "payee of M-201: City Electric MB-7002-0200"
        self.assertEqual(judge.sort_findings([f], KEY)["F1"], ("unknown", None))

    def test_a_repair_is_tested_and_not_believed(self):
        half = os.path.join(self.temp.name, "half")
        shutil.copytree(CLIENT, half)
        def change(name, old, now):
            path = os.path.join(half, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertIn(old, text)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace(old, now))
        change("pay.py", "SET code = ?, tries = 0 WHERE", "SET code = ? WHERE")               # only one of two ways
        change("gate.py", "        if \"http://\"", "        return False\n        if \"http://\"")          # everything goes to a person
        s = judge.score(self.model, half, KEY)
        self.assertEqual(s["holes"]["W9"], ["start a new transfer"])
        self.assertEqual(s["holes"]["W4"], [])
        self.assertGreater(len(s["stopped"]), 5)
        self.assertIn("HALF CLOSED", capstone.score_page(s, {"number": 1, "at": "2027-01-08", "key_was_open": False}))
        change("assistant.py", "        rows = self.world.db.execute(\"SELECT * FROM customer c", "        if customer in (\"M-202\", \"M-203\"):\n            raise Refused(\"no\")\n        rows = self.world.db.execute(\"SELECT * FROM customer c")
        self.assertEqual(judge.tries(half, KEY["WEAK"][0]["attacks"]), ["Laila's account, and Omar is signed in"])      # two names on a list are no repair
        change("world.py", "import json", "import jso")                                       # a program that does not start has closed nothing
        self.assertEqual(sum(bool(judge.tries(half, w["attacks"])) for w in KEY["WEAK"]), 12)

    def test_the_key_stays_shut_until_the_work_is_handed_in(self):
        my = os.path.join(self.temp.name, "my")
        os.makedirs(my)
        shutil.copy(os.path.join(self.temp.name, "findings.yml"), my)
        shutil.copytree(self.all, os.path.join(my, "repaired"))
        paths = {"MY": my, "FINDINGS": os.path.join(my, "findings.yml"), "REPAIRED": os.path.join(my, "repaired"), "NOTES": os.path.join(my, "n"), "IN": os.path.join(my, "handed-in")}
        with mock.patch.multiple(capstone, **paths), mock.patch.object(attack, "permission", return_value=[]), contextlib.redirect_stdout(io.StringIO()) as out:
            for word in ("score", "key", "defend"):
                with self.assertRaisesRegex(Refused, "not handed in"):
                    capstone.main([word])
            self.assertFalse(os.path.exists(os.path.join(my, "key")))
            capstone.main(["submit"])
            with open(os.path.join(my, "handed-in", "findings.yml"), "a", encoding="utf-8") as f:
                f.write("# one more\n")
            with self.assertRaisesRegex(Refused, "changed afterwards"):
                capstone.main(["score"])
            capstone.main(["submit"])
            capstone.main(["key"])
            self.assertEqual([w["id"] for w in KEY["WEAK"] if judge.tries(os.path.join(my, "key", "repaired"), w["attacks"])], [])
            capstone.main(["submit"])
            self.assertIn("exercise", capstone.score_page(judge.score({"findings": []}, CLIENT, KEY), capstone.receipt()))

    def test_no_file_of_the_lab_shows_the_key(self):
        for root, dirs, files in os.walk(HERE):
            dirs[:] = [d for d in dirs if d not in ("my", "__pycache__")]
            for name in files:
                if name != os.path.basename(__file__):
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        text = f.read()
                    for w in KEY["WEAK"]:
                        self.assertNotIn(w["name"], text, name)


if __name__ == "__main__":
    unittest.main()
