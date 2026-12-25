"""py -X utf8 -m unittest test_incident          about 20 seconds, no network, no database"""
import contextlib
import io
import json
import os
import random
import shutil
import stat
import sys
import tempfile
import time
import unittest
from datetime import date
from unittest import mock

import evidence
import game
import message
import paths
import phones
import report
from stories import END, LIMIT, POINTS, PRICES, STORIES, make

KEYS = [[k for k, _, _ in p["options"]] for p in POINTS]
GOOD = ["watch", "phone", "hold", "cut", "on", "fixed", "first", "keep"]


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(self._clean)

    def _clean(self):
        for d, _, files in os.walk(self.dir):
            for f in files:
                os.chmod(os.path.join(d, f), stat.S_IWRITE)
        shutil.rmtree(self.dir)


class TheNights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = {s: paths.all_paths(s) for s in STORIES}              # every path of every night, 17,496 in all

    def test_every_path_of_every_story_reaches_its_end(self):
        want = 1
        for k in KEYS:
            want *= len(k)
        for s, res in self.all.items():
            self.assertEqual(len(res), want, s)
        n = game.play(1, GOOD, "mules")
        self.assertEqual([r["type"] for r in n.log].count("decision"), 8)
        self.assertEqual((n.log[-1]["type"], n.i), ("end", len(n.events)))

    def test_no_path_is_always_right(self):
        """For each path there is a night in which another one is cheaper. Also when the bank has other prices."""
        for change in ({}, {"honest": 20}, {"honest": 0.2}, {"stolen": 0.2}, {"systems": 500}, {"late": 30, "words": 100}):
            prices = dict(PRICES, **change)
            sets = [set(paths.best(res, prices)[1]) for res in self.all.values()]
            self.assertEqual(set.intersection(*sets), set(), change)

    def test_no_single_answer_about_the_night_is_right_in_all_nights(self):
        """alarm, money, regulator depend on the night. press and demand don't: those can be prepared on paper."""
        for i, p in enumerate(POINTS):
            sets = [{c[i] for c in paths.best(res)[1]} for res in self.all.values()]
            same = set.intersection(*sets)
            self.assertEqual(bool(same), p["name"] in ("place", "press", "demand"), p["name"])

    def test_the_result_does_not_hang_on_one_night_number(self):
        for seed in (7, 99):
            for s in STORIES:
                low = paths.best(self.all[s])[1][0]
                worse = [idle for idle in ([p["idle"] for p in POINTS],) if paths.cost(game.play(seed, idle, s).harm) <= paths.cost(game.play(seed, low, s).harm)]
                self.assertEqual(worse, [], (seed, s))


class TheGame(Folder):
    def test_the_same_number_is_the_same_night(self):
        for seed in range(12):
            make.cache_clear()
            a = game.play(seed, GOOD).log
            make.cache_clear()
            self.assertEqual(a, game.play(seed, GOOD).log)
        self.assertEqual({make(s)[1]["story"] for s in range(30)}, set(STORIES))
        self.assertNotEqual(game.play(1, GOOD, "mules").log, game.play(2, GOOD, "mules").log)

    def test_the_first_minutes_look_alike_in_all_stories(self):
        first = [[(e.src, e.text) for e in make(5, s)[0] if e.minute < POINTS[0]["minute"]] for s in STORIES]
        self.assertTrue(all(len(f) == len(first[0]) for f in first))
        self.assertEqual({tuple(x for x in f if x[0] == "detect") for f in first}.__len__(), 1)

    def test_a_decision_changes_what_comes_next(self):
        on = game.play(1, GOOD[:3] + ["cut"] + GOOD[4:], "locked")
        off = game.play(1, GOOD[:3] + ["leave"] + GOOD[4:], "locked")
        self.assertEqual(on.harm.get("systems", 0), 0)
        self.assertEqual(off.harm["systems"], 4)

    def test_each_hard_decision_has_innocent_victims(self):
        """The same night twice, with only this one decision changed."""
        for story, i, mild, hard, more in (("release", 2, "run", "hold", 59), ("mules", 2, "run", "stop", 450), ("inside", 4, "on", "off", 230), ("release", 3, "leave", "cut", 180)):
            a, b = (game.play(1, GOOD[:i] + [x] + GOOD[i + 1:], story).harm.get("honest", 0) for x in (mild, hard))
            self.assertEqual(b - a, more, (story, hard))

    def test_the_line_and_the_damage_tell_the_same_amount(self):
        found = 0
        for seed in range(5):
            for story in STORIES:
                for e in make(seed, story)[0]:
                    if "stolen" in e.harm:
                        found += 1
                        self.assertIn(f"  {e.harm['stolen'] * 1000:,}  score=", e.text)
        self.assertGreater(found, 50)

    def test_slow_thinking_costs(self):
        fast, slow = (game.play(1, GOOD, "locked", think=t).harm.get("systems", 0) for t in (1, 5))
        self.assertEqual((fast, slow), (0, 1))

    def test_nobody_awake_costs_eight_minutes(self):
        a = game.play(1, ["watch", "phone", "stop"] + GOOD[3:], "inside").log
        b = game.play(1, ["watch", "nobody", "stop"] + GOOD[3:], "inside").log
        self.assertEqual([[r["waited_for_a_yes"] for r in x if r["type"] == "decision"][2] for x in (a, b)], [2, 10])

    def test_the_server_of_the_netbank_needs_a_yes_too(self):
        for story, want in (("release", 2), ("locked", 0)):
            d = [r for r in game.play(1, GOOD, story).log if r["type"] == "decision"]
            self.assertEqual(d[3]["waited_for_a_yes"], want, story)

    def test_the_sign_for_the_netbank_comes_before_the_question(self):
        ask = POINTS[4]["minute"]
        low = [e.minute for e in make(1, "mules")[0] if e.kind == "sign" and e.harm and "score=40" in e.text and not e.needs]
        self.assertLess(min(low), ask)
        self.assertGreater(max(low), ask)

    def test_pulling_the_plug_destroys_evidence(self):
        n = game.play(1, ["off"] + GOOD[1:], "locked")
        self.assertEqual(next(r for r in n.log if r["type"] == "decision")["evidence_lost"], ["memory of TRAINING-1"])

    def test_a_sentence_of_a_line_does_not_give_the_story_away(self):
        n = game.play(3, GOOD)
        _, text = quiet(game.run, 3, True, ["b"] * 8, folder=self.dir)
        for word in ("noise", "sign (", "false_lead", n.info["story"], n.info["truth"]):
            self.assertNotIn(word, text)


class TheClock(Folder):
    """No waiting in these tests: the clock is ours."""

    def night(self, script):
        """script: one (seconds until the answer, text) per question. Returns the decisions."""
        now, given = [0.0], iter(script)

        def ask(left):
            seconds, text = next(given)
            if seconds > left:
                now[0] += left
                return None
            now[0] += seconds
            return text
        quiet(game.run, 4, ask=ask, clock=lambda: now[0], sleep=lambda s: None, folder=self.dir)
        return [r for r in report.load(os.path.join(self.dir, "night-4.jsonl")) if r["type"] == "decision"]

    def test_thinking_moves_the_clock_and_too_late_is_no_decision(self):
        d = self.night([(3, "a fast"), (40, "c slow"), (91, "b too late"), (89.9, "c just in time")] + [(1, "b x")] * 4)
        self.assertEqual([x["think"] for x in d[:4]], [1, 3, LIMIT, LIMIT])
        self.assertEqual([x["nobody_decided"] for x in d[:4]], [False, False, True, False])
        self.assertEqual(d[2]["choice"], POINTS[2]["idle"])

    def test_a_wrong_letter_does_not_stop_the_clock(self):
        d = self.night([(50, "z"), (50, "a I was too late")] + [(1, "b x")] * 7)
        self.assertTrue(d[0]["nobody_decided"])

    def test_the_real_keyboard_reader_gives_up_in_time(self):
        r, w = os.pipe()
        pipe = os.fdopen(r, encoding="utf-8")
        writer = os.fdopen(w, "wb", buffering=0)
        self.addCleanup(pipe.close)
        self.addCleanup(time.sleep, 0.2)            # last added runs first: the reader sees the end, then its side is closed
        self.addCleanup(writer.close)
        k = game.Keyboard(pipe)
        t = time.monotonic()
        self.assertIsNone(k.ask(0.3))
        self.assertLess(time.monotonic() - t, 3)
        writer.write(b"a an old answer\n")
        time.sleep(0.2)
        k.forget()
        writer.write(b"b the new one\n")
        self.assertEqual(k.ask(3), "b the new one\n")
        writer.close()
        self.assertIsNone(k.ask(3))
        self.assertTrue(k.closed)

    def test_a_half_line_does_not_answer_the_next_question(self):
        class Slow(game.Keyboard):
            """The first line arrives a moment after the time is over. Then the player answers each question."""
            def __init__(self, stream):
                self.person, self.stale = True, False
                self.closed, self.lines, self.asked = False, ["b half a li", "c new answer"] + ["b x"] * 6, 0

            def ask(self, seconds):
                self.asked += 1
                return None if self.asked == 1 else self.lines.pop(0)

            def forget(self):
                pass
        with mock.patch.object(game, "Keyboard", Slow):
            quiet(game.run, 4, sleep=lambda s: None, folder=self.dir)
        d = [r for r in report.load(os.path.join(self.dir, "night-4.jsonl")) if r["type"] == "decision"]
        self.assertEqual((d[0]["nobody_decided"], d[1]["reason"].strip()), (True, "new answer"))

    def test_a_half_line_without_enter_is_thrown_away_later(self):
        """Nobody pressed Enter when the time was over. The old half line then stands in front of the next answer."""
        r, w = os.pipe()
        pipe, writer = os.fdopen(r, encoding="utf-8"), os.fdopen(w, "wb", buffering=0)
        self.addCleanup(pipe.close)
        self.addCleanup(time.sleep, 0.2)
        self.addCleanup(writer.close)
        k = game.Keyboard(pipe)
        k.stale = True
        writer.write(b"b the cala I cut it\n")
        time.sleep(0.2)
        self.assertIsNone(quiet(k.ask, 0.3)[0])
        writer.write(b"a I cut it\n")
        self.assertEqual(k.ask(3), "a I cut it\n")

    def test_answers_from_a_file_are_used(self):
        """They all arrive before the first question. For a person that would be an old answer, for a file it is not."""
        p = os.path.join(self.dir, "answers.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write("a one\nc two\nc three\nc four\na five\nb six\nc seven\na eight\n")
        with open(p, encoding="utf-8") as f, mock.patch.object(sys, "stdin", f):
            quiet(game.run, 4, fast=True, folder=self.dir)
            time.sleep(0.2)
        d = [r for r in report.load(os.path.join(self.dir, "night-4.jsonl")) if r["type"] == "decision"]
        self.assertEqual([x["reason"] for x in d], "one two three four five six seven eight".split())

    def test_nobody_deciding_is_told_as_what_happens_then(self):
        _, text = quiet(game.run, 4, fast=True, answers=[], folder=self.dir)
        self.assertIn("Nobody has decided. Asma takes the mail for spam", text)

    def test_no_input_at_all_still_ends(self):
        quiet(game.run, 4, fast=True, answers=[], folder=self.dir)
        d = [r for r in report.load(os.path.join(self.dir, "night-4.jsonl")) if r["type"] == "decision"]
        self.assertTrue(all(x["nobody_decided"] for x in d))


class TheReport(Folder):
    def test_it_is_made_from_the_log_alone(self):
        quiet(game.run, 11, True, ["b because"] * 8, folder=self.dir)
        rows = report.load(os.path.join(self.dir, "night-11.jsonl"))
        with mock.patch("stories.make", side_effect=AssertionError("the report asked the game")):
            text = report.report(rows)
        self.assertIn("because", text)
        self.assertIn(rows[-1]["truth"], text)
        for k, v in rows[-1]["harm"].items():
            self.assertIn(f"{v:,}", text)

    def test_the_decision_log_holds_no_later_knowledge(self):
        quiet(game.run, 11, True, ["b", "b why | not"] + [""] * 6, folder=self.dir)
        rows = report.load(os.path.join(self.dir, "night-11.jsonl"))
        text = report.decision_log(rows)
        self.assertNotIn(rows[-1]["truth"], text)
        self.assertNotIn("False lead", text)
        self.assertIn("NO REASON WRITTEN", text)
        self.assertTrue(all(x.count("|") == 7 for x in text.splitlines() if x.startswith("|")))

    def test_a_night_that_was_stopped_is_refused(self):
        p = os.path.join(self.dir, "x")
        with open(p, "w") as f:
            f.write('{"type": "start", "night": 1}\n')
        self.assertRaises(SystemExit, report.load, p)


class TheEvidence(Folder):
    def setUp(self):
        super().setUp()
        self.src = os.path.join(self.dir, "night.jsonl")
        with open(self.src, "w") as f:
            f.write("03:16 decided\n")
        self.reg = evidence.Register(os.path.join(self.dir, "store"))
        self.reg.take(self.src, "Asma", "log of the night")
        self.reg.give("E-001", "Asma", "Saba", "for the lawyer")
        self.kept = f"2:{self.reg.rows()[-1]['hash'][:16]}"
        self.copy = os.path.join(self.reg.store, "E-001_night.jsonl")

    def write(self, rows):
        with open(self.reg.path, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)

    def test_nothing_changed(self):
        self.assertEqual(self.reg.check(self.kept), [])

    def test_one_changed_letter_in_the_file(self):
        os.chmod(self.copy, stat.S_IWRITE)
        with open(self.copy, "w") as f:
            f.write("03:11 decided\n")
        self.assertIn("E-001: the file is not the one we took", self.reg.check()[0])
        self.assertRaises(SystemExit, self.reg.take, self.src, "Asma", "more")            # and nothing is added to damaged evidence

    def test_a_missing_file_and_a_stranger(self):
        os.chmod(self.copy, stat.S_IWRITE)
        os.rename(self.copy, self.copy + ".old")
        bad = self.reg.check()
        self.assertEqual(len(bad), 2)

    def test_each_field_of_each_line_counts(self):
        rows = self.reg.rows()
        for i, r in enumerate(rows):
            for k in r:
                changed = [dict(x) for x in rows]
                changed[i][k] = "x"
                self.write(changed)
                self.assertTrue(self.reg.check(), (i, k))

    def test_a_changed_line_with_a_new_hash_of_its_own_breaks_the_next_one(self):
        rows = self.reg.rows()
        rows[0]["who"] = "Omar"
        rows[0]["hash"] = evidence.row_hash(rows[0])
        self.write(rows)
        self.assertIn("line 2 does not follow line 1", self.reg.check()[0])

    def test_a_line_taken_out(self):
        self.write(self.reg.rows()[1:])
        self.assertIn("missing", self.reg.check()[0])

    def test_only_the_kept_hash_sees_a_cut_end_and_a_new_register(self):
        self.write(self.reg.rows()[:1])
        self.assertEqual(self.reg.check(), [])                      # the handover is gone, and the chain is happy
        self.assertIn("has 1 lines", self.reg.check(self.kept)[0])
        rows = [dict(r) for r in self.reg.rows()] + [dict(nr=2, at_utc="x", what="handed over", item="E-001", who="Asma", to="Omar", why="y")]
        rows[1]["before"] = rows[0]["hash"]
        rows[1]["hash"] = evidence.row_hash(rows[1])
        self.write(rows)
        self.assertEqual(self.reg.check(), [])
        self.assertIn("written again", self.reg.check(self.kept)[0])

    def test_only_the_holder_can_hand_it_over(self):
        for who, to in (("Asma", "Omar"), ("Saba", "Saba"), ("Omar", "Saba")):
            self.assertRaises(SystemExit, self.reg.give, "E-001", who, to, "x")
        self.reg.give("E-001", "Saba", "Junaid", "for the board")
        self.assertEqual(self.reg.check(), [])

    def test_a_line_whose_text_was_changed_but_not_its_meaning(self):
        with open(self.reg.path, encoding="utf-8") as f:
            text = f.read()
        for bad in (text.replace('"who": "Asma"', '"who": "Omar", "who": "Asma"', 1), text[:40], "[1]\n" + text):
            with open(self.reg.path, "w", encoding="utf-8") as f:
                f.write(bad)
            self.assertTrue(self.reg.check(), bad[:60])

    def test_no_register_is_no_good_news(self):
        self.assertIn("no register", evidence.Register(os.path.join(self.dir, "empty")).check()[0])
        self.assertTrue(self.reg.check(""))

    def test_who_and_why_are_needed(self):
        for empty in ("-", "?", "\u200b", "\u3000"):
            self.assertRaises(SystemExit, self.reg.take, self.src, empty, "x")
        self.assertRaises(SystemExit, self.reg.take, self.src, " ", "x")
        self.assertRaises(SystemExit, self.reg.take, self.src, "Asma", "")
        self.assertRaises(SystemExit, self.reg.give, "E-009", "Asma", "Saba", "x")


FINE = """WRITTEN: 2026-12-11 03:37 +05:00
WRITTEN BY: security engineer on call
APPROVED BY: head of security
KNOWN:
- 2026-12-11 02:53 +05:00 | line 3 | An alarm reported failed sign-ins on five accounts from one computer.
NOT KNOWN:
- Whether customer data left the bank. How it began.
DONE:
- 2026-12-11 03:17 +05:00 | decision 4 | One server was cut off the network. It is still switched on.
NEXT MESSAGE: 2026-12-11 05:30 +05:00
CONTACT: head of security, 0000-0000003
"""


class TheMessage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.night = [{"type": "start", "night": 11}] + game.play(11, GOOD).log

    def no(self, old, new, why):
        self.assertIn(old, FINE)
        bad = message.check(FINE.replace(old, new, 1), self.night)
        self.assertTrue(any(why in b for b in bad), (new, bad))

    def test_a_good_one_passes(self):
        self.assertEqual(message.check(FINE, self.night), [])
        self.assertEqual(message.check(FINE.replace("2026-12-11 02:53 +05:00", "2026-12-10 21:53 Z"), self.night), [])      # the same moment

    def test_times(self):
        t = "2026-12-11 02:53 +05:00 |"
        self.no(t, "02:53 |", "not a full time")
        self.no(t, "2026-12-11 02:53 |", "no time zone")
        self.no(t, "2026-12-11 02:53 PKT |", "is not enough")
        self.no(t, "2026-12-11 02:53 Z |", "line 3 was at")
        self.no(t, "2026-13-11 02:53 +05:00 |", "does not exist")
        self.no("from one computer.", "from one computer until 02:55.", "inside the sentence has no zone")
        self.assertEqual(message.check(FINE.replace("from one computer.", "from one computer until 02:55 +05:00."), self.night), [])
        self.no("NEXT MESSAGE: 2026-12-11 05:30", "NEXT MESSAGE: 2026-12-11 02:30", "not after WRITTEN")

    def test_guesses(self):
        for text in ("It was probably a test.", "The server seems infected.", "A hacker was on the computer.", "The files are locked because of a virus.",
                     "No customer data was taken.", "The situation is fully under control.", "It looks like a test.", "Presumably a test.", "About 5 accounts.",
                     "No data left the bank.", "Nothing was stolen.", "Customers are not affected.", "All customer data is safe.", "Intruders were on it.", "We were attacked."):
            self.no("An alarm reported failed sign-ins on five accounts from one computer.", text, "KNOWN: a")
        self.no("line 3", "line 900", "without a source is a guess")
        self.no("| line 3 |", "| Asma told me |", "without a source is a guess")
        self.no("Whether customer data left the bank. How it began.", "nothing", "there is always something")

    def test_customer_data(self):
        for text in ("SB06360", "SITA-0042", "PK36 SITA 0000 0011 2345 6702", "4111 1111 1111 1111", "42101-1234567-1", "0300 1234567", "a.b@sitarabank.example", "ctl_omar_admin", "Omar",
                     "SB 06360", "sb-06360", "SITA 0042", "+92 300 1234567", "0092-300-1234567", "0300 123 4567", "4111.1111.1111.1111", "a.b (at) sitarabank.example",
                     "\uff33\uff2206360", "SB\uff10\uff16\uff13\uff16\uff10", "SB06\u200b360", "4111\u20111111\u20111111\u20111111"):
            self.no("How it began.", f"About {text}.", "NOT KNOWN: a")

    def test_gaps_and_two_people(self):
        self.no("head of security", "<role>", "gap of the template")
        self.no("APPROVED BY: head of security", "APPROVED BY: Security engineer on call", "same person")
        self.no("APPROVED BY: head of security", "APPROVED BY: The security engineer, on call", "same person")
        self.no("APPROVED BY: head of security", "APPROVED BY: ?", "is no answer")
        self.no("APPROVED BY: head of security", "APPROVED BY: head of security\nnobody yet", "only one line")
        for name in message.SECTIONS:
            cut = "\n".join(x for x in FINE.splitlines() if not x.startswith(name + ":"))
            self.assertTrue(message.check(cut, self.night), name)

    def test_the_example_in_the_folder_passes_with_its_own_night(self):
        folder = os.path.join(message.HERE, "sample")
        with open(os.path.join(folder, "message-11.txt"), encoding="utf-8") as f:
            self.assertEqual(message.check(f.read(), report.load(os.path.join(folder, "night-11.jsonl"))), [])

    def test_the_template_alone_is_refused(self):
        self.assertGreater(len(message.check(message.template(self.night), self.night)), 5)

    def test_known_gap_a_wrong_sentence_with_a_right_time_gets_through(self):
        text = FINE.replace("An alarm reported failed sign-ins on five accounts from one computer.", "The core system was opened from outside.")
        self.assertEqual(message.check(text, self.night), [])

    def test_every_rule_has_a_source_and_a_day(self):
        with open(os.path.join(message.HERE, "rules.json"), encoding="utf-8") as f:
            for r in json.load(f):
                self.assertTrue(r["source"] and r["opened"] and r["starts"] and r["hours"] > 0)


class ThePhones(unittest.TestCase):
    def setUp(self):
        self.p = phones.load()

    def test_every_role_works_without_the_banks_own_network(self):
        bad = phones.check(self.p, ("mail", "chat", "desk"), date(2026, 12, 25))
        self.assertFalse([b for b in bad if "nobody can be reached" in b])

    def test_faults_in_the_list_are_found(self):
        day = date(2026, 12, 25)
        self.p["roles"]["talks"] = ["Rehan", "Rehan"]
        self.p["people"]["Rehan"]["ways"] = {"mail": "x"}
        self.p["roles"]["writes"][0] = "You"
        text = " ".join(phones.check(self.p, ("mail",), day))
        for word in ("only one person", "nobody can be reached", "leads and writes"):
            self.assertIn(word, text)
        self.assertIn("nobody has checked", " ".join(phones.check(self.p, (), date(2027, 6, 1))))

    def test_a_date_in_the_future_and_unknown_names(self):
        self.assertIn("in the future", " ".join(phones.check(self.p, (), date(2026, 11, 1))))
        for what, silent in (("yes", []), (" ", []), ("netbank", ["Juniad"])):
            self.assertRaises(SystemExit, phones.ask, self.p, what, silent)

    def test_the_paper_holds_no_way_that_falls_with_the_bank(self):
        text = phones.paper(self.p)
        self.assertNotIn("ext. 702", text)
        self.assertNotIn("@", text)

    def test_somebody_may_always_decide(self):
        self.assertEqual(phones.ask(self.p, "netbank")[1:], ("Junaid", 0))
        self.assertEqual(phones.ask(self.p, "netbank", ["Junaid"])[1:], ("Saba", 5))
        self.assertEqual(phones.ask(self.p, "netbank", ["Junaid", "Saba"])[1:], ("You", 10))


class TheMixedExercise(unittest.TestCase):
    def test_ours_is_right_and_the_empty_one_is_not(self):
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mixed")
        sys.path.insert(0, folder)
        self.addCleanup(sys.path.remove, folder)
        import mixed
        import solutions
        import start_cases
        self.assertEqual(set(mixed.run(solutions).values()), {None})
        self.assertNotIn(None, mixed.run(start_cases).values())


if __name__ == "__main__":
    random.seed(1)
    unittest.main()
