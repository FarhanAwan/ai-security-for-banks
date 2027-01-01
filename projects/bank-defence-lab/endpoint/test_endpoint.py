"""Tests of lesson 31. Windows only, no network, no database server.    py -X utf8 -m unittest test_endpoint"""
import contextlib
import io
import json
import re
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
import unittest.mock
from datetime import datetime
from pathlib import Path

import allow
import disk
import fleet
import xts


disk.ROUNDS = 1_000                                  # the lab takes 100,000 rounds to make guessing slow. The tests need not wait for that


class Folder(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.dir = Path(box.name)


class Sectors(unittest.TestCase):
    KEY = bytes(range(32))

    def test_known_answer(self):                       # compared with the library "cryptography" on 1 January 2027
        self.assertEqual(xts.crypt(bytes(512), self.KEY, True)[:16].hex(), "f071a2b402c105ea37024133e24d6ef6")

    def test_there_and_back(self):
        data = bytes(range(256)) * 8
        self.assertEqual(xts.crypt(xts.crypt(data, self.KEY, True), self.KEY, False), data)

    def test_same_content_looks_different_in_each_sector(self):
        locked = xts.crypt(bytes(512 * 50), self.KEY, True)
        self.assertEqual(len({locked[i:i + 512] for i in range(0, len(locked), 512)}), 50)

    def test_one_sector_opens_alone(self):
        data = bytes(512 * 7) + b"x" * 512
        self.assertEqual(xts.crypt(xts.crypt(data, self.KEY, True)[-512:], self.KEY, False, first=7), b"x" * 512)

    def test_a_changed_byte_is_not_noticed(self):      # this is where disk encryption stops: it hides, it does not seal
        locked = bytearray(xts.crypt(bytes(512), self.KEY, True))
        locked[100] ^= 1
        opened = xts.crypt(bytes(locked), self.KEY, False)
        self.assertEqual(opened[:96] + opened[112:], bytes(496))
        self.assertNotEqual(opened[96:112], bytes(16))


class Disk(Folder):
    def setUp(self):
        super().setUp()
        self.laptop = disk.Laptop(self.dir / "laptop")
        self.laptop.new()

    def test_plain_disk_gives_everything(self):
        files, seen, _ = disk.thief(self.laptop)
        self.assertEqual((seen, "bank/customers.csv" in files), (20, True))

    def test_encrypted_disk_gives_nothing(self):
        self.laptop.encrypt()
        self.assertEqual(disk.thief(self.laptop)[:2], (None, 0))

    def test_nothing_on_the_disk_gives_the_key_away(self):
        password = self.laptop.encrypt("481516")
        key, on_disk = self.laptop.key_from_chip("481516"), self.laptop.slots.read_text()
        for secret in (key.hex(), disk.secret_from(password).hex(), password, "481516", json.loads(self.laptop.chip.read_text())["secret"]):
            self.assertNotIn(secret, on_disk)

    def test_the_owner_still_works(self):
        before = self.laptop.read()
        self.laptop.encrypt()
        self.assertEqual(self.laptop.read(self.laptop.key_from_chip()), before)

    def test_encrypting_twice_is_refused(self):        # it would lock the noise and throw the first key away
        self.laptop.encrypt()
        with self.assertRaises(disk.Locked):
            self.laptop.encrypt()

    def test_suspended_is_open_and_resumed_is_not(self):
        self.laptop.encrypt()
        self.laptop.suspend(self.laptop.key_from_chip())
        self.assertEqual(disk.thief(self.laptop)[1], 20)
        self.laptop.resume()
        self.assertEqual(disk.thief(self.laptop)[1], 0)

    def test_program_gets_onto_a_plain_disk_only(self):
        self.assertTrue(disk.plant(self.laptop))
        self.assertIn("bank/dispense.cmd", self.laptop.read())
        self.laptop.new()
        self.laptop.encrypt()
        self.assertFalse(disk.plant(self.laptop))
        self.assertNotIn("bank/dispense.cmd", self.laptop.read(self.laptop.key_from_chip()))

    def test_program_gets_onto_a_suspended_disk(self):  # the key lies open: whoever can read can write too
        self.laptop.encrypt()
        self.laptop.suspend(self.laptop.key_from_chip())
        self.assertTrue(disk.plant(self.laptop))
        self.laptop.resume()
        self.assertIn("bank/dispense.cmd", self.laptop.read(self.laptop.key_from_chip()))

    def test_a_forgotten_pin_does_not_become_no_pin(self):
        for pin in ("", "12", "abcd"):
            with self.assertRaises(disk.Locked):
                self.laptop.encrypt(pin)
        with unittest.mock.patch.object(disk.Laptop.__init__, "__defaults__", (self.laptop.folder,)):
            with self.assertRaises(disk.Locked):
                disk.main(["encrypt", "--pin"])        # the value was forgotten
        self.assertFalse(self.laptop.encrypted)

    def test_another_computer_has_no_fitting_chip(self):
        self.laptop.encrypt()
        other = disk.Laptop(self.dir / "other")
        other.new()
        other.encrypt()
        self.laptop.chip.write_text(other.chip.read_text())
        with self.assertRaises(disk.Locked):
            self.laptop.key_from_chip()

    def test_five_wrong_pins_and_the_chip_is_silent(self):
        password = self.laptop.encrypt("481516")
        for _ in range(5):
            with self.assertRaisesRegex(disk.Locked, "wrong PIN"):
                self.laptop.key_from_chip("000000")
        with self.assertRaisesRegex(disk.Locked, "refuses"):
            self.laptop.key_from_chip("481516")
        self.assertIn("bank/teller.cmd", self.laptop.read(disk.open_key(self.laptop._slots()["recovery"], disk.secret_from(password))))

    def test_states_table(self):
        found = {name: (d, w) for name, d, w in disk.states(self.dir / "states")}
        self.assertEqual([n for n, (d, _) in found.items() if d == "READS ALL"], ["not encrypted, switched off", "encrypted, but suspended"])
        self.assertIn("in memory", found["encrypted with PIN, asleep"][1])
        self.assertIn("stopped", found["encrypted with PIN, switched off"][1])


class RecoveryPassword(unittest.TestCase):
    PASSWORD = disk.password_from(bytes(range(16)))

    def test_form_and_way_back(self):
        self.assertRegex(self.PASSWORD, r"^(\d{6}-){7}\d{6}$")
        self.assertEqual(disk.secret_from(self.PASSWORD), bytes(range(16)))

    def test_every_wrong_digit_and_every_swap_is_noticed(self):
        for i, c in enumerate(self.PASSWORD):
            if c == "-": continue
            for other in "0123456789".replace(c, ""):
                with self.assertRaisesRegex(disk.Locked, f"group {i // 7 + 1} "):
                    disk.secret_from(self.PASSWORD[:i] + other + self.PASSWORD[i + 1:])
            after = self.PASSWORD[i + 1:i + 2]
            if after not in ("", "-", c):
                with self.assertRaises(disk.Locked):
                    disk.secret_from(self.PASSWORD[:i] + after + c + self.PASSWORD[i + 2:])

    def test_too_large_group_is_refused(self):         # 720896 = 11 x 65536, one more than 16 bits hold
        with self.assertRaises(disk.Locked):
            disk.secret_from("-".join(["720896"] * 8))


class ApprovedPrograms(Folder):
    def test_real_recording(self):
        starts = allow.real_starts()
        self.assertEqual(len(starts), 24)
        for rules in (allow.BY_FOLDER, allow.BY_SIGNER):
            self.assertEqual([s["path"] for s in starts if not allow.verdict(rules, s)], ["C:\\Users\\pgustavo\\Downloads\\PurpleSharp.exe"])

    def test_moved_tool_passes_the_folder_but_not_the_signer(self):
        tool = next(s for s in allow.real_starts(moved=True) if "PurpleSharp" in s["path"])
        self.assertTrue(allow.verdict(allow.BY_FOLDER, tool))
        self.assertFalse(allow.verdict(allow.BY_SIGNER, tool))

    def test_the_list_lets_the_attackers_powershell_through(self):
        shells = [s for s in allow.real_starts() if s["path"].endswith("powershell.exe")]
        self.assertEqual((len(shells), {s["user"] for s in shells}), (3, {"pgustavo"}))
        self.assertTrue(all(allow.verdict(allow.BY_SIGNER, s) for s in shells))

    def test_what_nobody_thought_of_is_refused(self):
        start = allow.real_starts()[1]
        self.assertIsNone(allow.verdict([], start))
        self.assertIsNone(allow.verdict(allow.BY_SIGNER, {**start, "signature": "Expired"}))
        self.assertIsNone(allow.verdict(allow.BY_FOLDER, {**start, "path": "C:\\Windows\\..\\Users\\x\\tool.exe"}))
        self.assertIsNone(allow.verdict(allow.BY_FOLDER, {**start, "path": "C:\\WindowsTools\\tool.exe"}))
        with self.assertRaises(ValueError):
            allow.verdict([("sginer", "Microsoft Windows", "a typing mistake")], start)

    def test_a_careless_line_does_not_open_a_door(self):
        start = {**allow.real_starts()[1], "path": "C:\\WindowsTools\\tool.exe", "sha256": ""}
        self.assertIsNone(allow.verdict([("folder", "C:\\Windows", "the last backslash was forgotten")], start))
        for kind in ("folder", "hash"):
            with self.assertRaises(ValueError):
                allow.verdict([(kind, "", "an empty line")], start)

    def test_name_and_folder_lie_the_hash_does_not(self):
        seen = {name: checks for name, *checks, _ in allow.files(self.dir)}
        self.assertEqual(seen, {"bank/teller.cmd": [True, True, True], "downloads/teller.cmd": [True, False, False],
                                "bank/updates/helper.cmd": [False, True, False], "bank/new/teller.cmd": [True, True, False]})

    def test_a_short_watch_stops_the_salaries(self):
        self.assertIn(("salary-run", "9"), allow.watch(14)[1])
        self.assertIn(("month-end", "3"), allow.watch(30)[1])
        self.assertEqual(allow.watch(31)[1], {})
        self.assertIn(("free-pdf-tool", "1.0"), allow.watch(31)[0])      # and the long one approves what nobody wanted


class Fleet(Folder):
    AT = datetime(2027, 1, 14, 18, 40)

    @classmethod
    def setUpClass(cls):
        box = tempfile.TemporaryDirectory()
        cls.addClassCleanup(box.cleanup)
        cls.ready = Path(box.name) / "fleet.db"
        fleet.make(cls.ready).close()

    def setUp(self):
        super().setUp()
        shutil.copy(self.ready, self.dir / "fleet.db")             # each test gets its own copy
        self.db = fleet.connect(self.dir / "fleet.db")
        self.addCleanup(self.db.close)

    def why(self, laptop, at=None):
        return next(why for row, why in fleet.look(self.db, at or self.AT) if row[0] == laptop)

    def page(self, laptop, at=None):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            fleet.lost(self.db, laptop, at or self.AT)
        return out.getvalue()

    def command(self, *args):
        """Runs fleet.py as it is typed, against the copy. Returns everything it says."""
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out), \
             unittest.mock.patch.object(fleet, "DB", self.dir / "fleet.db"), unittest.mock.patch.object(fleet, "connect", lambda: self.db), \
             unittest.mock.patch("sys.argv", ["fleet.py", *args]):
            try:
                fleet.main()
            except SystemExit as e:
                print(e)
        return out.getvalue()

    def test_every_laptop_is_in_the_honest_sum(self):
        rows = fleet.look(self.db)
        self.assertEqual((len(rows), sum(not why for _, why in rows)), (420, 405))

    def test_each_trap_has_its_reason(self):
        reasons = [re.sub(r"\d+", "N", r) for _, why in fleet.look(self.db) for r in why]
        self.assertEqual({r: reasons.count(r) for r in set(reasons)}, {"no report before this moment": 4, "last report is N days old": 5,
                         "only N% of the disk is encrypted": 2, "protection was suspended: the key lay open on the disk": 4})

    def test_proven_and_not_proven(self):
        self.assertEqual(self.why("LT-0147"), [])
        self.assertIn("suspended", self.why("LT-0212")[0])

    def test_the_report_before_the_loss_counts_not_the_newest(self):
        self.db.execute("INSERT INTO reports VALUES ('LT-0212', '2027-01-14T19:50', 100, 'on', 1, 'x')")      # fine again, but too late
        self.assertIn("suspended", self.why("LT-0212")[0])
        self.assertEqual(self.why("LT-0212", fleet.NOW), [])

    def test_a_laptop_that_speaks_again(self):
        self.assertIn("IT REPORTED AGAIN at 2027-01-14T19:25", self.page("LT-0305"))
        self.assertIn("silence", self.page("LT-0147"))

    def test_deleting_the_laptop_deletes_the_proof_and_the_key(self):
        self.db.execute("DELETE FROM laptops WHERE laptop = 'LT-0147'")
        for table in ("reports", "keys"):
            self.assertEqual(self.db.execute(f"SELECT count(*) FROM {table} WHERE laptop = 'LT-0147'").fetchone()[0], 0)
        self.assertIn("nothing can be proven", self.page("LT-0147"))

    def test_without_a_pin_the_page_promises_less(self):
        text = self.page("LT-0212", datetime(2027, 1, 12, 20, 0))       # two days earlier its protection was still on
        self.assertIn("PROVEN at the last report", text)
        self.assertIn("There is no PIN", text)
        self.assertNotIn("There is no PIN", self.page("LT-0147"))

    def test_a_wrong_clock_never_becomes_a_proof(self):
        strange = self.db.execute("SELECT DISTINCT laptop FROM reports WHERE at > '2031'").fetchone()[0]
        with self.assertRaises(ValueError):
            self.page(strange, datetime(2031, 1, 15, 10, 0))
        self.assertIn("Its clock is wrong", self.page(strange))

    def test_no_report_is_not_a_missing_key(self):
        silent = self.db.execute("SELECT laptop FROM laptops WHERE laptop NOT IN (SELECT laptop FROM reports)").fetchone()[0]
        self.assertNotIn("has no recovery key", self.page(silent))
        self.assertIn("which recovery key", self.page(silent))

    def test_the_command_line_does_not_guess(self):
        self.assertIn("PROVEN at the last report", self.command("lost", "lt-0147", "--at", "2027-01-14T18:40"))
        for args in (["lost", "LT-0305"], ["lost", "LT-0305", "--at", "2027-01-14"], ["lost", "LT-0305", "--at", "2027-01-14T18:40+05:00"], ["list", "--at", "2026-12-01T10:00"]):
            text = self.command(*args)
            self.assertNotIn("PROVEN", text)
            self.assertIn("error", text)
        self.assertIn("Nothing was deleted", self.command("delete", "LT-9999"))

    def test_a_report_needs_a_known_laptop(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO reports VALUES ('LT-9999', '2027-01-14T10:00', 100, 'on', 1, 'x')")


class ThisLaptop(unittest.TestCase):
    def test_it_only_reads(self):                      # words that would change or save something
        text = re.sub(r"(?m)^\s*#.*$", "", Path(__file__).with_name("this_laptop.ps1").read_text(encoding="utf-8"))
        self.assertIsNone(re.search(r"(?i)\b(set|remove|enable|disable|suspend|resume|add|clear|stop|start|invoke|out|export|send|restart)-(?!Object)\w+|>\s*\S+\.\w+|manage-bde", text))

    def test_no_answer_is_never_good_news(self):       # the first version said "no, good" when its question had failed
        text = Path(__file__).with_name("this_laptop.ps1").read_text(encoding="utf-8")
        ask = text[text.index("function Ask"):text.index("Ask '1.")]
        for broken in ("throw 'no'", "return", "''"):
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ask + f"\nAsk 'x' {{ {broken} }}"], capture_output=True, text=True).stdout
            self.assertIn("can't tell", out)
        self.assertIn("if (-not ($groups -match 'S-1-')) { return }", text)
        empty = "function Get-CimInstance { [pscustomobject]@{} }\nfunction Get-AppLockerPolicy { }\n"      # Windows answers, but with nothing
        two = text[text.index("Ask '3."):text.index("Ask '5.")]
        out = subprocess.run(["powershell", "-NoProfile", "-Command", empty + ask + two], capture_output=True, text=True).stdout
        self.assertEqual(out.count("can't tell"), 2)


if __name__ == "__main__":
    unittest.main()
