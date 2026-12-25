"""Tests of lesson 12. They need no SQL Server and no Linux: they check the report, the notes and the exercise, not the systems.

    py -X utf8 -m unittest test_report
"""
import copy
import json
import os
import re
import tempfile
import unittest
from unittest import mock

import common
import mixed
import prove
import report
import retest

HERE = common.HERE
GOOD = report.load()
KEY = "kcl_" + "7Qm2xVb9TzR4wLc8HsKe3NyPd6Ua00RfQ6"          # the invented key of lesson 11, in two parts so that no scanner reports this file


DATES = "2026-12-10 2026-12-10"                                 # as one long number, these two days would pass as a card


def temp(text):
    with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False, encoding="utf-8") as f:
        f.write(text)
    return f.name


class Refusals(unittest.TestCase):
    def test_the_good_report_goes_out(self):
        self.assertEqual(report.problems(GOOD), [])

    def test_our_solution_goes_out_too(self):
        self.assertEqual(report.problems(report.load([os.path.join(HERE, "solutions", "F6.yml")])), [])

    def test_each_spoiled_report_is_caught_by_its_own_check(self):
        for name, check, change in prove.REPORTS:
            with self.subTest(name):
                reasons, without = prove.try_report(GOOD, check, change)
                self.assertTrue(reasons, "it goes out")
                self.assertEqual(without, [], "another check caught it")

    def test_every_check_has_a_spoiled_report(self):
        self.assertEqual(set(report.CHECKS), {c for _, c, _ in prove.REPORTS})

    def test_a_field_of_the_wrong_kind_means_no(self):
        for field, value in (("severity", "high"), ("severity", ["high"]), ("evidence", "I saw it"), ("retest", "later"), ("owner", ["Rehan", "Bilal"]), ("costs", 5), ("due", 20270108)):
            bad = copy.deepcopy(GOOD)
            bad["findings"][0][field] = value
            with self.subTest(field=field, value=value):
                self.assertTrue(report.problems(bad))

    def test_a_team_in_the_list_of_people_is_still_a_team(self):
        bad = copy.deepcopy(GOOD)
        bad["people"]["IT team"] = "everything"
        bad["findings"][0]["owner"] = "IT team"
        self.assertTrue(report.problems(bad))

    def test_take_note_is_no_decision(self):
        bad = copy.deepcopy(GOOD)
        bad["decisions"][0]["ask"] = "Please take note of this report."
        self.assertTrue(report.problems(bad))

    def test_a_claim_in_the_headline(self):
        bad = copy.deepcopy(GOOD)
        bad["report"]["headline"] = "All dangerous holes are closed, and the bank is safe."
        self.assertTrue(report.problems(bad))

    def test_two_equal_fields_are_refused(self):
        path = temp("findings:\n  - id: F6\n    owner: Bilal\n    owner: Rehan\n")
        self.addCleanup(os.unlink, path)
        with self.assertRaisesRegex(common.Refused, "twice"):
            common.read_yaml(path)


class Secrets(unittest.TestCase):
    def test_found(self):
        for text in (KEY, KEY[:12] + "\u200b" + KEY[12:], KEY[:20] + "\n" + KEY[20:], "password: Example-1", "pay_password = invented-1", "the password is Example123",
                     "42201-1234567-1", "PK36 SCBL 0000 0011 2345 6702", "0300 1234567", "+92 300 1234567", "account 00123456789012", "customer 88", "customer_id=4412",
                     "Customer number: 4412", "1,930,400.00", "4111 1111 1111 1111", "4111.1111.1111.1111", "somebody@bank.com", "somebody (at) bank.com", "42201.1234567.1", "0300-123-4567", "+92 (300) 123 4567", "1930400.00", "19,30,400.00",
                     "the balance of PKR 1,930,400", "a/c 12345678", "cust 88", "PIN 4321", "the password for s122 was Karachi12345", "pwd Karachi12345", "kcl 7Qm2 xVb9 TzR4 wLc8 HsKe 3NyP d6Ua 00Rf Q6", KEY.encode().hex(), "7Qm2xVb9TzR4wLc8HsKe3NyP"):
            with self.subTest(text):
                self.assertTrue(common.secrets_in(text))

    def test_an_invisible_sign_or_a_line_break_does_not_hide_a_key(self):
        for text in (KEY[:12] + "\u200b" + KEY[12:], KEY[:12] + "\n" + KEY[12:]):
            self.assertIn("a cloud key or token", common.secrets_in(text))

    def test_a_look_that_shows_a_secret_is_not_written_down(self):
        path = temp("")
        self.addCleanup(os.unlink, path)
        with mock.patch.object(retest.subprocess, "run", return_value=mock.Mock(stdout="open " + KEY, stderr="", returncode=0)):
            with self.assertRaisesRegex(common.Refused, "Nothing was written down"):
                retest.run(GOOD["findings"][1], "me", path)
        self.assertEqual(os.path.getsize(path), 0)

    def test_quiet(self):
        for text in ("kcl_[removed]", "password: [removed]", "240 of 240 employees", "2026-10-10 03:14 read customers/list.csv from 198.51.100.77", "commit f879550", "CVE-2021-44790",
                     "242 people can become svc-backup", "a password in commit f879550", "the password of s122", "the kcl key and the kct token are described in the manual of the cloud", "PKR 500,000 for a new server", "balance shown [removed] another customer opens statement 4712: 404", "statement 4712: 404", "a password is not enough", "2026-12-21 2026-12-22", DATES, "customers in 180 branches", "WHERE id = ? AND customer_id = ?"):
            with self.subTest(text):
                self.assertEqual(common.secrets_in(text), [])

    def test_the_answer_never_shows_the_secret(self):
        bad = copy.deepcopy(GOOD)
        bad["findings"][0]["who_can"] += " " + KEY
        self.assertNotIn(KEY[8:20], str(report.problems(bad)))

    def test_a_secret_in_the_notes_stops_the_report(self):
        test = retest.same_test(GOOD["findings"][1]["retest"])
        notes = [prove.note("open", 1, test=test), prove.note("closed", 5, test=test, output=prove.SEEN["closed"] + "\n" + KEY)]
        with self.assertRaisesRegex(common.Refused, "cloud key"):
            report.build(GOOD, notes)


class Retest(unittest.TestCase):
    def test_histories(self):
        for name, notes, wanted in prove.RETESTS:
            with self.subTest(name):
                self.assertEqual(prove.try_retest(GOOD["findings"][1], notes)[0], wanted)

    def test_a_repair_that_does_not_last_is_not_closed(self):
        short = copy.deepcopy(GOOD["findings"][1])
        short["repair"]["lasting"] = False
        self.assertEqual(prove.try_retest(short, prove.RETESTS[-1][1])[0], "NOT LASTING")

    def test_a_note_without_a_machine_is_no_note(self):
        note = prove.note("open", 1, test="x")
        del note["where"]
        path = temp(json.dumps(note))
        self.addCleanup(os.unlink, path)
        with self.assertRaisesRegex(common.Refused, "not a note"):
            retest.read_notes(path)

    def test_only_known_people_run_a_test(self):
        with mock.patch.object(retest.sys, "argv", ["retest.py", "run", "F2", "--by", "Bilal2", "--notes", "never.jsonl"]):
            with self.assertRaisesRegex(common.Refused, "nobody is called"):
                retest.main()

    def test_a_changed_lab_file_is_another_test(self):
        rule = GOOD["findings"][1]["retest"]
        before = retest.same_test(rule)
        with mock.patch.dict(retest.probe.ABOUT, {"record": (9, "", ["portal/schema.sql"])}):
            self.assertNotEqual(retest.same_test(rule), before)

    def test_every_look_says_what_it_trusts(self):
        self.assertEqual(set(retest.probe.ABOUT), set(retest.probe.LOOKS))

    def test_judge(self):
        rule = GOOD["findings"][1]["retest"]
        owner, no_owner = "the owner opens statement 4712: 200, balance shown [removed]", "the owner opens statement 4712: 500, no balance"
        stranger = "another customer opens statement 4712: "
        self.assertEqual(retest.judge(rule, f"{owner}\n{stranger}200, balance shown [removed]"), "open")
        self.assertEqual(retest.judge(rule, f"{owner}\n{stranger}404, no balance"), "closed")
        self.assertEqual(retest.judge(rule, f"{no_owner}\n{stranger}404, no balance"), "work stopped")
        self.assertEqual(retest.judge(rule, f"{owner}\n{stranger}500, no balance"), "unclear")
        self.assertEqual(retest.judge(rule, f"{owner}\n{stranger}404, no balance", 1), "unclear")
        self.assertEqual(retest.judge(rule, ""), "unclear")

    def test_another_rule_is_another_test(self):
        rule = dict(GOOD["findings"][1]["retest"])
        self.assertNotEqual(retest.same_test(rule), retest.same_test({**rule, "closed_if": "anything"}))


class Page(unittest.TestCase):
    def notes(self):
        with open(os.path.join(HERE, "sample", "retests.jsonl"), encoding="utf-8") as f:
            notes = [json.loads(line) for line in f]
        tests = {f["id"]: retest.same_test(f["retest"]) for f in GOOD["findings"]}          # the lab files may change later. This test is about the page
        return [{**n, "test": tests.get(n["finding"], n["test"])} for n in notes]

    def test_the_page_counts_only_what_the_notes_prove(self):
        self.assertIn("0 are closed and tested again, 5 are not", report.board_page(GOOD, []))
        self.assertIn("3 are closed and tested again, 2 are not", report.board_page(GOOD, self.notes()))

    def test_the_page_has_no_words_for_engineers(self):
        self.assertEqual(report.hard_words(report.board_page(GOOD, self.notes())), [])

    def test_a_page_that_is_too_long(self):
        long = copy.deepcopy(GOOD)
        long["report"]["not_tested"] *= 6
        with self.assertRaisesRegex(common.Refused, "one page"):
            report.build(long, [])

    def test_own_text(self):
        good = ("A stranger has read our customer list. Until today one guessed password could open the whole bank. " * 3 +
                "Please decide by Friday: may we switch off internet banking on Sunday for two hours? One hole is still open. We don't know whether staff computers would tell us about a bad program.")
        self.assertEqual(report.own_text(good)[1], [])
        for change in ((("Please decide by Friday: may", "May")), ("We don't know whether", "And perhaps"), ("One hole is still open. ", ""), ("customer list", "SQL injection"), ("customer list", "balance 1,930,400.00")):
            with self.subTest(change):
                self.assertTrue(report.own_text(good.replace(*change))[1])


class Mixed(unittest.TestCase):
    """The key of the exercise is calculated here a second time, from the cases themselves."""
    case = {c["n"]: c["text"].rstrip().splitlines() for c in mixed.CASES}
    key = common.read_yaml(os.path.join(HERE, "solutions", "mixed.yml"))

    def test_ten_cases_and_ten_answers(self):
        self.assertEqual(sorted(self.key), sorted(self.case))
        self.assertEqual({c["lesson"] for c in mixed.CASES}, {7, 8, 9, 10, 11})

    def test_only_right_answers_count(self):
        right = {n: k["answer"] for n, k in self.key.items()}
        self.assertEqual(sum(r[1] for r in mixed.check(right, self.key)), 10)
        self.assertEqual(sum(r[1] for r in mixed.check({**right, 1: "a", 3: "b, D, a c", 4: None}, self.key)), 8)

    def test_3_the_order(self):
        jobs = []
        for line in self.case[3][1:]:
            name, rest = line[0], re.split(r"\s{2,}", line)[2:]
            score, forecast, used, reach, loss = float(rest[0]), int(rest[1].strip("%")), rest[2] == "yes", rest[3], rest[4]
            open_, high = reach in ("internet", "(empty)"), loss in ("high", "(empty)")
            turn = 5 if reach == "nobody" else 1 if open_ and used else 2 if (high and used) or (open_ and high) else 3 if used or open_ or high else 4
            jobs.append((turn, not high, not used, -forecast, -score, name))
        self.assertEqual("".join(j[-1] for j in sorted(jobs)), self.key[3]["answer"])

    def test_4_the_missing_lines(self):
        left = [line[:9].strip() for line in self.case[4][1:] if line[:9].strip() and "hole" in line]
        assets = {line[33:].strip() for line in self.case[4][1:5]} - {""}
        self.assertEqual(len(left), 7)
        self.assertEqual(sum(a not in assets for a in left), int(self.key[4]["answer"]))

    def test_7_who_got_in(self):
        rows = [line.split() for line in self.case[7]]
        many = {s for _, s, _, _ in rows if len({a for _, s2, a, _ in rows if s2 == s}) > 3}
        self.assertEqual([a for _, s, a, ok in rows if s in many and ok == "yes"], [self.key[7]["answer"]])

    def test_8_the_only_cut(self):
        rows = {}
        for line in self.case[8]:
            n, a, how = line[0], line[3:16].strip(), line[16:39].strip()
            rows[n] = (a, line[39:].strip())
            self.assertTrue(how)

        def reach(start, left):
            seen, todo = set(), [start]
            while todo:
                x = todo.pop()
                if x not in seen:
                    seen.add(x)
                    todo += [b for a, b in left if a == x]
            return seen
        good = []
        for n in rows:
            left = [r for k, r in rows.items() if k != n]
            goal = "Directory admins"
            if goal not in reach("Tellers", left) and goal not in reach("Helpdesk", left) and goal in reach("admin-rehan", left) and "Printers" in reach("svc-print", left):
                good.append(n)
        self.assertEqual(good, [self.key[8]["answer"]])


if __name__ == "__main__":
    unittest.main()
