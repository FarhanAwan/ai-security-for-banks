"""Tests without a network: py -X utf8 -m unittest test_wire -v"""
import ssl
import struct
import unittest

import wire

QUESTION = wire.build_question("web.sitara.lab")


def answer(number=0x1234, code=0, records=()):
    data = struct.pack(">HHHHHH", number, 0x8180 | code, 1, len(records), 0, 0) + QUESTION[12:]
    for kind, body in records:
        data += b"\xc0\x0c" + struct.pack(">HHIH", kind, 1, 300, len(body)) + body
    return data


class Dns(unittest.TestCase):
    def test_question_bytes(self):
        self.assertEqual(QUESTION[12:], b"\x03web\x06sitara\x03lab\x00\x00\x01\x00\x01")

    def test_reads_address(self):
        self.assertEqual(wire.read_answer(answer(records=[(1, bytes([10, 66, 20, 80]))])), [("10.66.20.80", 300)])

    def test_skips_other_records(self):
        found = wire.read_answer(answer(records=[(5, b"\x03www\xc0\x10"), (1, bytes([10, 66, 20, 80]))]))
        self.assertEqual(found, [("10.66.20.80", 300)])

    def test_refuses_answer_to_another_question(self):
        with self.assertRaises(ValueError):
            wire.read_answer(answer(number=0x9999, records=[(1, bytes(4))]))

    def test_unknown_name(self):
        with self.assertRaisesRegex(ValueError, "code 3"):
            wire.read_answer(answer(code=3))


class Tls(unittest.TestCase):
    def test_server_name_is_readable(self):
        a, b = ssl.MemoryBIO(), ssl.MemoryBIO()
        t = ssl.create_default_context().wrap_bio(a, b, server_hostname="web.sitara.lab")
        with self.assertRaises(ssl.SSLWantReadError):
            t.do_handshake()
        self.assertEqual(wire.name_in_hello(b.read()), "web.sitara.lab")


if __name__ == "__main__":
    unittest.main()
