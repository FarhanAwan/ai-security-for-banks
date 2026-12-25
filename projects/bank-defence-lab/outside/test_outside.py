"""Tests of lesson 11, without a network: py -X utf8 -m unittest test_outside -v"""
import json
import struct
import tempfile
import unittest
from pathlib import Path

import cloud_door
import find_keys
import mailcheck
import parts
import planted_repo
import records

HERE = Path(__file__).resolve().parent


def answer(name, texts, code=0):
    """A DNS answer. Each text is a list of strings, as on the wire."""
    data = struct.pack(">HHHHHH", 0x1234, 0x8180 | code, 1, len(texts), 0, 0) + records.build_question(name)[12:]
    for strings in texts:
        body = b"".join(bytes([len(s)]) + s.encode() for s in strings)
        data += b"\xc0\x0c" + struct.pack(">HHIH", 16, 1, 300, len(body)) + body
    return data


class Records(unittest.TestCase):
    def test_question_asks_for_text(self):
        self.assertEqual(records.build_question("a.example")[-4:], b"\x00\x10\x00\x01")

    def test_two_strings_are_one_record(self):
        got = records.read_texts(answer("a.example", [["v=spf1 ip4:192.0.2.1 inc", "lude:b.example -all"]]))
        self.assertEqual(got, ["v=spf1 ip4:192.0.2.1 include:b.example -all"])

    def test_unknown_name_has_no_records(self):
        self.assertEqual(records.read_texts(answer("a.example", [], code=3)), [])

    def test_two_spf_records_are_an_error(self):
        self.assertIn("2 SPF records", records.read_spf(["v=spf1 -all", "v=spf1 mx -all"])["problem"])

    def test_plus_all_is_seen(self):
        self.assertEqual(records.read_spf(["v=spf1 all"])["all"], "+")

    def test_other_texts_are_ignored(self):
        self.assertEqual(records.read_spf(["site-check=abc", "v=spf10 -all", "v=spf1 -all"])["all"], "-")

    def test_unknown_wish(self):
        self.assertIn("p=stop", records.read_dmarc(["v=DMARC1; p=stop"])["problem"])
        with_reports = records.read_dmarc(["v=DMARC1; p=stop; rua=mailto:a@sitarabank.example"])
        self.assertEqual((with_reports["p"], "p=stop" in with_reports["warning"]), ("none", True))


    def test_odd_but_legal_records(self):
        self.assertEqual(records.read_spf(["V=SPF1 IP4:192.0.2.1 -ALL"])["all"], "-")
        self.assertEqual(records.read_spf(["v=spf1 redirect=b.example -all"])["lookups"], 0)       # "all" wins, nobody follows redirect=
        self.assertEqual(records.read_dmarc(["V = DMARC1 ; P=Reject"])["p"], "reject")
        self.assertIn("no DMARC record", records.read_dmarc(["v=dmarc1; p=reject"])["problem"])     # here capital letters count
        self.assertFalse(records.read_dmarc(["v=DMARC1; p=none; rua=dmarc@sitarabank.example"])["reports"])
        self.assertIn("missing", records.read_dmarc(["v=DMARC1; rua=mailto:a@sitarabank.example"])["warning"])


class Mail(unittest.TestCase):
    def setUp(self):
        self.zone = records.read_zone(HERE / "data" / "others.zone")
        self.zone.update(records.read_zone(HERE / "solutions" / "sitarabank.zone"))
        self.mails = {m["id"]: m for m in json.loads((HERE / "data" / "mails.json").read_text(encoding="utf-8"))}

    def test_our_records(self):
        got = {i: mailcheck.decide(self.zone, m)["dmarc"] for i, m in self.mails.items()}
        self.assertEqual(got, {1: "pass", 2: "pass", 3: "fail", 4: "pass", 5: "pass", 6: "fail", 7: "fail", 8: "pass"})

    def test_spf_alone_is_fooled_and_dmarc_is_not(self):
        r = mailcheck.decide(self.zone, self.mails[6])
        self.assertEqual((r["spf"], r["spf_fits"], r["dmarc"]), ("pass", False, "fail"))

    def test_strict_wants_the_same_name(self):
        m = dict(self.mails[5], **{"from": "sitarabank.example"})
        self.assertEqual(mailcheck.decide(self.zone, m)["dmarc"], "pass")
        self.zone["_dmarc.sitarabank.example"] = ["v=DMARC1; p=none; adkim=s; aspf=s"]
        self.assertEqual(mailcheck.decide(self.zone, m)["dmarc"], "fail")

    def test_more_than_ten_questions(self):
        for i in range(12):
            self.zone[f"s{i}.example"] = [f"v=spf1 include:s{i + 1}.example -all"]
        self.zone["s12.example"] = ["v=spf1 ip4:192.0.2.0/24 -all"]
        self.assertEqual(mailcheck.spf(self.zone, "192.0.2.1", "s0.example"), "permerror")
        self.assertEqual(mailcheck.spf(self.zone, "192.0.2.1", "s2.example"), "pass")


    def test_redirect_and_ip6(self):
        self.zone["a.example"], self.zone["b.example"] = ["v=spf1 redirect=b.example"], ["v=spf1 ip6:2001:db8::/32 ip4:192.0.2.1 -all"]
        self.assertEqual([mailcheck.spf(self.zone, ip, "a.example") for ip in ("192.0.2.1", "2001:db8::5", "192.0.2.2")], ["pass", "pass", "fail"])

    def test_part_of_a_name_and_test_mode(self):
        mail = {"from": "s.sitarabank.example", "envelope": "stranger.example", "ip": "198.51.100.200", "signed_by": None}
        self.zone["_dmarc.sitarabank.example"] = ["v=DMARC1; p=reject; sp=quarantine; t=y"]
        self.assertIn("deliver", mailcheck.decide(self.zone, mail)["then"])                          # sp, one step softer
        self.zone["_dmarc.s.sitarabank.example"] = ["v=DMARC1; p=reject; sp=none"]                   # its own record: p counts, not sp
        self.assertIn("refuse", mailcheck.decide(self.zone, mail)["then"])


class Keys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.folder = planted_repo.PLACE, tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        planted_repo.PLACE = Path(cls.folder.name) / "repo"

    @classmethod
    def tearDownClass(cls):
        planted_repo.PLACE = cls.old
        cls.folder.cleanup()

    def count(self, files):
        return sum(ok for _, text in find_keys.texts(planted_repo.PLACE, list(files)) for *_, ok, _ in find_keys.search(text))

    def test_deleted_is_not_gone(self):
        repo = planted_repo.PLACE
        planted_repo.make()
        self.assertEqual(self.count(find_keys.today(repo)), 0)
        self.assertEqual(self.count(find_keys.history(repo)), 2)
        planted_repo.clean()
        self.assertEqual(self.count(find_keys.history(repo)), 0)
        self.assertEqual(self.count(find_keys.everything(repo)), 2)

    def test_utf16_binary_and_message(self):
        planted_repo.make()
        repo, line = planted_repo.PLACE, f'KEY = "{planted_repo.TEST_KEY}"\n'
        (repo / "a.txt").write_text(line, encoding="utf-16")
        (repo / "b.bin").write_bytes(b"\0\1" + line.encode())
        planted_repo.commit("use " + planted_repo.NIGHT_KEY, "2026-10-14T09:00:00")
        self.assertEqual(self.count(find_keys.today(repo)), 2)
        self.assertEqual(sum(ok for _, text in find_keys.messages(repo) for *_, ok, _ in find_keys.search(text)), 1)

    def test_foreign_folder_is_not_touched(self):
        with tempfile.TemporaryDirectory() as d:
            old, planted_repo.PLACE = planted_repo.PLACE, Path(d)
            try:
                with self.assertRaises(SystemExit):
                    planted_repo.make()
                self.assertTrue(Path(d).exists())
            finally:
                planted_repo.PLACE = old

    def test_report_never_shows_a_key(self):
        shown = [k for _, _, k, *_ in find_keys.search(f'CLOUD_KEY = "{planted_repo.NIGHT_KEY}"')]
        self.assertEqual(shown, ["kcl_7Qm2...Q6"])

    def test_example_key_is_no_alarm(self):
        self.assertFalse(any(ok for *_, ok, _ in find_keys.search(planted_repo.TESTS)))


class Cloud(unittest.TestCase):
    def setUp(self):
        self.old = cloud_door.FILE
        self.folder = tempfile.TemporaryDirectory()
        cloud_door.FILE = Path(self.folder.name) / "cloud.json"
        cloud_door.reset()
        self.cloud = cloud_door.load()

    def tearDown(self):
        cloud_door.FILE = self.old
        self.folder.cleanup()

    def may(self, card, *what, now=1000):
        return cloud_door.may(self.cloud, card, *what, now)

    def test_old_key_stops_only_after_rotation(self):
        self.assertIsNone(self.may(planted_repo.NIGHT_KEY, "read", "customers/list.csv"))
        new = cloud_door.rotate(self.cloud, "night-export")
        self.assertIn("switched off", str(self.may(planted_repo.NIGHT_KEY, "read", "customers/list.csv")))
        self.assertIsNone(self.may(new, "write", "statements/1.csv"))
        self.assertIn("no right", self.may(new, "read", "statements/1.csv"))
        self.assertIn("no right", self.may(new, "write", "statements/../customers/list.csv"))

    def test_token_ends_and_can_not_be_changed(self):
        new = cloud_door.rotate(self.cloud, "night-export")
        token = cloud_door.make_token(self.cloud, new, 1000)
        self.assertIsNone(self.may(token, "write", "statements/1.csv", now=1000 + 899))
        self.assertIn("too old", self.may(token, "write", "statements/1.csv", now=1000 + 900))
        self.assertIn("seal", self.may("kct_A" + token[5:], "write", "statements/1.csv"))
        self.assertIn("seal", self.may("kct_abc", "write", "statements/1.csv"))

    def test_key_is_not_stored(self):
        self.assertNotIn(planted_repo.NIGHT_KEY, cloud_door.FILE.read_text())


class Parts(unittest.TestCase):
    def test_names(self):
        self.assertEqual(parts.plain("Typing_Extensions"), "typing-extensions")

    def test_list_and_way(self):
        found = {"a": {"name": "a", "version": "1", "licence": "MIT", "by": {"you"}, "needs": {"b"}},
                 "b": {"name": "b", "version": "2", "licence": "MIT", "by": {"a"}, "needs": set()}}
        self.assertEqual(parts.way_to(found, "b"), ["you", "a", "b"])
        self.assertEqual(parts.sbom(found)["dependencies"][1], {"ref": "pkg:pypi/a@1", "dependsOn": ["pkg:pypi/b@2"]})


if __name__ == "__main__":
    unittest.main()
