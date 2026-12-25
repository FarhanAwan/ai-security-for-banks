"""Tests without a network: py -X utf8 -m unittest test_check_zones -v"""
import os
import unittest

import check_zones as c

NEVER = c.read(os.path.join(c.HERE, "never.csv"))


def row(a="staff", b="servers", proto="tcp", port="80", reason="staff open the intranet page"):
    return {"from": a, "to": b, "proto": proto, "port": port, "reason": reason}


def texts(*rows): return " | ".join(t for _, t in c.problems(list(rows), NEVER))


class Table(unittest.TestCase):
    def test_our_own_tables_are_clean(self):
        for table in (os.path.join(c.HERE, "..", "net", "zones.csv"), os.path.join(c.HERE, "zones-tight.csv")):
            self.assertEqual(list(c.problems(c.read(table), NEVER)), [], table)

    def test_staff_never_reaches_payments(self):
        self.assertIn("must never open", texts(row(b="payments", port="8443", reason="staff look at the payments")))

    def test_star_means_every_zone(self):
        for zone in ("staff", "servers", "payments", "admin"):
            self.assertIn("nobody outside", texts(row(a="internet", b=zone, reason="a partner opens our web page")))

    def test_a_range_is_not_a_door(self):
        for port in ("1-65535", "0", "70000", "any", "", "80,443", "²"):
            self.assertIn("one door is one port", texts(row(port=port)), port)

    def test_for_now_is_not_a_reason(self):
        self.assertIn("Who closes it", texts(row(reason="temporary because of the outage")))
        self.assertIn("no business reason", texts(row(reason="web")))

    def test_same_door_twice(self):
        self.assertIn("same door as line 2", texts(row(), row(reason="staff read the news page")))

    def test_a_quotation_mark_can_not_start_a_new_rule(self):
        self.assertIn("start a new rule", texts(row(reason='staff open the page"; iifname "guest" accept comment "x')))

    def test_one_machine_of_the_right_zone(self):
        self.assertEqual("", texts({**row("servers", "payments", port="8443", reason="the web server sends orders"), "only_from": "web"}))
        for wrong in ("staff1", "webb", "10.66.20.80"):
            self.assertIn("not a machine in the zone servers", texts({**row("servers", "payments", port="8443", reason="the web server sends orders"), "only_from": wrong}))

    def test_a_wide_line_beside_a_narrow_one(self):
        self.assertIn("open for the whole zone", texts({**row(), "only_from": "staff1"}, {**row(), "only_from": ""}))

    def test_column_with_a_typing_mistake(self):
        self.assertIn("the columns must be", texts({**row(), "onlyfrom": "staff1"}))

    def test_guests_and_cameras_never_reach_a_branch(self):
        for a in ("guest", "cameras"): self.assertIn("must never open", texts(row(a=a, b="branches", reason="they print at the branch")))

    def test_comma_in_the_reason(self):
        broken = {**row(), None: ["and a comma"]}
        self.assertIn("wrong number of columns", texts(broken))


if __name__ == "__main__":
    unittest.main()
