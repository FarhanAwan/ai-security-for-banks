"""Tests without a network, on any computer: py -X utf8 -m unittest test_dhcp -v"""
import struct
import unittest

import dhcp

MAC = bytes.fromhex("02aa00000001")


class Messages(unittest.TestCase):
    def test_question_has_the_right_shape(self):
        d = dhcp.build(1, 0x11223344, MAC, [(dhcp.KIND, b"\x01")])
        self.assertEqual(d[:4], bytes([1, 1, 6, 0]))                     # question, Ethernet, 6 bytes of MAC, no router passed
        self.assertEqual(d[4:8].hex(), "11223344")
        self.assertEqual(d[236:], bytes([99, 130, 83, 99, 53, 1, 1, 255]))

    def test_reads_an_offer(self):
        d = dhcp.build(2, 7, MAC, [(dhcp.KIND, b"\x02"), (dhcp.SERVER, dhcp.raw("10.66.10.1")), (dhcp.LEASE, struct.pack(">I", 3600))], yours="10.66.10.137")
        m = dhcp.read(d)
        self.assertEqual((m["kind"], m["yours"], m["server"], m["mac"]), ("OFFER", "10.66.10.137", "10.66.10.1", MAC))

    def test_skips_padding(self):
        d = dhcp.build(2, 7, MAC, [(dhcp.KIND, b"\x05")])
        d = d[:240] + b"\0\0\0" + d[240:]
        self.assertEqual(dhcp.read(d)["kind"], "ACK")

    def test_refuses_what_is_not_dhcp(self):
        for data in (b"", bytes(300), b"hello" * 60):
            with self.assertRaises(ValueError): dhcp.read(data)

    def test_refuses_an_option_that_is_cut_off(self):
        d = dhcp.build(2, 7, MAC, [])[:-1] + bytes([54, 4, 10])          # says 4 bytes, has 1
        with self.assertRaises(ValueError): dhcp.read(d)

    def test_refuses_an_address_that_is_too_short(self):
        for option in (dhcp.SERVER, dhcp.GATEWAY, dhcp.LEASE):
            with self.assertRaises(ValueError): dhcp.read(dhcp.build(2, 7, MAC, [(dhcp.KIND, b"\x02"), (option, b"\x0a\x42")]))

    def test_a_server_is_not_believed_only_for_its_name(self):
        real, box = ("10.66.10.1", "02:aa"), ("10.66.10.1", "02:bb")     # the box writes the real server's name into its offer
        self.assertEqual(dhcp.judge(*real, set(), ["10.66.10.1"]), "ok, known")
        self.assertIn("ANOTHER CARD", dhcp.judge(*box, {real}, ["10.66.10.1"]))
        self.assertEqual(dhcp.judge("10.66.10.22", "02:bb", {real}, ["10.66.10.1"]), "NOT KNOWN")

    def test_takes_only_udp_to_our_port(self):
        def packet(protocol, port): return bytes([0x45]) + bytes(8) + bytes([protocol]) + bytes(10) + struct.pack(">HHHH", 67, port, 13, 0) + b"hello"
        self.assertEqual(dhcp.udp_content(packet(17, 68), 68), b"hello")
        self.assertIsNone(dhcp.udp_content(packet(17, 53), 68))
        self.assertIsNone(dhcp.udp_content(packet(6, 68), 68))
        self.assertIsNone(dhcp.udp_content(b"", 68))


if __name__ == "__main__":
    unittest.main()
