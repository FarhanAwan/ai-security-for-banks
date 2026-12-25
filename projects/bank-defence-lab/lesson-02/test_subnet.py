"""Tests for subnet.py. No network needed:  py -X utf8 -m unittest test_subnet"""
import ipaddress
import random
import unittest

import subnet


class Subnets(unittest.TestCase):
    def test_worked_example(self):
        self.assertEqual(subnet.to_text(subnet.network("10.66.145.77/27")), "10.66.145.64")
        self.assertEqual(subnet.to_text(subnet.broadcast("10.66.145.77/27")), "10.66.145.95")

    def test_border_inside_the_third_number(self):
        self.assertEqual(subnet.to_text(subnet.network("10.66.45.200/20")), "10.66.32.0")
        self.assertEqual(subnet.to_text(subnet.broadcast("10.66.45.200/20")), "10.66.47.255")

    def test_against_python(self):
        # 2,000 random addresses with every length, compared with Python's own library
        rnd = random.Random(66)
        for _ in range(2000):
            cidr = f"{subnet.to_text(rnd.getrandbits(32))}/{rnd.randint(0, 32)}"
            right = ipaddress.ip_network(cidr, strict=False)
            self.assertEqual(subnet.to_text(subnet.network(cidr)), str(right.network_address), cidr)
            self.assertEqual(subnet.to_text(subnet.broadcast(cidr)), str(right.broadcast_address), cidr)

    def test_same_subnet(self):
        self.assertTrue(subnet.same_subnet("10.66.10.21/24", "10.66.10.22"))
        self.assertFalse(subnet.same_subnet("10.66.40.31/24", "10.66.10.21"))

    def test_mask_decides(self):
        # the same two addresses, and only the slash is different
        self.assertFalse(subnet.same_subnet("10.66.40.31/24", "10.66.10.21"))
        self.assertTrue(subnet.same_subnet("10.66.40.31/16", "10.66.10.21"))

    def test_refuses_nonsense(self):
        for bad in ("10.66.40/24", "10.66.40.256/24", "10.66.40.31/33", "10.66.40.31", "a.b.c.d/8", "10.66.40.31/-1", ""):
            with self.assertRaises(ValueError, msg=bad): subnet.network(bad)


if __name__ == "__main__":
    unittest.main()
