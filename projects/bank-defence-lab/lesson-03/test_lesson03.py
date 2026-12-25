"""Tests for way.py and for the arithmetic in failover.py. No network needed:  py -X utf8 -m unittest test_lesson03"""
import ipaddress
import random
import unittest

import failover
import way

TABLE = way.read_table("""default via 203.0.113.1 dev internet
10.66.20.0/24 dev servers proto kernel scope link src 10.66.20.1
10.66.129.0/24 nhid 22 via 10.66.255.2 dev to-br1 proto ospf metric 20
10.66.129.64/26 via 10.66.255.6 dev to-br2
10.66.255.252 nhid 20 via 10.66.255.6 dev to-br2 proto ospf metric 20
unreachable 10.66.0.0/16""")


class LongestPrefix(unittest.TestCase):
    def line(self, goal): return way.best(TABLE, goal)[2]

    def test_exact_line_beats_wide_line(self): self.assertIn("to-br1", self.line("10.66.129.21"))
    def test_quarter_goes_the_other_way(self): self.assertIn("to-br2", self.line("10.66.129.77"))
    def test_single_address(self): self.assertEqual(way.best(TABLE, "10.66.255.252")[1], 32)
    def test_own_but_unknown_stays_inside(self): self.assertIn("unreachable", self.line("10.66.77.1"))
    def test_default_takes_the_rest(self): self.assertIn("internet", self.line("198.51.100.66"))
    def test_no_line(self): self.assertIsNone(way.best(TABLE[1:], "198.51.100.66"))

    def test_two_equal_ways_are_one_line(self):
        # really happened: the first version stopped at the word "nexthop"
        table = way.read_table("10.66.255.8/30 nhid 31 proto ospf metric 20\n\tnexthop via 10.66.255.2 dev to-br1 weight 1\n\tnexthop via 10.66.255.6 dev to-br2 weight 1\n")
        self.assertEqual(len(table), 1)
        self.assertIn("to-br2", table[0][2])

    def test_against_python(self):
        rnd = random.Random(3)
        for _ in range(300):
            nets = {ipaddress.ip_network((rnd.getrandbits(32), rnd.randint(0, 32)), strict=False) for _ in range(12)}
            goal = ipaddress.ip_address(rnd.getrandbits(32))
            mine = way.best(way.read_table("\n".join(f"{n} dev x" for n in nets)), str(goal))
            right = max((n.prefixlen for n in nets if goal in n), default=None)
            self.assertEqual(mine[1] if mine else None, right)


class Outage(unittest.TestCase):
    LINES = ["PING 10.66.20.80 (10.66.20.80) 56(84) bytes of data."] + [
        f"[{100 + n * 0.02:.6f}] 64 bytes from 10.66.20.80: icmp_seq={n} ttl={62 if n < 5 else 61} time=0.1 ms" for n in (1, 2, 3, 4, 105, 106)]

    def test_counts_what_is_missing(self):
        answers = failover.parse(self.LINES)
        self.assertEqual(len(answers), 6)
        self.assertEqual([(g[1], g[2]) for g in failover.gaps(answers)], [(100, 2.0)])

    def test_a_cut_on_an_unused_line_proves_nothing(self):
        # really happened: the traffic was already on the backup line, and the program proudly said "0 pings lost"
        self.assertTrue(failover.on_the_line([(1.0, 1, 62), (1.02, 2, 62)], cut=1.03))
        self.assertFalse(failover.on_the_line([(1.0, 1, 62), (1.02, 2, 61)], cut=1.03))
        self.assertFalse(failover.on_the_line([], cut=1.03))

    def test_no_hole(self): self.assertEqual(failover.gaps(failover.parse(self.LINES[:5])), [])


if __name__ == "__main__":
    unittest.main()
