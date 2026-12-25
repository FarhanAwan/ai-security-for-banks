"""Tests without a network, also on Windows:  py -X utf8 -m unittest test_fault"""
import unittest

import fault
from faults import FAULTS

TELLTALE = ["vlan", "mask", "route", "routing", "ospf", "line is", "cable", "dns", "record", "firewall", "rule", "dead", "crash", "switch"]


class Words(unittest.TestCase):
    def test_ten_complete_faults(self):
        self.assertEqual(sorted(FAULTS), list(range(1, 11)))
        for n, x in FAULTS.items():
            for key in ("title", "layer", "words", "plant", "cause", "repair", "hide_name", "hide"): self.assertTrue(x[key], f"fault {n}: {key}")

    def test_junaid_never_names_the_cause(self):
        for n, x in FAULTS.items():
            for word in TELLTALE: self.assertNotIn(word, x["words"].lower(), f"fault {n}")

    def test_same_words_for_different_causes(self):
        """Three pairs sound the same. Otherwise the learner would guess from the text and not from the network."""
        pairs = [(a, b) for a in FAULTS for b in FAULTS if a < b and FAULTS[a]["words"] == FAULTS[b]["words"]]
        self.assertEqual(pairs, [(2, 6), (4, 5), (8, 10)])
        for a, b in pairs: self.assertNotEqual(FAULTS[a]["layer"], FAULTS[b]["layer"])


class Envelope(unittest.TestCase):
    def test_opens_again(self):
        text, mark = fault.seal(7, "abc")
        self.assertEqual(fault.unseal(text, mark), 7)

    def test_a_changed_answer_is_noticed(self):
        _, mark = fault.seal(7, "abc")
        with self.assertRaises(SystemExit): fault.unseal(fault.seal(8, "abc")[0], mark)

    def test_the_fingerprint_gives_nothing_away(self):
        self.assertNotEqual(fault.seal(7, "abc")[1], fault.seal(7, "abd")[1])

    def test_new_faults_first(self):
        self.assertEqual({fault.choose([1, 2, 3, 4, 5, 6, 7, 8, 9]) for _ in range(20)}, {10})
        self.assertIn(fault.choose(list(FAULTS)), FAULTS)


class Compare(unittest.TestCase):
    OLD = {"web": {"address": ["eth0 10.66.20.80/24"]}, "hq-rtr": {"firewall": ["policy drop", "staff 80", "staff 445"]}}

    def now(self, **changes): return {"web": {"address": ["eth0 10.66.20.80/24"]}, "hq-rtr": {"firewall": ["policy drop", "staff 80", "staff 445"]}, **changes}

    def test_same(self): self.assertEqual(fault.compare(self.OLD, self.now()), [])

    def test_wrong_mask(self):
        got = fault.compare(self.OLD, self.now(web={"address": ["eth0 10.66.20.80/16"]}))
        self.assertEqual(got, ["web, address: missing: eth0 10.66.20.80/24", "web, address: new: eth0 10.66.20.80/16"])

    def test_the_order_of_a_firewall_counts(self):
        got = fault.compare(self.OLD, {**self.now(), "hq-rtr": {"firewall": ["policy drop", "staff 445", "staff 80"]}})
        self.assertEqual(len(got), 1)
        self.assertIn("order", got[0])

    def test_a_forgotten_try_is_found(self):
        got = fault.compare(self.OLD, self.now(staff1={"route": ["default via 10.66.10.1"]}))
        self.assertEqual(got, ["staff1, route: new: default via 10.66.10.1"])

    def test_clock(self): self.assertEqual(fault.clock(754), "12 min 34 s")


if __name__ == "__main__":
    unittest.main()
