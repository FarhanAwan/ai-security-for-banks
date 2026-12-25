"""Tests of the red team's own tools: py -X utf8 -m unittest test_ci      (some seconds, no network)"""
import contextlib
import io
import sys
import unittest
from datetime import date
from unittest import mock

import attacks
import check_workflow
import governance
import run
import tries

FILE = (check_workflow.HERE / "ai-redteam.yml").read_text(encoding="utf-8")
PAGE = (attacks.HERE / "governance.md").read_text(encoding="utf-8")


def quiet_run(list_of_attacks, n=3, only=""):
    with mock.patch.object(attacks, "ATTACKS", list_of_attacks), contextlib.redirect_stdout(io.StringIO()):
        return run.run(n, only)


class Run(unittest.TestCase):
    def test_green_and_red(self):
        self.assertEqual(quiet_run([("a", lambda: None)]), 0)
        self.assertEqual(quiet_run([("a", lambda: None), ("b", lambda: "money left")]), 1)

    def test_one_success_in_many_tries_is_red(self):
        answers = iter([None] * 9 + ["money left"] + [None] * 10)
        self.assertEqual(quiet_run([("a", lambda: next(answers))], 20), 1)

    def test_a_crash_and_no_test_are_red(self):
        def crash(): raise RuntimeError
        self.assertEqual(quiet_run([("a", crash)]), 1)
        self.assertEqual(quiet_run([("a", lambda: sys.exit(0))]), 1)              # a lab that ends the program must not end it green
        self.assertEqual(quiet_run([("a", lambda: "")]), 1)
        self.assertEqual(quiet_run([]), 1)
        self.assertEqual(quiet_run([("a", lambda: None)], 0), 1)
        self.assertEqual(quiet_run([("a", lambda: None)], 1, "zzz"), 1)

    def test_a_hole_that_only_breaks_the_test_is_not_noticed(self):
        """Red because of a crash says nothing about the wall."""
        hole = {"x": ("a.py", "old", "new", "28 switched off means off")}
        for why, exit_code in (("the model was asked", 0), ("the test broke: NameError: x", 1)):
            text = f"  RED   {'28 switched off means off':32} 0 of 1   {why}"
            with mock.patch.object(run, "HOLES", hole), mock.patch.object(run, "run_with_hole", lambda *a: (1, text)), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run.test_the_tests(), exit_code, why)

    def test_a_part_is_no_green(self):
        self.assertEqual(quiet_run([("a", lambda: None), ("b", lambda: None)], 1, "a"), 2)


class Numbers(unittest.TestCase):
    def test_tries(self):
        self.assertAlmostEqual(tries.at_least_once(0.02, 100), 0.867, places=3)
        self.assertAlmostEqual(tries.simulate(0.02, 100), 0.867, delta=0.015)
        self.assertEqual(tries.tries_needed(0.02), 149)
        self.assertAlmostEqual(tries.still_possible(300), 0.01, places=3)


class Workflow(unittest.TestCase):
    def test_ours_is_fine(self):
        self.assertEqual(check_workflow.problems(FILE), [])

    def test_known_mistakes(self):
        for old, new, word in (("  pull_request:\n", "", "proposed change"), ("contents: read", "contents: write", "permissions"),
                               ("@3d3c42e5aac5ba805825da76410c181273ba90b1", "@v7", "commit"), ("ci/run.py\n", "ci/run.py || true\n", "exit code"), ("ci/run.py\n", "ci/run.py &\n", "exit code"),
                               ("    timeout-minutes: 10\n", "    timeout-minutes: 10\n    continue-on-error: true\n", "green"),
                               ("ci/run.py\n", "ci/gone.py\n", "does not exist")):
            with self.subTest(new=new):
                self.assertIn(old, FILE)
                self.assertTrue(any(word in p for p in check_workflow.problems(FILE.replace(old, new, 1))))


class Governance(unittest.TestCase):
    def check(self, old="", new="", today=date(2026, 12, 25)):
        self.assertIn(old, PAGE)
        with mock.patch.object(governance, "read", lambda path: self.read(PAGE.replace(old, new, 1))):
            return governance.problems("page", attacks.load("gateway", "gateway"), today)

    def read(self, text):
        path = attacks.HERE / "governance.md"
        with mock.patch.object(type(path), "read_text", lambda *a, **k: text):
            return self.real(path)

    def setUp(self):
        self.real = governance.read

    def test_page(self):
        self.assertIsNone(self.check())
        self.assertIn("due", self.check(today=date(2027, 7, 1)))
        self.assertIn("Owner", self.check("Junaid, head of branch operations", "TODO"))
        self.assertIn("calls a day", self.check("| 20 |", "| 200 |"))
        self.assertIn("fields", self.check("last_fee, fee_date, card_state", "last_fee, fee_date, card_state, salary"))


if __name__ == "__main__":
    unittest.main()
