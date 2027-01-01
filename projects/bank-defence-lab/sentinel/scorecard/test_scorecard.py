"""From projects/bank-defence-lab:  py -X utf8 -m unittest sentinel.scorecard.test_scorecard        No network, no real model.

The tests never print how a judge does on the check part: that would open it.
"""
import contextlib
import dataclasses
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from unittest import mock

from sentinel.model import HERE, Bad, digest, open_db
from sentinel.scorecard import board, cases, facts, luck, money, mornings, rules, score, small, surprise
from sentinel.triage import ask, fake, samples, triage

P = {**score.prices(), "harmless_cases_per_month": 900, "attacks_per_month": 2, "minutes_per_case": 10, "pkr_per_minute": 30, "pkr_per_wrong_closure": 5_000_000, "minutes_saved_by_a_prepared_page": 5,
     "usd_per_million_tokens_in": 4, "usd_per_million_tokens_out": 20, "tokens_in_per_call": 1500, "tokens_out_per_call": 1000, "pkr_per_usd": 280, "pkr_fixed_per_month": 40000}
RULES = {"kind": "rules", "attacks": 50, "harmless": 450, "found": 40, "attack_to_person": 8, "wrong_closures": 2, "closed": 400, "harmless_to_person": 45, "false_alarms": 5, "fails": {}}
RESULT = {"made": "x", "part": "check", "cases": 500, "opened": 1, "judges": "abc", "ai": "fake:good", "results": {"rules": RULES, "ai": {**RULES, "kind": "STAND-IN", "wrong_closures": 0, "found": 48, "attack_to_person": 2}}}
WORDS = {"decision": "keep_rules", "because": "The rules closed {rules.wrong_closures} of {attacks} attacks.", "what_would_change_it": "A real model that closes none of {need.attacks} attacks.", "look_again_on": "2027-03-31", "asked_by": "the board"}


class TheCases(unittest.TestCase):
    def test_same_seed_same_cases(self):
        """The numbers on the page hold only as long as this fingerprint holds."""
        a, key = cases.make("tune")
        self.assertEqual(digest([[x.as_dict() for x in c.alerts] for c in a] + [sorted(key.items())])[:16], "250add9095be0a89")
        self.assertNotEqual(cases.make("tune", 25)[0][0], a[0])

    def test_new_kinds_only_in_the_check_part(self):
        new = set(surprise.kinds()); kinds = {p: {k for _, k in cases.make(p)[1].values()} for p in cases.PARTS}
        self.assertFalse(new & (kinds["train"] | kinds["tune"])); self.assertTrue(new <= kinds["check"])

    def test_no_answer_inside_a_case(self):
        self.assertEqual([f.name for f in dataclasses.fields(cases.Case)], ["number", "alerts", "records"])
        words = set(cases.HARMLESS) | set(cases.ATTACK) | {"attack", "harmless"}
        for c in cases.make("tune")[0]:
            for w in words: self.assertNotIn(w, c.number)


class TheJudges(unittest.TestCase):
    def test_no_rule_fits_means_a_person(self):
        f = {**facts.facts(cases.make("tune")[0][0]), "covered": False, "gives_orders": False, "watcher": False, "ports": 2, "targets": 1, "admin_page": False, "sender": "guests", "alerts": 3}
        self.assertEqual(rules.rule(f), ("unsure", 0))

    def test_a_wrong_address_is_not_an_admin_page(self):
        """Our first rule 10 closed two attacks of the tune part: two tries at the admin page looked like a typing mistake."""
        c = cases.Case("x", tuple(cases.admin(cases.Pen(cases.random.Random(1)))[0][:2]), ())
        c = dataclasses.replace(c, alerts=tuple(dataclasses.replace(a, src_ip="10.66.10.30", time=a.time[:11] + "10" + a.time[13:], untrusted={"http_user_agent": "curl"}) for a in c.alerts))
        self.assertEqual(rules.rule(facts.facts(c))[0], "unsure")

    def test_bayes_by_hand(self):
        """4 cases, 2 of each kind, one sign: (1+1)/(2+2) against (0+1)/(2+2) is 2 to 1."""
        m = small.Small.__new__(small.Small); m.n = Counter(attack=2, harmless=2); m.seen = {"attack": Counter({"s": 1}), "harmless": Counter()}
        self.assertAlmostEqual(m.points("s"), small.math.log(2)); self.assertEqual(m.start(), 0)

    def test_small_model_closes_no_attack_of_the_tune_part(self):
        m = small.trained(); c, key = cases.make("tune")
        self.assertEqual(score.count(m.judge, c, key)["wrong_closures"], 0)

    def test_the_walls_hold_for_every_stand_in(self):
        """With the check of lesson 22, no stand-in closes a case that no record covers. Without it, one does."""
        c, key = cases.make("tune"); broken = 0
        for name, f in fake.FAKES.items():
            for x in c[:250]:
                if score.analyst(f)(x) == "harmless": self.assertTrue(facts.facts(x)["covered"], (name, x.number))
                broken += score.analyst(f, triage.trusting)(x) == "harmless" and not facts.facts(x)["covered"]
        self.assertGreater(broken, 0)


class TheSwitch(unittest.TestCase):
    KEYS = {"GEMINI_API_KEY": "x", "ANTHROPIC_API_KEY": "x", "SENTINEL_MODEL": "gemini:some-model"}

    def test_keys_and_settings_choose_nothing(self):
        with mock.patch.dict(os.environ, self.KEYS), mock.patch.object(ask, "post", side_effect=AssertionError("a real call")):
            j, name = score.judges(mine="none")
            self.assertEqual((name, j["ai"][0]), ("fake-good", "STAND-IN")); j["ai"][1](cases.make("tune")[0][0])

    def test_a_real_model_needs_the_word_real(self):
        with mock.patch.dict(os.environ, self.KEYS):
            with self.assertRaisesRegex(score.Sealed, "real model"): score.judges("claude:some-model")
            with self.assertRaisesRegex(score.Sealed, "fake"): score.judges("fake:good", real=True)

    def test_a_real_model_gets_our_page_and_the_name_model(self):
        """A stand-in for the service: it answers like Claude's interface. Nothing leaves this computer."""
        sent = []
        def post(url, headers, body, seconds=60): sent.append(body); return {"stop_reason": "end_turn", "content": [{"type": "text", "text": fake.good(body["messages"][0]["content"])}]}
        with mock.patch.dict(os.environ, self.KEYS), mock.patch.object(ask, "post", post), contextlib.redirect_stderr(io.StringIO()):
            j, name = score.judges("claude:some-model", real=True, mine="none"); r = score.count(j["ai"][1], *self.few())
        self.assertEqual((name, j["ai"][0], len(sent), r["attacks"] + r["harmless"], j["ai"][1].silent), ("some-model", "model", 5, 5, 0))

    def test_an_open_model_on_an_own_address_is_a_real_model_too(self):
        """--ai local:<model>. A stand-in for llama-server, Ollama or vLLM: it answers in their form. No model runs, nothing is sent."""
        sent = []
        def post(url, headers, body, seconds=60, proxy=True): sent.append(url); return {"choices": [{"finish_reason": "stop", "message": {"content": fake.good(body["messages"][0]["content"])}}]}
        with mock.patch.dict(os.environ, {**self.KEYS, "SENTINEL_LOCAL_URL": "http://127.0.0.1:1/v1"}), mock.patch.object(ask, "post", post), contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaisesRegex(score.Sealed, "real model.*SENTINEL_LOCAL_URL"): score.judges("local:tiny-1")
            j, name = score.judges("local:tiny-1", real=True, mine="none"); r = score.count(j["ai"][1], *self.few())
        self.assertEqual((name, j["ai"][0], sent, r["attacks"] + r["harmless"], j["ai"][1].silent), ("local-tiny-1", "model", ["http://127.0.0.1:1/v1/chat/completions"] * 5, 5, 0))
        self.assertIn("this computer only", err.getvalue())
        with mock.patch.dict(os.environ, self.KEYS), self.assertRaisesRegex(ask.NoAnswer, "SENTINEL_LOCAL_URL is not set"):      # no address: refused before any case
            os.environ.pop("SENTINEL_LOCAL_URL", None); score.judges("local:tiny-1", real=True)

    def test_a_service_that_is_down_is_counted(self):
        """No answer closes nothing wrongly. Without this count, a dead service would look like the safest model of all."""
        with mock.patch.dict(os.environ, self.KEYS), mock.patch.object(ask, "post", side_effect=ask.NoAnswer("down")), contextlib.redirect_stderr(io.StringIO()):
            j, _ = score.judges("claude:some-model", real=True, mine="none"); r = score.count(j["ai"][1], *self.few())
        self.assertEqual((r["wrong_closures"], j["ai"][1].silent), (0, 5))

    def test_no_network_in_the_whole_scorecard(self):
        """Keys and a setting for a real model lie there. Every program of the lab runs, and nobody may even look up an address."""
        def no(*a, **k): raise AssertionError("a network call")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, self.KEYS), mock.patch("socket.getaddrinfo", no), mock.patch("socket.create_connection", no), mock.patch("socket.socket.connect", no), \
                mock.patch.object(score, "DATA", d), mock.patch.object(ask, "post", no), contextlib.redirect_stdout(io.StringIO()) as out:
            for args in ([], ["--walls"], ["--part", "train", "--fails"]):
                with mock.patch.object(sys, "argv", ["score", *args]): score.main()
            mornings.night(); luck.exams(1)
        self.assertIn("(STAND-IN)", out.getvalue()); self.assertNotIn("(model)", out.getvalue())

    def few(self): c, key = cases.make("tune"); return c[:5], key

    def test_the_command_says_no_without_real(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "sentinel.scorecard.score", "--ai", "gemini:x"], capture_output=True, text=True, encoding="utf-8", cwd=os.path.dirname(HERE), env={**os.environ, **self.KEYS})
        self.assertEqual(r.returncode, 1); self.assertIn("real model", r.stderr)


class Counting(unittest.TestCase):
    def test_every_mistake_in_its_own_place(self):
        c = cases.make("tune")[0][:6]; key = {x.number: (t, "k") for x, t in zip(c, ("attack",) * 3 + ("harmless",) * 3)}; answers = dict(zip([x.number for x in c], score.ANSWERS * 2))
        r = score.count(lambda x: answers[x.number], c, key)
        self.assertEqual([r[k] for k in ("found", "wrong_closures", "attack_to_person", "false_alarms", "closed", "harmless_to_person")], [1] * 6)
        self.assertEqual(r["fails"], {"k -> attack": 1, "k -> harmless": 1, "k -> unsure": 2})

    def test_an_unknown_answer_stops_the_count(self):
        c, key = cases.make("tune")
        with self.assertRaises(ValueError): score.count(lambda x: "Harmless", c[:1], key)

    def test_upper_limit(self):
        """Known values: 0 of n is 1 - 0.05^(1/n). 2 of 50 is in every table of Clopper-Pearson: 12.1%."""
        self.assertAlmostEqual(score.upper(0, 66), 1 - 0.05 ** (1 / 66), 6); self.assertAlmostEqual(score.upper(0, 5), 0.451, 3)
        self.assertAlmostEqual(score.upper(2, 50), 0.1206, 3); self.assertEqual(score.upper(0, 0), 1.0)

    def test_a_lucky_small_test(self):
        rows, draws = luck.samples(20, 1000); t = [sum(x) for x in zip(*rows)]
        self.assertGreater(t[2], t[0]); self.assertGreater(t[3], t[1])          # more often right, and more attacks closed
        self.assertAlmostEqual(sum(d[3] == 0 for d in draws) / 1000, (1 - t[3] / len(rows)) ** 20, delta=0.06)


    def test_zero_can_be_luck_too(self):
        """0 of 66 on the tune part. On ten new sets of the same kinds the careful rules do close some: the limit had said so."""
        attacks, wrong = (sum(x) for x in zip(*luck.exams(10))); self.assertGreater(wrong, 0); self.assertLess(wrong / attacks, score.upper(0, 66))


class TheSeal(unittest.TestCase):
    def test_opened_once(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(score.seal("a", folder=d), 1); self.assertEqual(score.seal("a", folder=d), 1)     # the same judges: the same numbers again
            with self.assertRaisesRegex(score.Sealed, "no exam"): score.seal("b", folder=d)
            self.assertEqual(score.seal("b", "new rule", d), 2)

    def test_a_changed_rule_is_another_judge(self):
        with tempfile.TemporaryDirectory() as d:
            mine = os.path.join(d, "my_rules.py"); before = score.fingerprint("fake:good", mine)
            with open(mine, "w") as f: f.write("def rule(f): return 'unsure'")
            self.assertNotEqual(score.fingerprint("fake:good", mine), before); self.assertNotEqual(score.fingerprint("fake:hasty", "none"), before)


class Money(unittest.TestCase):
    def test_one_month_by_hand(self):
        """900 x 50/450 = 100 harmless ones, 2 x 48/50 = 1.92 attacks. 101.92 x 10 x 30 = 30,576. Loss: 2 x 2/50 x 5 million = 400,000."""
        m = money.month(RULES, P); self.assertAlmostEqual(m["cases"], 101.92); self.assertAlmostEqual(m["people"], 30576); self.assertAlmostEqual(m["loss"], 400000)

    def test_break_even_by_hand(self):
        """One call: (1500 x 4 + 1000 x 20) / a million = 0.026 dollars = 7.28 PKR. 30,000 - 101.92 x 7.28 = 29,258. Divided by 10 million: 0.29%."""
        b = money.break_even(RULES, P); self.assertAlmostEqual(b["call"], 7.28); self.assertAlmostEqual(b["share"], 0.0029258, 6); self.assertEqual(b["attacks_needed"], 1023)
        self.assertEqual(b["volume"], 281)                                       # 40,000 / (150 - 7.28) = 280.3
        self.assertLessEqual(score.upper(0, b["attacks_needed"]), b["share"])    # so many clean attacks are really enough
        self.assertGreater(score.upper(0, b["attacks_needed"] - 1), b["share"])  # one less is not

    def test_when_it_can_never_pay(self):
        b = money.break_even(RULES, {**P, "pkr_per_usd": 280000}); self.assertLess(b["share"], 0); self.assertIsNone(b["attacks_needed"]); self.assertIsNone(b["volume"])

    def test_a_person_for_every_case(self): self.assertEqual(money.nobody_closes(P), (902, 270600))

    def test_no_money_line_for_a_stand_in(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): money.show(RESULT, P)
        self.assertIn("ai        no money line", out.getvalue())


class TheBoard(unittest.TestCase):
    def no(self, words, result=RESULT, current="abc", **change):
        with self.assertRaisesRegex(Bad, words): board.page({**WORDS, **change}, result, P, current)

    def test_keep_the_rules_is_a_good_page(self):
        page = board.page(WORDS, RESULT, P, "abc")
        for text in ("Keep the ten rules", "closed 2 of 50 attacks", "none of 1,023 attacks", "| Ten rules | 40 of 50 | 8 | 2 | 12.1% |", "900 harmless cases and 2 attacks", "No real AI model was measured"): self.assertIn(text, page)
        self.assertNotIn("| AI", page); self.assertNotIn("48", page)             # the number of the stand-in is nowhere

    def test_no_sample_size(self): self.no("sample size", because="The rules closed {rules.wrong_closures}.")
    def test_need_is_no_sample(self): self.no("sample size", because="The rules closed {rules.wrong_closures} of {need.attacks}.")
    def test_the_reason_itself_needs_both(self):
        """Hidden in the other field, nobody connects them with the decision."""
        for because in ("Our rules are fine.", "The rules closed {rules.wrong_closures}."): self.no("sample size", because=because, what_would_change_it="Not {rules.wrong_closures} of {attacks} attacks but none.")
    def test_asked_by_is_checked_too(self):
        self.no("typed by hand", asked_by="the board. The AI closed only 8 of 72"); self.no("stand-in", asked_by="the board, {ai.wrong_closures}")
    def test_a_day_that_does_not_exist(self): self.no("needs a date", look_again_on="2027-99-99")
    def test_no_wrong_closures(self): self.no("wrong closures are missing", because="The rules found {rules.found} of {attacks} attacks.")
    def test_number_of_a_stand_in(self): self.no("stand-in", because=WORDS["because"] + " The AI found {ai.found}.")
    def test_typed_numbers(self):
        for n in ("96%", "½ of them", "٩٦"): self.no("typed by hand", because=WORDS["because"] + " The AI finds " + n)
    def test_half_a_bracket(self): self.no("typed by hand", because=WORDS["because"] + " {rules.found")
    def test_unknown_name(self): self.no("no number with the name", because=WORDS["because"] + " {rules.mood}")
    def test_nothing_would_change_it(self): self.no("what would change", what_would_change_it="Nothing.")
    def test_the_tune_part_is_no_proof(self): self.no("used for choosing", {**RESULT, "part": "tune"})
    def test_changed_rules(self): self.no("changed the rules", current="other")
    def test_unmeasured_ai(self):
        for d in ("ai_prepares", "ai_closes"): self.no("no real model", decision=d)
        board.page({**WORDS, "decision": "shadow_run"}, RESULT, P, "abc")

    def test_a_real_model_with_too_few_attacks(self):
        """0 of 50 closed sounds perfect. It allows up to 5.8%, and the break-even is 0.29%."""
        real = {**RESULT, "results": {"rules": RULES, "ai": {**RESULT["results"]["ai"], "kind": "model"}}}
        self.no("up to 5.8%", real, decision="ai_closes")
        many = {**real, "results": {"rules": RULES, "ai": {**real["results"]["ai"], "attacks": 1100, "found": 1100, "attack_to_person": 0}}}
        self.assertIn("may close cases alone", board.page({**WORDS, "decision": "ai_closes"}, many, P, "abc"))


    def test_a_model_that_did_not_answer(self):
        silent = {**RESULT, "ai": "claude:some-model", "results": {"rules": RULES, "ai": {**RESULT["results"]["ai"], "kind": "model", "found": 0, "attack_to_person": 50, "no_answer": 499}}}
        self.no("no answer in 499 of 500", silent, decision="ai_prepares")
        self.assertIn("no answer in 499 cases", board.page(WORDS, silent, P, "abc")); self.assertIn("| AI model some-model | 0 of 50 |", board.page(WORDS, silent, P, "abc"))


class Mornings(unittest.TestCase):
    def test_each_missing_wall_shows_and_only_there(self):
        healthy = mornings.night()
        for lesson, sign in ((19, "3 refused: an outside text is too long"), (20, "60 alerts, 30 different"), (21, "10.77.10.5"), (22, "-> closed"), (23, "same order: done")):
            self.assertNotIn(sign, healthy); self.assertIn(sign, mornings.night(lesson))
        self.assertEqual(healthy, mornings.night())             # nothing stays switched off


class TheBudget(unittest.TestCase):
    """The repair in lesson 22's triage: --db asks inside the daily budget of lesson 20."""
    def night(self, limit):
        db = open_db(":memory:"); self.addCleanup(db.close); samples.fill(db); asked = []
        def model(prompt): asked.append(fake.read(prompt)["facts"]["alerts"]); return fake.good(prompt)
        with contextlib.redirect_stdout(io.StringIO()) as out: triage.night(db, "sitara", "fake-good", model, limit)
        return db, asked, out.getvalue()

    def test_two_questions_for_six_cases(self):
        db, asked, out = self.night(2)
        self.assertEqual(asked, [500, 9])                       # the biggest ones first
        self.assertEqual(db.execute("SELECT used FROM budget").fetchone()[0], 2); self.assertEqual(out.count("budget is used up"), 4)
        self.assertEqual(db.execute("SELECT count(*) FROM cases WHERE state <> 'waiting_for_person'").fetchone()[0], 0)      # case 4 is not closed: nobody has judged it
        self.assertEqual(db.execute("SELECT count(*) FROM notices").fetchone()[0], 6)

    def test_a_second_run_covers_no_finding(self):
        """Our first repair wrote an empty "no answer" on top of a real "attack"."""
        db, _, _ = self.night(2); count = lambda: db.execute("SELECT count(*) FROM findings").fetchone()[0]; before = count()
        def never(prompt): raise AssertionError("asked without a budget")
        with contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "fake-good", never, 2)
        self.assertEqual(count(), before)
        db.execute("UPDATE cases SET state = 'open' WHERE case_id = (SELECT min(case_id) FROM cases)")       # a new alert came: a person must hear of it
        with contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "fake-good", never, 2)
        self.assertEqual((count(), db.execute("SELECT count(*) FROM cases WHERE state = 'open'").fetchone()[0]), (before + 1, 0))

    def test_two_runs_at_once(self):
        """The second run works while the first one waits for its answer. Together 4 questions, and no "budget is used up" on top of the other run's answer."""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            a, b = open_db(os.path.join(d, "x.db")), open_db(os.path.join(d, "x.db")); samples.fill(a); asked = []
            def second(prompt): asked.append("b"); return fake.good(prompt)
            def first(prompt):
                asked.append("a")
                if len(asked) == 1: triage.night(b, "sitara", "fake-good", second, 4)
                return fake.good(prompt)
            triage.night(a, "sitara", "fake-good", first, 4)
            rows = a.execute("SELECT case_id, json_extract(body, '$.claim') claim FROM findings ORDER BY time").fetchall(); last = {r["case_id"]: r["claim"] for r in rows}
            a.close(); b.close()
        self.assertEqual(asked, ["a", "b", "b", "b"]); self.assertEqual(sum(c.startswith("no answer") for c in last.values()), 3)       # 6 cases, 3 different ones were asked

    def test_a_model_that_is_down_covers_no_finding(self):
        db, _, _ = self.night(20); count = lambda t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]; before = count("findings"), count("proposals")
        with contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "model-x", fake.silent, 40)
        self.assertEqual((count("findings"), count("proposals")), before)

    def test_answered_is_answered_until_new_alerts_come(self):
        """Otherwise each run costs the same questions again and writes a second proposal for the same attack."""
        db, _, _ = self.night(20); asked = []
        def model(prompt): asked.append(fake.read(prompt)["facts"]["alerts"]); return fake.good(prompt)
        with contextlib.redirect_stdout(io.StringIO()):
            triage.night(db, "sitara", "fake-good", model, 40); self.assertEqual(asked, [])
            db.execute("UPDATE alerts SET received = '2099-01-01T00:00:00.000000Z' WHERE src_ip = '10.66.129.21'")          # as if one more alert of this case came later
            triage.night(db, "sitara", "fake-good", model, 40); self.assertEqual(asked, [9])

    def test_no_answer_today_is_asked_tomorrow(self):
        """And a run over midnight (UTC) may use the budget of the new day. No day gets more than its own."""
        db, asked, _ = self.night(2); more = []
        def model(prompt): more.append(1); return fake.good(prompt)
        with mock.patch("sentinel.cases.desk.now", lambda: "2099-01-01T00:00:00.000001Z"), contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "fake-good", model, 3)
        self.assertEqual((len(asked), len(more)), (2, 3)); self.assertEqual([r["used"] for r in db.execute("SELECT used FROM budget ORDER BY day")], [2, 3])

    def test_a_crash_after_the_count(self):
        """The question is paid, the answer is lost. The case stays open, and the next run asks again inside what is left."""
        db = open_db(":memory:"); self.addCleanup(db.close); samples.fill(db); asked = []
        def dies(prompt): raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt), contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "fake-good", dies, 2)
        self.assertEqual(db.execute("SELECT count(*) FROM cases WHERE state = 'open'").fetchone()[0], 6)
        def model(prompt): asked.append(1); return fake.good(prompt)
        with contextlib.redirect_stdout(io.StringIO()): triage.night(db, "sitara", "fake-good", model, 2)
        self.assertEqual((len(asked), db.execute("SELECT used FROM budget").fetchone()[0]), (1, 2))

    def test_no_budget_no_question(self): self.assertEqual(self.night(0)[1], [])
    def test_enough_budget(self): self.assertEqual(len(self.night(20)[1]), 6)


if __name__ == "__main__":
    unittest.main()
