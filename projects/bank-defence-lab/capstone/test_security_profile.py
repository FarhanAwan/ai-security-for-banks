"""Tests for the security profile. They open no key, so you may read them at any time.

    py -X utf8 -m unittest test_security_profile
"""
import contextlib
import copy
import datetime
import io
import os
import tempfile
import unittest
from unittest import mock

import security_profile as profile
from common import Refused, read_yaml

PICK = ("GV.PO-01", "GV.RR-02", "GV.SC-07", "ID.AM-07", "ID.RA-05", "PR.AA-05", "PR.DS-01", "PR.PS-04",
        "DE.CM-01", "DE.AE-02", "RS.MA-01", "RC.RP-01")


def good():
    """A complete profile: twelve outcomes, all six functions, seven gaps, five actions."""
    rows = []
    for n, oid in enumerate(PICK):
        rating = 1 + n % 3                                       # 1, 2, 3, 1, 2, 3 ...
        rows.append({"id": oid, "wording": "The outcome in the words of the framework", "today": "The bank does a part of it",
                     "rating": rating, "evidence": "client/papers/5-policy.md" if n % 2 else "no evidence",
                     "target": 4 if n < 7 else rating, "priority": ("high", "medium", "low")[n % 3],
                     "reason": "A customer could see the data of another customer"})
    d = {"scope": "The assistant Qasid and what it can reach", "date": datetime.date(2027, 1, 8),
         "roles": ["head of security", "head of digital", "lead of the refund desk"], "outcomes": rows, "accepted": []}
    d["actions"] = [{"outcome": o["id"], "action": "Close the way that the test showed", "owner": "head of security",
                     "deadline": datetime.date(2027, 2, 1), "needs": "two days of the programmer"} for o in profile.by_size(d)[:5]]
    return d


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = cls.temp.name
        os.makedirs(os.path.join(cls.base, "client", "papers"))
        os.makedirs(os.path.join(cls.base, "my"))
        for path in ("client/papers/5-policy.md", "my/REPORT.md", "my/security-profile.md"):
            with open(os.path.join(cls.base, *path.split("/")), "w", encoding="utf-8") as f:
                f.write("x\n")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def bad(self, d):
        return profile.check(d, self.base)[0]

    def refused(self, d, *parts):
        """One of the lines must hold all these parts."""
        lines = self.bad(d)
        self.assertTrue(any(all(p in line for p in parts) for line in lines), f"{parts} not in {lines}")


class TheList(unittest.TestCase):
    def test_106_outcomes_in_22_categories_and_6_functions(self):
        self.assertEqual((len(profile.IDS), len(profile.CSF), len(profile.FUNCTIONS)), (106, 22, 6))
        self.assertEqual({c[:2] for c in profile.CSF}, set(profile.FUNCTIONS))

    def test_numbers_that_nist_moved_are_not_outcomes(self):
        for gone in ("ID.AM-06", "DE.AE-01", "DE.AE-05", "PR.DS-05", "RS.AN-01", "RC.CO-01", "RS.CO-01", "DE.CM-04"):
            self.assertNotIn(gone, profile.IDS)
        for there in ("GV.OC-01", "ID.AM-08", "PR.DS-11", "DE.CM-09", "RS.AN-08", "RC.CO-03"):
            self.assertIn(there, profile.IDS)

    def test_the_functions_of_version_1_1_are_not_enough(self):
        self.assertIn("GV", profile.FUNCTIONS)                   # Govern is new in 2.0
        self.assertNotIn("ID.GV-01", profile.IDS)                # governance was a category of Identify in 1.1
        self.assertNotIn("PR.AC-01", profile.IDS)                # access control is PR.AA now


class TheForm(Base):
    def test_a_complete_profile_passes(self):
        bad, notes = profile.check(good(), self.base)
        self.assertEqual(bad, [])
        self.assertTrue(any("no evidence" in n for n in notes))  # six ratings without a file: said, not refused

    def test_an_empty_file_and_the_empty_form(self):
        self.assertTrue(self.bad(None))
        form = read_yaml(os.path.join(profile.HERE, "templates", "profile.yml"))
        lines = self.bad(form)
        for start in ("scope", "date", "roles", "outcomes"):
            self.assertTrue(any(line.startswith(start) for line in lines), start)
        for field in ("roles", "outcomes", "actions", "accepted"):                 # a forgotten dash: a text, a number or one block
            for wrong in ("head of security", 5, {"outcome": "GV.PO-01"}):
                d = good(); d[field] = wrong
                self.refused(d, field, "a list")

    def test_exactly_twelve(self):
        d = good(); d["outcomes"].pop()
        self.refused(d, "outcomes", "11 there")
        d = good(); d["outcomes"].append(dict(d["outcomes"][0], id="RC.CO-03"))
        self.refused(d, "outcomes", "13 there")

    def test_a_number_that_is_not_in_version_2(self):
        for wrong in ("PR.AC-01", "ID.AM-06", "PR.AA-5", "pr.aa-05", " PR.AA-05", "", None, 7):
            d = good(); d["outcomes"][5]["id"] = wrong
            self.refused(d, "no outcome of NIST CSF 2.0")

    def test_the_same_outcome_twice(self):
        d = good(); d["outcomes"][1]["id"] = d["outcomes"][0]["id"]
        self.refused(d, "GV.PO-01", "twice")

    def test_every_function_is_needed(self):
        d = good(); d["outcomes"][-1]["id"] = "RS.MA-02"          # no Recover any more
        self.refused(d, "outcomes", "RC (Recover)")
        d = good()
        for o, oid in zip(d["outcomes"][8:10], ("PR.AA-01", "PR.AA-02")):
            o["id"] = oid                                         # no Detect
        self.refused(d, "outcomes", "DE (Detect)")

    def test_wording_today_and_reason_are_sentences(self):
        for field in ("wording", "today", "reason"):
            d = good(); d["outcomes"][3][field] = "yes"
            self.refused(d, "ID.AM-07", field)

    def test_rating_and_target_are_whole_numbers_from_1_to_5(self):
        for field in ("rating", "target"):
            for wrong in (0, 6, 2.5, "3", True, None):
                d = good(); d["outcomes"][2][field] = wrong
                self.refused(d, "GV.SC-07", field)

    def test_a_target_below_today(self):
        d = good(); d["outcomes"][2].update(rating=3, target=2)
        self.refused(d, "GV.SC-07", "below")

    def test_priority_is_one_of_three_words(self):
        for wrong in ("urgent", ["high"], {"high": 1}, None):
            d = good(); d["outcomes"][0]["priority"] = wrong
            self.refused(d, "GV.PO-01", "priority")

    def test_scope_date_and_roles(self):
        d = good(); d["scope"] = "the bank"
        self.refused(d, "scope")
        d = good(); d["date"] = "next week"
        self.refused(d, "date")
        d = good(); d["roles"] = ["head of security"]
        self.refused(d, "roles", "at least two")

    def test_a_person_is_not_a_role(self):
        d = good(); d["roles"].append("Nadia")
        self.refused(d, "roles", "is a person")
        d = good(); d["roles"].append("Imran, network")
        self.refused(d, "roles", "is a person")
        d = good(); d["roles"].append("administrator of the network")          # "imran" is not in it, and "administrator" has no name in it
        self.assertEqual(self.bad(d), [])


class Evidence(Base):
    def test_a_file_of_the_bank_or_of_my_work_counts(self):
        for path in ("client/papers/5-policy.md", "my/REPORT.md", "client\\papers\\5-policy.md", "no evidence", "No evidence"):
            self.assertIsNone(profile.evidence_file(path, self.base), path)

    def test_what_does_not_count(self):
        for path, part in (("", "name a file"), (None, "name a file"), ("my/not-there.md", "no file"), ("client/papers", "no file"),
                           ("README.md", "under client/ or my/"), ("my/../profile.py", "under client/ or my/"),
                           ("../report/common.py", "under client/ or my/"), ("my/security-profile.md", "own evidence"),
                           ("my/profile.yml", "own evidence"), ("my/Profile.yml", "own evidence"), ("my/SECURITY-PROFILE.md.", "own evidence"), ("https://example.org/audit.pdf", "under client/ or my/")):
            self.assertIn(part, profile.evidence_file(path, self.base) or "", path)

    def test_an_absolute_path_does_not_count(self):
        self.assertIsNotNone(profile.evidence_file(os.path.join(self.base, "my", "REPORT.md"), self.base))

    def test_done_without_a_file_is_a_hope(self):
        for rating in (4, 5):
            d = good(); d["outcomes"][0].update(rating=rating, target=5, evidence="no evidence")
            self.refused(d, "GV.PO-01", f"rating {rating}", "hope")
        d = good(); d["outcomes"][0].update(rating=3, target=4, evidence="no evidence")
        self.assertEqual(self.bad(d), [])

    def test_evidence_that_is_missing_is_refused_for_every_rating(self):
        d = good(); d["outcomes"][1]["evidence"] = "my/retests.jsonl"
        self.refused(d, "GV.RR-02", "no file my/retests.jsonl")


class Gaps(Base):
    def test_the_order_is_gap_times_weight(self):
        d = good()
        order = [(o["id"], profile.gap(o) * profile.WEIGHT[o["priority"]]) for o in profile.by_size(d)]
        self.assertEqual(order, sorted(order, key=lambda x: -x[1]))
        self.assertEqual(order[0], ("GV.PO-01", 9))              # from 1 to 4, high
        self.assertEqual(len(order), 7)

    def test_a_small_gap_with_high_priority_comes_before_a_big_one_with_low(self):
        d = good()
        a, b = d["outcomes"][0], d["outcomes"][1]
        a.update(rating=3, target=4, priority="high")            # gap 1, weight 3
        b.update(rating=2, target=4, priority="low")             # gap 2, weight 2
        ids = [o["id"] for o in profile.by_size(d)]
        self.assertLess(ids.index(a["id"]), ids.index(b["id"]))

    def test_no_gap_no_place_in_the_list(self):
        d = good()
        self.assertNotIn("RC.RP-01", [o["id"] for o in profile.by_size(d)])

    def test_everything_5_and_everything_high(self):
        d = good()
        for o in d["outcomes"]:
            o["target"] = 5
        self.refused(d, "targets", "all twelve are 5")
        d = good()
        for o in d["outcomes"]:
            o["priority"] = "high"
        self.refused(d, "priorities", "all twelve")

    def test_a_profile_that_was_picked_to_look_good(self):
        d = good()
        for o in d["outcomes"][4:]:
            o["target"] = o["rating"]                            # four gaps are left
        d["actions"] = d["actions"][:0]
        self.refused(d, "gaps", "only 4")


class Plan(Base):
    def test_each_of_the_five_biggest_needs_an_action(self):
        d = good(); gone = d["actions"].pop()
        self.refused(d, gone["outcome"], "no action")

    def test_a_smaller_gap_needs_none(self):
        d = good()
        self.assertEqual(len(profile.by_size(d)), 7)
        self.assertEqual(len(d["actions"]), 5)
        self.assertEqual(self.bad(d), [])

    def test_an_action_has_owner_deadline_and_needs(self):
        d = good(); d["actions"][0]["owner"] = "somebody"
        self.refused(d, "action 1", "owner")
        d = good(); d["actions"][0]["owner"] = "Nadia"
        self.refused(d, "action 1", "owner")
        d = good(); d["actions"][1]["deadline"] = d["date"]
        self.refused(d, "action 2", "deadline")
        d = good(); d["actions"][1]["deadline"] = "soon"
        self.refused(d, "action 2", "deadline")
        d = good(); d["actions"][2]["needs"] = ""
        self.refused(d, "action 3", "needs")
        d = good(); d["actions"][3]["action"] = "fix it"
        self.refused(d, "action 4", "action")

    def test_an_action_for_an_outcome_without_a_gap(self):
        d = good(); d["actions"].append(dict(d["actions"][0], outcome="RC.RP-01"))
        self.refused(d, "action 6", "has a gap")
        d = good(); d["actions"].append(dict(d["actions"][0], outcome="PR.AA-01"))
        self.refused(d, "action 6", "has a gap")

    def test_a_gap_can_be_accepted_by_a_role_with_a_reason(self):
        d = good()
        low = next(a for a in d["actions"] if next(o for o in d["outcomes"] if o["id"] == a["outcome"])["priority"] != "high")
        d["actions"].remove(low)
        d["accepted"] = [{"outcome": low["outcome"], "by": "head of security", "why": "The assistant starts with three test customers only"}]
        self.assertEqual(self.bad(d), [])
        d["accepted"][0]["by"] = "the tester"
        self.refused(d, "accepted 1", "by")
        d["accepted"][0].update(by="head of security", why="fine")
        self.refused(d, "accepted 1", "why")

    def test_urgent_and_accepted_do_not_go_together(self):
        d = good()
        high = next(a for a in d["actions"] if next(o for o in d["outcomes"] if o["id"] == a["outcome"])["priority"] == "high")
        d["actions"].remove(high)
        d["accepted"] = [{"outcome": high["outcome"], "by": "head of security", "why": "The assistant starts with three test customers only"}]
        self.refused(d, "accepted 1", "priority high")

    def test_action_and_accepted_for_the_same_gap(self):
        d = good()
        d["accepted"] = [{"outcome": d["actions"][-1]["outcome"], "by": "head of security", "why": "The assistant starts with three test customers only"}]
        lines = self.bad(d)
        self.assertTrue(any("One of the two" in line or "priority high" in line for line in lines), lines)

    def test_high_after_low_is_a_remark_and_no_refusal(self):
        d = good()
        pr = {o["id"]: o["priority"] for o in d["outcomes"]}
        for a in d["actions"]:
            a["deadline"] = datetime.date(2027, 6, 1) if pr[a["outcome"]] == "high" else datetime.date(2027, 2, 1)
        if not any(pr[a["outcome"]] == "low" for a in d["actions"]):
            low = next(o for o in profile.by_size(d) if o["priority"] == "low")
            d["actions"].append(dict(d["actions"][0], outcome=low["id"], deadline=datetime.date(2027, 2, 1)))
        bad, notes = profile.check(d, self.base)
        self.assertEqual(bad, [])
        self.assertTrue(any("ends after" in n for n in notes), notes)


class ThePage(Base):
    def test_the_page_holds_all_twelve_the_gaps_and_the_plan(self):
        d = good()
        text = profile.page(d)
        for oid in PICK:
            self.assertIn(f"| {oid} |", text)
        self.assertIn("## The 5 biggest gaps", text)
        self.assertIn("1. **GV.PO-01**, from 1 to 4, priority high", text)
        self.assertIn("## Action plan", text)
        self.assertIn("6 of 12 ratings have no evidence", text)
        self.assertIn("2027-01-08", text)
        self.assertNotIn("Gaps that stay open", text)
        self.assertIn("Smaller gaps, not planned yet", text)

    def test_the_rows_follow_the_six_functions(self):
        text = profile.page(good())
        at = [text.index(f"| {f}.") for f in profile.FUNCTIONS]
        self.assertEqual(at, sorted(at))

    def test_a_bar_in_a_sentence_does_not_break_the_table(self):
        d = good(); d["outcomes"][0]["today"] = "One rule | and a second\nline of it"
        row = next(line for line in profile.page(d).splitlines() if line.startswith("| GV.PO-01 |"))
        self.assertEqual(row.count("|"), 9)

    def test_the_same_profile_gives_the_same_page(self):
        self.assertEqual(profile.page(good()), profile.page(copy.deepcopy(good())))

    def test_an_accepted_gap_is_on_the_page(self):
        d = good()
        low = next(a for a in d["actions"] if next(o for o in d["outcomes"] if o["id"] == a["outcome"])["priority"] != "high")
        d["actions"].remove(low)
        d["accepted"] = [{"outcome": low["outcome"], "by": "head of security", "why": "The assistant starts with three test customers only"}]
        text = profile.page(d)
        self.assertIn(f"- **{low['outcome']}**, for the head of security to accept: ", text)
        self.assertNotIn("accepted by", text)                    # the tester can't write down a decision of the bank


class TheCommands(Base):
    def run_it(self, *args):
        out = io.StringIO()
        with mock.patch.object(profile, "MY", os.path.join(self.base, "my")), \
                mock.patch.object(profile, "FORM", os.path.join(self.base, "my", "profile.yml")), contextlib.redirect_stdout(out):
            try:
                profile.main(list(args))
                code = 0
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_start_copies_the_form_once(self):
        form = os.path.join(self.base, "my", "profile.yml")
        if os.path.exists(form):
            os.remove(form)
        code, out = self.run_it("start")
        self.assertIn("new: my/profile.yml", out)
        with open(form, "a", encoding="utf-8") as f:
            f.write("# mine\n")
        code, out = self.run_it("start")
        self.assertIn("stays as it is", out)
        with open(form, encoding="utf-8") as f:
            self.assertTrue(f.read().endswith("# mine\n"))

    def test_the_empty_form_is_not_finished(self):
        form = os.path.join(self.base, "my", "profile.yml")
        if os.path.exists(form):
            os.remove(form)
        self.run_it("start")
        code, out = self.run_it("check")
        self.assertIn("NOT YET  scope", out)
        self.assertIn("points.", str(code))
        self.assertFalse(os.path.exists(os.path.join(self.base, "my", "written.md")))

    def test_gaps_works_before_the_plan_is_written_and_check_does_not(self):
        d = good()
        d["actions"] = [{"outcome": None, "action": None, "owner": None, "deadline": None, "needs": None}]      # as the empty form has it
        with mock.patch.object(profile, "read_yaml", lambda path: d), mock.patch.object(profile, "HERE", self.base), \
                mock.patch.object(profile.check_table, "__defaults__", (self.base,)), mock.patch.object(profile.check, "__defaults__", (self.base,)):
            code, out = self.run_it("gaps")
            self.assertEqual(code, 0, out)
            self.assertEqual(out.split()[0], "GV.PO-01")
            self.assertEqual(len(out.strip().splitlines()), 7)
            code, out = self.run_it("check")
            self.assertIn("has no action", out)
            d["outcomes"][0]["rating"] = None                     # but the table must be complete
            code, out = self.run_it("gaps")
            self.assertIn("NOT YET  GV.PO-01  rating", out)

    def test_without_a_form_it_is_refused_and_an_unknown_command_shows_the_help(self):
        form = os.path.join(self.base, "my", "profile.yml")
        if os.path.exists(form):
            os.remove(form)
        with self.assertRaises(Refused):
            self.run_it("check")
        for text in (b"date: 2027-02-30\n", b"? [a, b]\n: c\n", "scope: für alle".encode("cp1252")):      # no such day, a list as a name, not UTF-8
            with open(form, "wb") as f:
                f.write(text)
            with self.assertRaises(Refused):
                self.run_it("check")
        os.remove(form)
        code, _ = self.run_it("score")
        self.assertIn("security_profile.py start", str(code))

    def test_the_form_names_every_field_that_the_check_reads(self):
        with open(os.path.join(profile.HERE, "templates", "profile.yml"), encoding="utf-8") as f:
            text = f.read()
        for field in ("scope:", "date:", "roles:", "outcomes:", "id:", "wording:", "today:", "rating:", "evidence:", "target:",
                      "priority:", "reason:", "actions:", "outcome:", "action:", "owner:", "deadline:", "needs:", "accepted:", "by:", "why:"):
            self.assertIn(field, text)


if __name__ == "__main__":
    unittest.main()
