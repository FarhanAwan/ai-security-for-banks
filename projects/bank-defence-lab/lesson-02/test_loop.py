"""Tests for the rules in loop.py: who is the root, and which cable rests. No network needed:  py -X utf8 -m unittest test_loop"""
import argparse
import unittest

from loop import LAPTOP, RING, SOCKET, SWITCHES, answers, elect, pair, plan, resting, rounds, silence


def with_priority(**new):
    return {name: (new.get(name, priority), mac) for name, (priority, mac) in SWITCHES.items()}


class Election(unittest.TestCase):
    def test_nobody_chose_so_the_old_switch_wins(self):
        self.assertEqual(elect(SWITCHES), "store")

    def test_a_low_priority_beats_a_low_address(self):
        self.assertEqual(elect(with_priority(main=4096)), "main")

    def test_a_laptop_with_zero_beats_our_priority(self):
        self.assertEqual(elect({**with_priority(main=4096), "laptop": LAPTOP}), "laptop")

    def test_zero_against_zero_the_address_decides(self):
        # so "we have priority 0" is no protection: the other side chooses its address too
        self.assertEqual(elect({**with_priority(main=0), "laptop": LAPTOP}), "laptop")


class Tree(unittest.TestCase):
    def test_store_is_root_and_the_short_cable_rests(self):
        root, roles = plan(SWITCHES, RING)
        self.assertEqual(root, "store")
        self.assertEqual(resting(RING, roles), [(("main", "hall"), "hall")])

    def test_main_is_root_and_the_store_room_cable_rests(self):
        _, roles = plan(with_priority(main=4096), RING)
        self.assertEqual(resting(RING, roles), [(("hall", "store"), "hall")])

    def test_the_laptop_moves_the_tree(self):
        cables = [*RING, SOCKET]
        root, roles = plan({**with_priority(main=4096), "laptop": LAPTOP}, cables)
        self.assertEqual(root, "laptop")
        self.assertEqual(resting(cables, roles), [(("main", "hall"), "hall")])

    def test_without_a_ring_nothing_rests(self):
        self.assertEqual(resting(RING[:2], plan(SWITCHES, RING[:2])[1]), [])

    def test_two_cables_between_the_same_two_switches(self):
        twice = [("main", "hall"), ("main", "hall")]
        two = {name: SWITCHES[name] for name in ("main", "hall")}
        self.assertEqual(resting(twice, plan(two, twice)[1]), [(("main", "hall"), "hall")])
        # four in a square: two ways of the same length, so the neighbour with the lower ID wins, not the cable that comes first
        four = {"top": (4096, "b"), "left": (32768, "d"), "right": (32768, "c"), "far": (32768, "a")}
        square = [("top", "left"), ("left", "far"), ("top", "right"), ("right", "far")]
        self.assertEqual(resting(square, plan(four, square)[1]), [(("left", "far"), "far")])

    def test_every_switch_but_the_root_has_one_root_port(self):
        root, roles = plan(SWITCHES, RING)
        self.assertEqual(sorted(name for (_, name), role in roles.items() if role == "root"), sorted(set(SWITCHES) - {root}))


class Numbers(unittest.TestCase):
    def test_rounds(self):
        self.assertEqual(rounds(2, cables=3, delay=0.01, rate=480_000), 60)       # 10 ms on the way and 1 ms to send 60 bytes, three times: 33 ms

    def test_silence_counts_the_edges_too(self):
        self.assertEqual(silence([10.1, 10.2, 40.2, 40.3], 10, 40.4), 30.0)
        self.assertEqual(silence([], 10, 15), 5.0)                                # no answer at all is the longest silence

    def test_only_answers_count(self):
        self.assertEqual(answers(["PING 10.66.70.80", "[100.5] 64 bytes from 10.66.70.80: icmp_seq=1", "[101.5] From 10.66.70.21 icmp_seq=2 Destination Host Unreachable"]), [100.5])

    def test_priority_must_be_a_step_of_4096(self):
        self.assertEqual(pair("main=4096"), ("main", 4096))
        for wrong in ("main=5000", "main=65536", "roof=4096", "main"):
            with self.assertRaises(argparse.ArgumentTypeError): pair(wrong)


if __name__ == "__main__":
    unittest.main()
