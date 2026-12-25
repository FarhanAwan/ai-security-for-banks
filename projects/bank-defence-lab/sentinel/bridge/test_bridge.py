"""From projects/bank-defence-lab:  py -X utf8 -m unittest sentinel.bridge.test_bridge -v"""
import contextlib
import io
import os
import re
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from sentinel.bridge import liars
from sentinel.bridge.bridge import Bridge, config
from sentinel.model import Bad


class TheBridge(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "b.db"); self.acted = []

    def bridge(self, hands=None):
        b = Bridge(config(), liars.KEY, self.path, hands or (lambda t, s: self.acted.append(t) or "ok")); self.addCleanup(b.db.close); return b

    def test_all_liars(self):
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(liars.main(), 0)

    def test_the_test_can_fail(self):
        """A bridge that forgets its used orders at a restart: the same test must find it."""
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(liars.main(ram=True), 1)

    def test_used_is_written_before_the_hands_move(self):
        states = []
        def hands(target, seconds):
            other = sqlite3.connect(self.path); states.append(other.execute("SELECT state FROM used").fetchall()); other.close(); return "ok"
        self.bridge(hands).run(liars.signed(liars.order()), liars.T)
        self.assertEqual(states, [[("started",)]])

    def test_a_failure_is_not_tried_again(self):
        def broken(target, seconds): self.acted.append(target); raise OSError("cable")
        raw = liars.signed(liars.order())
        self.assertIn("FAILED", self.bridge(broken).run(raw, liars.T))
        self.assertEqual(self.bridge().run(raw, liars.T), "refused: used before")
        self.assertEqual(len(self.acted), 1)

    def test_eight_at_the_same_moment(self):
        raw = liars.signed(liars.order()); self.bridge()
        def one(_):
            b = Bridge(config(), liars.KEY, self.path, lambda t, s: self.acted.append(t) or "ok")
            try: return b.run(raw, liars.T)
            finally: b.db.close()
        with ThreadPoolExecutor(8) as pool: answers = list(pool.map(one, range(8)))
        self.assertEqual((len(self.acted), sum(a.startswith("done") for a in answers)), (1, 1))

    def test_new_number_for_the_same_proposal(self):
        o = liars.order(); b = self.bridge()
        b.run(liars.signed(o), liars.T)
        self.assertEqual(b.run(liars.signed(liars.dataclasses.replace(o, nonce="0" * 32)), liars.T), "refused: used before")

    def test_fourth_action_in_one_hour(self):
        b = self.bridge(); answers = [b.run(liars.signed(liars.order(target=f"10.66.10.{n}")), liars.T) for n in (21, 22, 23, 24)]
        self.assertEqual(len(self.acted), 3); self.assertIn("too many", answers[3])

    def test_one_spelling_for_each_address(self):
        """With the right key. Only the plain form of one address gets as far as the never-list."""
        for t in ("::ffff:10.66.30.10", "010.066.030.010", "10.66.30.10/32", "10.66.30.0/24", " 10.66.30.10", "174202378", "2001:db8::1", 174202378, ["10.66.30.10"]):
            d = liars.order().as_dict(); d.pop("signature")
            self.assertIn("form", self.bridge().run(liars.signed_text({**d, "target": t}), liars.T), t)
        self.assertEqual(self.acted, [])

    def test_never_list_knows_every_router_and_server(self):
        """The names come from the plan of the practice bank, so that a new router can't be forgotten here."""
        with open(os.path.join(os.path.dirname(liars.__file__), "..", "..", "net", "bank.yml"), encoding="utf-8") as f: bank = f.read()
        vital = re.findall(r"(?:gw|id): (10\.66\.[\d.]+)", bank) + re.findall(r"zone: (?:servers|payments|admin), +ip: ([\d.]+)", bank)
        self.assertGreaterEqual(len(vital), 16)
        b = self.bridge()
        for ip in vital: self.assertIn("never touch", b.run(liars.signed(liars.order(target=ip)), liars.T), ip)

    def test_list_that_cannot_be_written(self):
        b = self.bridge(); b.db.execute("PRAGMA query_only = 1")
        self.assertIn("can't write", b.run(liars.signed(liars.order()), liars.T)); self.assertEqual(self.acted, [])

    def test_same_meaning_other_bytes(self):
        """With the right key over the changed bytes. The bridge accepts one way of writing only."""
        body, _ = liars.signed(liars.order()).split(b"\n")
        for other in (body.replace(b",", b", ", 1), body.replace(b"sitara", b"\\u0073itara"), body[:-1] + b',"target":"10.66.10.99"}'):
            self.assertIn("form", self.bridge().run(other + b"\n" + liars.seal(other, liars.KEY).encode(), liars.T))
        self.assertEqual(self.acted, [])

    def test_signed_in_the_future(self):
        self.assertIn("future", self.bridge().run(liars.signed(liars.order()), liars.T - liars.timedelta(minutes=2)))

    def test_exactly_at_the_end(self):
        o = liars.order(); end = liars.T + liars.timedelta(minutes=10)
        self.assertEqual(self.bridge().run(liars.signed(o), end), "refused: too late")
        self.assertIn("done", self.bridge().run(liars.signed(o), end - liars.timedelta(microseconds=1)))

    def test_emergency_stop(self):
        b = self.bridge(); open(self.path + ".STOP", "w").close()
        self.assertIn("emergency stop", b.run(liars.signed(liars.order()), liars.T))

    def test_a_broken_check_means_no(self):
        b = self.bridge(); b.never = None
        self.assertIn("the check itself broke", b.run(liars.signed(liars.order()), liars.T)); self.assertEqual(self.acted, [])

    def test_no_strange_bank_names(self):
        with self.assertRaises(Bad): config("../approval/x")


if __name__ == "__main__":
    unittest.main()
