"""Tests for way.py, changes.py and the arithmetic in failover.py and spare.py. No network needed:  py -X utf8 -m unittest test_lesson03"""
import ipaddress
import random
import unittest

import changes
import failover
import spare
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


class SpareRoute(unittest.TestCase):
    def states(self, text):
        """1 is an answer, 0 is none."""
        w = spare.Watch()
        return [w.feed(c == "1") for c in text]

    def test_one_lost_ping_changes_nothing(self): self.assertEqual(set(self.states("1101100111")), {None})
    def test_three_in_a_row_take_the_route_out_once(self): self.assertEqual(self.states("1000000"), [None, None, None, "out", None, None, None])
    def test_it_comes_back_only_after_three_answers(self): self.assertEqual(self.states("000" + "1101" + "11"), [None, None, "out"] + [None] * 5 + ["in"])

    def test_a_missing_line_is_named(self):
        end = spare.ENDS["br1-rtr"]
        both = "10.66.0.0/17 via 10.66.255.1 dev to-hq\n10.66.0.0/17 via 10.66.255.10 dev to-br2 metric 200\n"
        self.assertEqual(spare.missing(both, end), [])
        # 10.66.255.1 is also the beginning of 10.66.255.10: only the spare is there, and the main line must be reported
        self.assertEqual(spare.missing(both.splitlines()[1], end), ["main"])
        self.assertEqual(spare.missing("", end), ["main", "spare"])


class WhatChanged(unittest.TestCase):
    GOOD = """default via 203.0.113.1 dev internet
10.66.20.0/24 dev servers proto kernel scope link src 10.66.20.1
10.66.129.0/24 nhid 42 via 10.66.255.2 dev to-br1 proto ospf metric 20
10.66.130.0/24 nhid 43 via 10.66.255.6 dev to-br2 proto ospf metric 20"""
    SPARE = "\n10.66.129.0/24 via 10.66.255.6 dev to-br2 metric 200"

    def one(self, old, new):
        found = changes.compare(old, new)
        self.assertEqual(len(found), 1, found)
        return found[0]

    def without(self, word, text=None): return "\n".join(l for l in (text or self.GOOD).splitlines() if word not in l)

    def test_other_order_and_other_numbers_are_no_change(self):
        now = "\n".join(reversed(self.GOOD.replace("nhid 42", "nhid 77").splitlines()))
        self.assertEqual(changes.compare("# hq-rtr, a good day\n" + self.GOOD, now), [])

    def test_more_exact_line_pulls_traffic(self):
        sign, _, mark, why = self.one(self.GOOD, self.GOOD + "\n10.66.129.0/27 via 10.66.255.6 dev to-br2")
        self.assertEqual((sign, mark), ("+", "LOOK"))
        self.assertIn("pulls 32 addresses out of 10.66.129.0/24", why)

    def test_one_address_is_enough(self): self.assertIn("pulls 1 address out of 10.66.20.0/24", self.one(self.GOOD, self.GOOD + "\n10.66.20.80 via 10.66.255.6 dev to-br2")[3])
    def test_lines_inside_the_new_block_keep_their_addresses(self):
        old = "default via 203.0.113.1 dev internet\n10.66.20.0/24 dev servers\n10.66.20.128/25 via 10.66.255.6 dev to-br2"
        self.assertIn("pulls 65,280 addresses", self.one(old, old + "\nblackhole 10.66.0.0/16")[3])      # 65,536 without the /24. The /25 lies inside it

    def test_more_exact_but_the_same_way(self): self.assertEqual(self.one(self.GOOD, self.GOOD + "\n10.66.129.0/27 via 10.66.255.2 dev to-br1")[2], "ok")
    def test_new_spare_waits(self):
        self.assertIn("it waits", self.one(self.GOOD, self.GOOD + self.SPARE)[3])
        # the number forgotten: the "spare" has metric 0 and takes the whole block at once
        _, _, mark, why = self.one(self.GOOD, self.GOOD + self.SPARE.replace(" metric 200", ""))
        self.assertEqual(mark, "LOOK")
        self.assertIn("the same block, another way. Before: via 10.66.255.2", why)
    def test_lost_spare_is_seen(self): self.assertIn("spare", self.one(self.GOOD + self.SPARE, self.GOOD)[3])

    def test_default_from_a_new_source(self):
        good = "default via 10.66.255.1 dev to-hq proto ospf metric 20\n10.66.129.0/24 dev lan"
        why = self.one(good, good + "\ndefault via 10.66.255.10 dev to-br2")[3]
        self.assertIn("DEFAULT ROUTE has a new source (typed by hand)", why)

    def test_default_that_moved_is_said_in_both_lines(self):
        good = "default via 10.66.255.1 dev to-hq proto ospf metric 20"
        gone, new = changes.compare(good, "default via 10.66.255.10 dev to-br2")
        self.assertEqual((gone[0], new[0]), ("-", "+"))
        self.assertIn("goes another way now: via 10.66.255.10", gone[3])

    def test_lost_branch_falls_to_the_default_route(self):
        sign, _, mark, why = self.one(self.GOOD, self.without("129"))
        self.assertEqual((sign, mark), ("-", "LOOK"))
        self.assertIn("only the DEFAULT ROUTE fits: via 203.0.113.1 dev internet", why)

    def test_null_route_is_named(self):
        old = self.GOOD + "\nunreachable 10.66.0.0/16"
        self.assertIn("now 10.66.0.0/16: nowhere, refused", self.one(old, self.without("129", old))[3])


if __name__ == "__main__":
    unittest.main()
