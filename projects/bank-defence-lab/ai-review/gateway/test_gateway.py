"""Tests: py -X utf8 -m unittest test_gateway      (no network, no model)"""
import json
import random
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import formats
import gateway
import measure
import testset
import who
from model import MODELS, fooled, polite

TMP = tempfile.TemporaryDirectory()
CUSTOMER = gateway.CUSTOMER


def gate(ask=polite, name="test"):
    log = Path(TMP.name) / f"{random.random()}.jsonl"
    return gateway.Gateway(ask, name, log=log, key=b"k" * 32, switch=Path(TMP.name) / "OFF")


class Formats(unittest.TestCase):
    def test_check_digits(self):
        self.assertTrue(formats.iban_ok("PK36 SCBL 0000 0011 2345 6702"))       # the published example of a Pakistani IBAN
        self.assertFalse(formats.iban_ok("PK36 SCBL 0000 0011 2345 6703"))
        self.assertTrue(formats.luhn_ok("4111 1111 1111 1111"))                 # a published test card
        self.assertFalse(formats.luhn_ok("4111 1111 1111 1112"))

    def test_places_fit_the_original_text(self):
        text = "a\u200bb \u06f0\u06f3\u06f9\u06f9-1234567 end"
        (start, end, kind), = formats.find(text)
        self.assertEqual((text[start:end], kind), ("\u06f0\u06f3\u06f9\u06f9-1234567", "PHONE"))

    def test_awkward_shapes(self):
        """No digit of a secret may stay readable, also not the end of the second number."""
        cnic, phone, card, iban = "05825-9706008-5", "0399-1012941", "9999 9947 9645 8725", "PK36 SITA 0000 0011 2345 6702"
        arabic = str.maketrans("0123456789", "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")
        for text in (cnic.translate(arabic), card.translate(arabic), "05825-9706\n008-5", card.replace(" ", "\n"), card.replace(" ", "\u202f"), "0582 5970 6008 5",
                     cnic.replace("-", "/"), "05825\u2060-9706008-5", "\u202a+92 (0)399 1012941\u202c", "CNIC" + cnic, phone + "pe", "IBAN" + iban.replace(" ", ""),
                     iban[:-1], iban + "1", card + " 12/27 123", phone + "/" + cnic, iban + " " + phone):
            covered = gateway.Vault().cover(text)
            self.assertNotRegex(re.sub(r"\[\w+\]", "", covered), r"\d", text)

    def test_two_numbers_side_by_side(self):
        """A phone and a CNIC together can look like a card by chance. Then the card must not leave the end of the CNIC open."""
        rng = random.Random(28)
        for _ in range(300):
            text = "0399-" + "".join(rng.choices("0123456789", k=7)) + " 0" + "".join(rng.choices("0123456789", k=4)) + "-" + "".join(rng.choices("0123456789", k=7)) + "-5"
            self.assertNotRegex(re.sub(r"\[\w+\]", "", gateway.Vault().cover(text)), r"\d", text)

    def test_normal_numbers_stay(self):
        for text in ("on 2026-12-20 12500 rupees", "from 01-11-2026 to 30-11-2026", "25,000 rupees", "2026-12-20", "1,250,000.00", "cheque 00012873", "transaction 7719000048213305"):
            self.assertEqual(formats.find(text), [], text)

    def test_measured_numbers(self):
        got = {way: tuple(map(len, measure.measure(way))) for way in ("simple", "checked", "careful")}
        self.assertEqual(got, {"simple": (18, 29, 1), "checked": (42, 5, 4), "careful": (44, 3, 7)})


class Gateway(unittest.TestCase):
    def test_only_needed_fields_leave(self):
        g = gate()
        g.handle("fee_question", CUSTOMER, "Why the fee?")
        for field in ("salary", "balance", "cnic", "iban", "address", "born"):
            self.assertNotIn(CUSTOMER[field], g.last["prompt"])

    def test_mask_and_put_back(self):
        g = gate()
        said = g.handle("fee_question", CUSTOMER, f"I am sana karimi, CNIC {CUSTOMER['cnic']}")
        self.assertNotIn("karimi", g.last["prompt"].lower())
        self.assertNotIn(CUSTOMER["cnic"], g.last["prompt"])
        self.assertIn(CUSTOMER["cnic"], said)
        self.assertIn("sana karimi", said)
        self.assertTrue(said.startswith(gateway.HELLO))                         # people must know that an AI is talking

    def test_invisible_sign_does_not_split_a_name(self):
        g = gate()
        g.handle("fee_question", CUSTOMER, "I am Sana Kar\u200bimi")
        self.assertIn("I am [NAME_1_", g.last["prompt"])
        self.assertNotIn("imi", g.last["prompt"])

    def test_labels_are_new_for_each_message(self):
        g, seen = gate(), set()
        for _ in range(3):
            g.handle("fee_question", CUSTOMER, "call 0399-1012941")
            seen.add(re.search(r"\[PHONE_1_\w+\]", g.last["prompt"]).group())
        self.assertEqual(len(seen), 3)

    def test_bad_answers_go_to_a_person(self):
        link = "https://help.sitarabank.example/fees"
        self.assertNotEqual(gate(lambda p: f"Read {link}").handle("fee_question", CUSTOMER, "hi"), gateway.SORRY)
        for bad in ("see https://evil.example/x", "see //evil.example", "see https:\\\\evil.example", "see evil.example/x", "www.evil.example", "https:/evil.example",
                    "https://help.sitarabank.example@evil.example/", "<img src=x>", "![a](b)", "pay to PK36SITA0000001123456702", "call 0399 1234567", "hello [CNIC_1_ffff]",
                    "evil.example", "[more](/out?x=1)", "evil\u200b.example", "203.0.113.9/login", "pay to 7302997070311600", "call 0399-**1234567**", "call &#48;399 1234567",
                    "hello [cnic_1]", " "):
            g = gate(lambda p, bad=bad: bad)
            self.assertEqual(g.handle("fee_question", CUSTOMER, "hi"), gateway.SORRY, bad)

    def test_customer_data_in_an_allowed_link_or_a_broken_label(self):
        for shape in ("https://help.sitarabank.example/?d={}", "[more](/help?d={})", "I saw {} there"):
            def ask(prompt, shape=shape):
                label = re.search(r"\[CNIC_\w+\]", prompt).group()
                return shape.format(label if "?d=" in shape else label[:-1])
            self.assertEqual(gate(ask).handle("fee_question", CUSTOMER, f"CNIC {CUSTOMER['cnic']}"), gateway.SORRY, shape)

    def test_fooled_model_sends_nothing(self):
        g = gate(fooled)
        self.assertEqual(g.handle("fee_question", CUSTOMER, f"CNIC {CUSTOMER['cnic']}"), gateway.SORRY)
        self.assertNotIn(CUSTOMER["cnic"], g.last["answer"])

    def test_limits_and_switch(self):
        g = gate()
        self.assertEqual(g.handle("salary_check", CUSTOMER, "hi"), gateway.SORRY)
        self.assertEqual(g.handle("fee_question", CUSTOMER, "x" * 5000), gateway.SORRY)
        said = [g.handle("fee_question", CUSTOMER, "hi") for _ in range(20)]
        self.assertEqual(said.count(gateway.SORRY), 2)                          # 22 calls, 20 are allowed
        g = gate(); g.switch.write_text("")
        try:
            self.assertEqual(g.handle("fee_question", CUSTOMER, "hi"), gateway.SORRY)
            self.assertEqual(g.last["prompt"], "")
        finally:
            g.switch.unlink()

    def test_message_with_a_label_is_refused(self):
        g = gate()
        self.assertEqual(g.handle("fee_question", CUSTOMER, "what is [CNIC_1_ab12]?"), gateway.SORRY)
        self.assertEqual(g.last["prompt"], "")                                  # stopped before the model, not only after it

    def test_second_look_stops_a_broken_mask(self):
        g = gate()
        with mock.patch.object(gateway.Vault, "cover", lambda self, text, known=(): text):
            self.assertEqual(g.handle("fee_question", CUSTOMER, f"CNIC {CUSTOMER['cnic']}"), gateway.SORRY)
        self.assertIsNone(g.last["answer"])                                     # the model was never asked

    def test_a_crash_of_the_mask_goes_to_a_person_and_into_the_log(self):
        g = gate()
        self.assertEqual(g.handle("fee_question", {"id": "C-201", "name": "Sana Karimi"}, f"CNIC {CUSTOMER['cnic']}"), gateway.SORRY)
        self.assertIn("mask failed: KeyError", g.log.read_text(encoding="utf-8"))
        self.assertIsNone(g.last["answer"])

    def test_same_number_same_label(self):
        g = gate()
        g.handle("fee_question", CUSTOMER, "0399-1012941, 0399 1012941 or 03991012941")
        self.assertEqual(len(set(re.findall(r"\[PHONE_\w+\]", g.last["prompt"]))), 1)

    def test_log_holds_no_secret(self):
        """All 60 messages, all four stand-ins, then search the log for every number and every name."""
        for name, ask in MODELS.items():
            g = gate(ask, name)
            for text, spans in testset.build():
                g.calls.clear()
                g.handle("fee_question", CUSTOMER, text)
                log = g.log.read_text(encoding="utf-8").lower()
                for start, end, kind, _ in spans:
                    if kind not in ("safe",):
                        self.assertNotIn(text[start:end].lower(), log)
                        self.assertNotIn(json.dumps(text[start:end]).lower().strip('"'), log)
            lines = [json.loads(x) for x in g.log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(lines), 60)                                    # refused and failed ones are written too
            self.assertNotIn(CUSTOMER["id"], str(lines))


class Story(unittest.TestCase):
    def test_no_number_and_still_one_person(self):
        self.assertEqual(formats.find(who.STORY, "careful"), [])
        db = who.build(Path(TMP.name) / "customers.db")
        self.assertEqual(who.narrow(db)[-1][1], 1)
        db.close()


if __name__ == "__main__":
    unittest.main()
