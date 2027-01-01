"""Tests: py -X utf8 -m unittest test_states      (Windows, no network, no model)"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import room
import states


class States(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        place = mock.patch.object(states, "LOCKED", Path(folder.name) / "letter.locked")
        place.start()
        self.addCleanup(place.stop)
        states.LOCKED.write_bytes(states.lock(states.LETTER))

    def test_search_finds_an_open_letter(self):
        """Without this, every "no" of the program could be a broken search."""
        self.assertTrue(states.readable(states.LETTER))
        self.assertTrue(states.readable(states.LETTER.encode("utf-16-le")))

    def test_at_rest(self):
        self.assertFalse(states.readable(states.LOCKED.read_bytes()))
        self.assertEqual(states.unlock(states.LOCKED.read_bytes()), states.LETTER)          # the same user needs no password

    def test_a_changed_file_does_not_open(self):
        data = bytearray(states.LOCKED.read_bytes())
        data[-1] ^= 1
        with self.assertRaises(OSError):
            states.unlock(bytes(data))

    def test_in_transit(self):
        wire, arrived = states.send(states.LETTER)
        self.assertEqual(arrived, states.LETTER)
        self.assertGreater(len(wire), len(states.LETTER))
        self.assertFalse(states.readable(wire))

    def test_in_use(self):
        self.assertTrue(states.readable(states.crash_report()))
        clean = states.crash_report(with_values=False)
        self.assertIn("TimeoutError", clean)
        self.assertFalse(states.readable(clean))


class Room(unittest.TestCase):
    def ask(self, number="n1", **room_is):
        return room.check(*room.room_says("n1", **room_is), number)

    def test_our_worker_gets_the_key(self):
        self.assertIsNone(self.ask())

    def test_each_wrong_room_gets_none(self):
        self.assertIn("another program", self.ask(program="0" * 64))
        self.assertIn("old paper", self.ask(number="n2"))
        self.assertIn("debug", self.ask(debug=True))
        self.assertIn("chip", self.ask(chip=b"a guess"))

    def test_a_paper_that_was_changed_after_signing(self):
        paper, signature = room.room_says("n1", debug=True)
        self.assertIn("chip", room.check({**paper, "debug": False}, signature, "n1"))

    def test_one_letter_more_is_another_program(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "worker.py"
            copy.write_bytes(room.WORKER.read_bytes() + b"#")
            self.assertNotEqual(room.fingerprint(copy), room.fingerprint())

    def test_the_limit_a_wrong_line_on_the_list_opens_the_door(self):
        """Not a bug but the point: the check is as good as the list, and it can't see what a program does."""
        paper, signature = room.room_says("n1", program="0" * 64)
        self.assertIsNone(room.check(paper, signature, "n1", allowed={"0" * 64}))


if __name__ == "__main__":
    unittest.main()
