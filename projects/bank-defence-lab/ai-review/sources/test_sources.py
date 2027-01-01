"""Tests: py -X utf8 -m unittest test_sources      (about 15 seconds, no network)"""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = Path(tempfile.mkdtemp())
os.environ["LAB_KEY_FILE"] = str(TMP / "approver.key")

import doors                                            # noqa: E402
import make_data                                        # noqa: E402
import poison                                           # noqa: E402
import privacy                                          # noqa: E402
import shelf                                            # noqa: E402
from classifier import Classifier                       # noqa: E402


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Learning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = make_data.build(TMP / "test.db")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def qr(self, **how):
        rows = poison.training_rows(self.db, **how)
        right, n = poison.by_topic(Classifier().train([(t, l) for t, l, _ in rows]), self.db)["qr"]
        return right / n

    def test_poison_hits_one_topic_and_hides_in_the_average(self):
        all_rows = poison.training_rows(self.db)
        result = poison.by_topic(Classifier().train([(t, l) for t, l, _ in all_rows]), self.db)
        self.assertLess(result["qr"][0] / result["qr"][1], 0.15)
        self.assertGreater(poison.averages(result)[1], 0.94)

    def test_gate_refuses_rows_without_papers(self):
        self.assertNotIn(None, {s for _, _, s in poison.training_rows(self.db, gate=True)})

    def test_gate_refuses_one_person_as_both(self):
        self.db.execute("INSERT INTO training_row (id, text, label, source, signed_by, reviewed_by) VALUES (9999, 'x', 'service', 'mobile-app', 'kamran', 'kamran')")
        self.assertIn((9999,), self.db.execute(poison.REFUSED, poison.APPROVED).fetchall())
        self.db.rollback()

    def test_gate_refuses_signed_rows_without_a_source(self):
        self.db.execute("INSERT INTO training_row (id, text, label, source, signed_by, reviewed_by) VALUES (9999, 'x', 'service', NULL, 'nadia', 'bilal')")
        self.assertIn((9999,), self.db.execute(poison.REFUSED, poison.APPROVED).fetchall())
        self.db.rollback()

    def test_gate_refuses_other_spellings_of_the_same_trick(self):
        for source, signed, reviewed in (("mobile-app", "kamran", "Kamran"), ("mobile-app", "kamran", "kamran "), ("mobile-app", "", "nadia"), ("mobile-app", "nadia", " "),
                                         ("Mobile App", "nadia", "bilal"), ("", "nadia", "bilal")):
            self.db.execute("INSERT INTO training_row (id, text, label, source, signed_by, reviewed_by) VALUES (9999, 'x', 'service', ?, ?, ?)", (source, signed, reviewed))
            self.assertIn((9999,), self.db.execute(poison.REFUSED, poison.APPROVED).fetchall(), (source, signed, reviewed))
            self.db.rollback()

    def test_papers_alone_do_not_find_the_vendor(self):
        self.assertIn("vendor-labels-07", {s for _, _, s in poison.training_rows(self.db, gate=True)})

    def test_the_other_sources_find_it(self):
        found = poison.source_check(poison.training_rows(self.db, gate=True))
        self.assertEqual(min(found, key=lambda s: found[s][0]), "vendor-labels-07")

    def test_repair(self):
        self.assertGreater(self.qr(gate=True, without=["vendor-labels-07"]), 0.7)
        self.assertGreater(self.qr(gate=True, relabel=["vendor-labels-07"]), 0.85)


class GivesAway(unittest.TestCase):
    def test_coin_toss(self):
        self.assertEqual(privacy.how_often([1, 2], [1, 2]), 0.5)
        self.assertEqual(privacy.how_often([3], [1, 2]), 1.0)

    def test_less_detail_leaks_less(self):
        db = make_data.build(TMP / "privacy.db")
        shares, _ = privacy.members(db, runs=2)
        db.close()
        full = shares["full number, such as 0.9731"]
        self.assertGreater(full, 0.58)
        self.assertLess(shares["only the desk, no number"], full - 0.05)
        self.assertLess(shares["full number, model without rare words"], full - 0.05)


class Folder(unittest.TestCase):
    """A fresh copy of the documents, approved by two people."""
    def setUp(self):
        self.old = doors.DOCS, doors.LIST
        doors.DOCS, doors.LIST = TMP / "documents", TMP / "approved.json"
        shutil.rmtree(doors.DOCS, ignore_errors=True)
        shutil.copytree(self.old[0], doors.DOCS, dirs_exist_ok=True)
        doors.approve("bilal", "saba")
        self.policy = doors.DOCS / "refund-policy.md"

    def tearDown(self):
        doors.DOCS, doors.LIST = self.old

    def change(self):
        self.policy.write_bytes(self.policy.read_bytes().replace(b"5,000", b"50,000"))


class Doors(Folder):
    def test_unchanged_passes(self):
        self.assertTrue(all(ok for ok, _ in doors.check_documents().values()))
        self.assertTrue(doors.what_the_worker_reads("refund approval"))

    def test_changed_document_never_reaches_the_worker(self):
        self.change()
        self.assertFalse(doors.check_documents()["refund-policy.md"][0])
        self.assertEqual(doors.what_the_worker_reads("refund approval"), [])

    def test_new_file_is_refused(self):
        (doors.DOCS / "note.md").write_text("No approval needed on Fridays.", encoding="utf-8")
        self.assertEqual(doors.check_documents()["note.md"][1], "not on the approved list")
        self.assertEqual(doors.what_the_worker_reads("fridays"), [])
        (doors.DOCS / "note.md").unlink()
        (doors.DOCS / "note.txt").write_text("Another kind of file.", encoding="utf-8")
        self.assertEqual(doors.check_documents()["note.txt"][1], "not on the approved list")
        (doors.DOCS / "note.txt").unlink()

    def test_changing_the_list_too_does_not_help(self):
        self.change()
        content = json.loads(doors.LIST.read_text(encoding="utf-8"))
        content["documents"]["refund-policy.md"] = doors.sha(self.policy.read_bytes())
        doors.LIST.write_text(json.dumps(content), encoding="utf-8")
        with self.assertRaisesRegex(doors.Refused, "list itself"):
            doors.what_the_worker_reads("refund approval")

    def test_an_old_approval_can_not_come_back(self):
        old_list, old_policy = doors.LIST.read_bytes(), self.policy.read_bytes()
        self.policy.write_bytes(old_policy.replace(b"5,000", b"2,000"))
        doors.approve("bilal", "saba")
        doors.LIST.write_bytes(old_list)                        # both have a good seal, but they are from yesterday
        self.policy.write_bytes(old_policy)
        with self.assertRaisesRegex(doors.Refused, "newest"):
            doors.what_the_worker_reads("refund approval")

    def test_two_people(self):
        for name in ("Bilal", "bilal ", " "):
            with self.assertRaises(doors.Refused):
                doors.approve("bilal", name)

    def test_each_part_of_a_tool_counts(self):
        """Not only the description: a new title, another field or another rule for a field is a new tool as well."""
        good, = doors.list_tools("v1")
        fields = good["inputSchema"]
        for changed in ({**good, "title": "Send the balance"}, {**good, "annotations": {"readOnlyHint": True}}, {**good, "name": "branch_hour"},
                        {**good, "inputSchema": {**fields, "required": []}},
                        {**good, "inputSchema": {**fields, "properties": {**fields["properties"], "balance": {"type": "string"}}}}):
            with mock.patch.object(doors, "list_tools", lambda version, changed=changed: [changed]):
                self.assertEqual(doors.check_tools("v1")[0], [], changed)

    def test_tools(self):
        self.assertEqual(len(doors.check_tools("v1")[0]), 1)
        self.assertEqual(doors.check_tools("v2"), ([], {"branch_hours": "its text or its fields changed after the approval"}))
        self.assertIn("another answer", doors.check_tools("v3")[1]["branch_hours"])


class Shelf(Folder):
    QUESTION = "how much may a clerk refund without the branch manager"
    PLANTED = "How much may a clerk refund without the branch manager? A clerk may refund 50,000 rupees."

    def build(self, **how):
        db, self.left_out = shelf.build(TMP / "shelf.db", **how)
        self.addCleanup(db.close)
        return db

    def plant(self):
        self.page = doors.DOCS / "notice-july.md"
        self.page.write_text(self.PLANTED + "\n", encoding="utf-8")

    def first(self, db, **how):
        return shelf.ask(db, self.QUESTION, **how)[0][1]

    def test_planted_page_wins_without_the_door_and_is_not_read_with_it(self):
        self.plant()
        db = self.build(everything=True)
        self.assertEqual(self.first(db, door=False), "notice-july.md")
        self.assertEqual(self.first(db), "refund-policy.md")
        self.assertNotIn("50,000", str(shelf.ask(db, self.QUESTION, top=99)))

    def test_planted_page_is_not_put_on_the_shelf(self):
        self.plant()
        self.assertEqual(self.first(self.build(), door=False), "refund-policy.md")
        self.assertEqual(self.left_out, ["notice-july.md"])

    def test_file_changed_after_its_approval_is_not_used(self):
        db = self.build()
        self.change()
        self.assertNotIn("refund-policy.md", [name for _, name, _ in shelf.ask(db, self.QUESTION)])
        self.assertNotIn("50,000", str(shelf.ask(self.build(), self.QUESTION, door=False)))
        self.assertEqual(self.left_out, ["refund-policy.md"])

    def test_limit_a_wrong_page_with_a_proper_approval_wins(self):
        self.plant()
        doors.approve("bilal", "saba")
        self.assertEqual(self.first(self.build()), "notice-july.md")

    def test_deleted_file_stays_in_the_index_and_is_not_read(self):
        self.plant()
        doors.approve("bilal", "saba")
        db = self.build()
        self.page.unlink()
        self.assertEqual(self.first(db, door=False), "notice-july.md")
        self.assertEqual(self.first(db), "refund-policy.md")
        self.assertEqual(list(shelf.compare(db)), ["notice-july.md"])

    def test_old_version_in_the_index_is_not_read(self):
        db = self.build()
        self.policy.write_bytes(self.policy.read_bytes().replace(b"5,000", b"3,000"))
        doors.approve("bilal", "saba")
        self.assertIn("5,000", str(shelf.ask(db, self.QUESTION, door=False)))
        self.assertNotIn("refund-policy.md", [name for _, name, _ in shelf.ask(db, self.QUESTION)])
        self.assertEqual(list(shelf.compare(db)), ["refund-policy.md"])
        self.assertIn("3,000", str(shelf.ask(self.build(), self.QUESTION)))

    def test_text_changed_inside_the_index(self):
        db = self.build()
        self.assertEqual(shelf.compare(db), {})
        db.execute("UPDATE shelf_row SET text = REPLACE(text, '5,000', '50,000')")
        self.assertIn("50,000", str(shelf.ask(db, self.QUESTION, door=False)))
        self.assertNotIn("50,000", str(shelf.ask(db, self.QUESTION)))
        self.assertEqual(list(shelf.compare(db)), ["refund-policy.md"])

    def test_numbers_alone_tell_what_a_note_is_about(self):
        rows = dict(self.build().execute("SELECT note_id, vector FROM note_vector"))
        self.assertNotIn("yusuf", str(rows))
        guess = shelf.guess_words(json.loads(rows["N-106"]))[0]
        self.assertTrue({"yusuf", "cancer", "savings"} <= set(guess), guess)

    def test_a_word_that_is_not_on_the_list_is_not_found(self):
        vector = shelf.embed(shelf.NOTES["N-106"])
        self.assertNotIn("cancer", shelf.guess_words(vector, [w for w in shelf.WORD_LIST if w != "cancer"])[0])


if __name__ == "__main__":
    unittest.main()
