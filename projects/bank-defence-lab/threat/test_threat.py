"""Tests for lesson 7. They need no network and no open bank:  py -X utf8 -m unittest test_threat -v"""
import copy
import datetime
import os
import tempfile
import unittest

import yaml

import inventory
import scan
import signs
import threat

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = [os.path.join(HERE, "sample", n) for n in ("staff1.xml", "logs.xml", "logs-udp.xml")]
DAY = datetime.date(2026, 12, 26)


def data(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return yaml.safe_load(f)


class Permission(unittest.TestCase):
    def setUp(self):
        self.scope = data("scope.yml")

    def refused(self, place="staff1", targets=("10.66.20.0/24",), day=DAY, scope=None):
        with self.assertRaises(scan.Refused):
            scan.check(self.scope if scope is None else scope, place, list(targets), day)

    def test_allowed_scan(self):
        self.assertEqual(len(scan.check(self.scope, "staff1", ["10.66.20.0/24", "10.66.30.10"], DAY)), 2)

    def test_foreign_address_is_refused(self):
        self.refused(targets=["8.8.8.8"])

    def test_one_foreign_address_stops_the_whole_scan(self):
        self.refused(targets=["10.66.20.80", "8.8.8.8"])

    def test_bigger_network_than_allowed_is_refused(self):
        self.refused(targets=["10.66.0.0/16"])

    def test_network_that_is_only_partly_allowed_is_refused(self):
        for t in ("10.66.20.0/23", "10.66.16.0/20", "10.66.0.0/19"): self.refused(targets=[t])          # none of them touches an excluded one

    def test_network_that_contains_an_excluded_one_is_refused(self):
        self.scope["targets"].append("10.66.0.0/16")
        self.refused(targets=["10.66.48.0/21"])

    def test_odd_spellings_are_refused(self):
        for t in ("010.66.20.80", "0x0a.66.20.80", "174199888", "10.66.20.1-50", "10.66.20.*", "10.66.20.80,8.8.8.8", "10.66.20.80 8.8.8.8", "::ffff:10.66.20.80", "0.0.0.0/0", ""):
            self.refused(targets=[t])

    def test_no_target_is_refused(self):
        self.refused(targets=[])

    def test_day_before_the_permission_is_refused(self):
        self.refused(day=datetime.date(2026, 12, 24))

    def test_date_as_text_is_refused(self):
        self.scope["until"] = "31 December 2027"
        self.refused()

    def test_places_as_one_text_are_refused(self):
        self.scope["places"] = "staff1, logs"
        self.refused(place="a")

    def test_excluded_wins_over_allowed(self):
        self.scope["targets"].append("10.66.0.0/16")
        self.refused(targets=["10.66.50.41"])

    def test_name_is_refused(self):
        self.refused(targets=["web.sitara.lab"])

    def test_nmap_option_as_target_is_refused(self):
        self.refused(targets=["--script=all"])

    def test_other_place_is_refused(self):
        self.refused(place="guest1")

    def test_old_permission_is_refused(self):
        self.refused(day=datetime.date(2030, 1, 1))

    def test_unsigned_permission_is_refused(self):
        self.scope["approved_by"] = None
        self.refused()

    def test_empty_file_is_refused(self):
        self.refused(scope={})

    def test_the_supplier_has_not_said_yes(self):
        self.scope["owners"]["10.66.30.10/32"]["yes_from"] = None
        self.refused(targets=["10.66.30.10"])
        self.refused(targets=["10.66.30.0/24"])                          # the block holds the supplier's machine, and the bank's yes doesn't cover it
        self.assertEqual(len(scan.check(self.scope, "staff1", ["10.66.20.0/24"], DAY)), 1)

    def test_a_yes_for_the_block_is_no_yes_for_the_machine_inside(self):
        with self.assertRaisesRegex(scan.Refused, "supplier"):
            self.scope["owners"]["10.66.30.10/32"].pop("yes_from")
            scan.check(self.scope, "staff1", ["10.66.30.0/24"], DAY)

    def test_an_address_without_an_owner_is_refused(self):
        del self.scope["owners"]["10.66.20.0/24"]
        self.refused()
        self.scope["owners"]["10.66.20.0/25"] = {"owner": "Sitara Bank", "yes_from": "Saba", "date": DAY}
        self.refused()                                                   # only half of the network has an owner

    def test_a_yes_needs_a_day_that_has_come(self):
        for date in (None, "yesterday", datetime.date(2026, 12, 27)):
            self.scope["owners"]["10.66.20.0/24"]["date"] = date
            self.refused()

    def test_owners_as_text_or_without_a_name_are_refused(self):
        self.scope["owners"]["10.66.20.0/24"] = "Sitara Bank said yes"
        self.refused()
        self.scope["owners"] = "all ours"
        self.refused()
        self.scope["owners"] = None
        self.refused()


class Inventory(unittest.TestCase):
    def rows(self, known=None, drop=()):
        scans = {os.path.basename(p)[:-4]: inventory.read_scan(p) for p in SAMPLE}
        for s in scans.values():
            for key in drop: s.pop(key, None)
        with open(os.path.join(HERE, "..", "net", "bank.yml"), encoding="utf-8") as f:
            return inventory.compare(scans, yaml.safe_load(f), known)

    def test_forgotten_service_is_found_from_both_places(self):
        self.assertIn(("NOT LISTED", "logs", "10.66.20.50", "80/tcp", "logs, staff1"), self.rows())

    def test_listed_service_that_stopped_is_reported(self):
        self.assertIn(("NOT SEEN", "web", "10.66.20.80", "80/tcp", "nowhere"), self.rows(drop=[("10.66.20.80", "80/tcp")]))

    def test_known_entry_needs_owner_and_reason(self):
        with self.assertRaises(ValueError):
            self.rows(known={"10.66.20.50 80/tcp": {"owner": "Rehan"}})

    def test_known_entry_covers_one_door_only(self):
        rows = self.rows(known={"10.66.20.1 53/tcp": {"owner": "Rehan", "reason": "names"}})
        self.assertEqual([r[0] for r in rows if r[2] == "10.66.20.1"], ["known", "NOT LISTED"])

    def test_empty_scan_proves_nothing(self):
        with self.assertRaises(ValueError):
            inventory.compare({"staff1": {}}, {"hosts": {}, "zones": {}}, {})

    def test_unfinished_scan_is_refused(self):
        with open(SAMPLE[0], encoding="utf-8") as f:
            text = f.read()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "staff1.xml")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace('exit="success"', 'exit="error"'))
            with self.assertRaises(ValueError):
                inventory.read_scan(path)


class Signs(unittest.TestCase):
    LINE = "11:41:09.696176 IP 10.66.10.21.50000 > 10.66.20.50.{}: Flags [S], seq 1, win 1024, length 0\n"

    def test_many_doors_raise_the_alarm(self):
        found = signs.knocks("".join(self.LINE.format(p) for p in range(100, 120)))
        self.assertEqual(signs.verdicts(found), [("10.66.10.21", 20, "ALARM")])

    def test_one_door_many_times_is_quiet(self):
        found = signs.knocks(self.LINE.format(22) * 500)
        self.assertEqual(signs.verdicts(found), [("10.66.10.21", 1, "quiet")])


class Model(unittest.TestCase):
    def setUp(self):
        self.m, self.attack = data("threat-model.yml"), data("attack.yml")

    def bad(self):
        return " | ".join(threat.problems(self.m, self.attack, *threat.world()))

    def test_our_model_is_complete(self):
        self.assertEqual(self.bad(), "")

    def test_step_without_a_sign(self):
        self.m["steps"][4]["signs"] = []
        self.assertIn("step 5 has no sign", self.bad())

    def test_step_without_a_stop(self):
        del self.m["steps"][2]["stops"]
        self.assertIn("step 3 has no stop", self.bad())

    def test_unknown_number(self):
        self.m["steps"][0]["technique"] = "T9999"
        self.assertIn("T9999 is not in attack.yml", self.bad())

    def test_number_under_the_wrong_tactic(self):
        self.m["steps"][1]["tactic"] = "Reconnaissance"
        self.assertIn("doesn't belong", self.bad())

    def test_way_that_the_firewall_closes(self):
        step = copy.deepcopy(self.m["steps"][4]); step.update(id=8); step["from"] = "guest1"
        self.m["steps"].append(step)
        self.assertIn("this way doesn't exist", self.bad())

    def test_leaving_out_the_port_opens_no_way(self):
        step = copy.deepcopy(self.m["steps"][4]); step.update(id=8); step["from"] = "guest1"; del step["port"]
        self.m["steps"].append(step)
        self.assertIn("opens nothing from guest to payments", self.bad())

    def test_door_for_one_machine_only(self):
        zone, doors = threat.world()
        doors = {d if d[:3] != ("servers", "payments", 8443) else (*d[:3], "web") for d in doors}
        bad = " | ".join(threat.problems(self.m, self.attack, zone, doors))
        self.assertIn("step 5: the firewall doesn't open port 8443", bad)
        self.assertNotIn("flow web to pay", bad)

    def test_state_must_be_one_of_three_words(self):
        self.m["steps"][1]["stops"][0]["state"] = "nearly"
        self.assertIn("needs a state", self.bad())

    def test_works_without_proof(self):
        self.m["steps"][1]["stops"][0]["proof"] = ""
        self.assertIn("without text or proof", self.bad())

    def test_number_outside_one_to_three(self):
        self.m["steps"][1]["damage"] = 9
        self.assertIn("damage must be 1, 2 or 3", self.bad())

    def test_repair_without_a_person(self):
        self.m["first_repairs"][0]["who"] = None
        self.assertIn("needs a person and a date", self.bad())

    def test_overview_shows_the_best_state(self):
        self.assertEqual([threat.best(s["stops"]) for s in self.m["steps"]], ["planned", "works", "tested", "tested", "tested", "planned", "planned"])

    def test_document_is_up_to_date(self):
        with open(threat.DOC, encoding="utf-8") as f:
            self.assertEqual(f.read(), threat.document(self.m, self.attack, data("scope.yml")))

    def test_text_cut_by_a_comma(self):
        self.m["stride"][5]["but the page is not tested"] = None
        self.assertIn("unknown field", self.bad())

    def test_forgotten_stride_letter(self):
        self.m["stride"] = [s for s in self.m["stride"] if s["letter"] != "R"]
        self.assertIn("Repudiation", self.bad())


if __name__ == "__main__":
    unittest.main()
