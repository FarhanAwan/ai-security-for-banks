"""Tests for the judgement in walls.py. No network needed:  py -X utf8 -m unittest test_walls"""
import unittest

from walls import verdict

GOOD = {"staff2 reaches staff1": True, "camera is alive": True, "camera reaches staff1": False}


class Verdict(unittest.TestCase):
    def test_wall_stands(self):
        self.assertTrue(verdict(GOOD)[0])

    def test_no_wall(self):
        good, why = verdict({**GOOD, "camera reaches staff1": True})
        self.assertFalse(good)
        self.assertIn("NO WALL", why)

    def test_no_wall_even_without_a_gateway(self):
        # really happened: the camera in the wrong VLAN lost its gateway, and the first version called it dead
        good, why = verdict({**GOOD, "camera reaches staff1": True, "camera is alive": False})
        self.assertFalse(good)
        self.assertIn("NO WALL", why)

    def test_a_dead_camera_proves_nothing(self):
        good, why = verdict({**GOOD, "camera is alive": False})
        self.assertFalse(good)
        self.assertIn("no proof", why)

    def test_a_dead_desktop_proves_nothing(self):
        good, why = verdict({**GOOD, "staff2 reaches staff1": False})
        self.assertFalse(good)
        self.assertIn("no proof", why)


if __name__ == "__main__":
    unittest.main()
