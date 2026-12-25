"""Four questions that a second reader asked after the 16 tests were green. Harmless input, as in test_portal.py.

    py -X utf8 test_harder.py portal            your copy: red until you go further than the page
    py -X utf8 test_harder.py portal_repaired   our solution
"""
import unittest
from unittest import mock

from starlette.testclient import TestClient

from test_portal import WHICH, bank_db, open_portal, portal, raw, setUpModule, visitor      # setUpModule makes the tables new


def calm(customer=None):
    """Like visitor(), but a crash in the portal comes back as an answer with status 500."""
    browser = TestClient(portal.app, base_url="https://portal.test", raise_server_exceptions=False)
    browser.portal = open_portal.portal
    if customer:
        browser.cookies.update(visitor(customer).cookies)
    return browser


def told_too_much(answers):
    return [(what, a.status_code) for what, a in answers if a.status_code >= 500 or "int_parsing" in a.text]


class Harder(unittest.TestCase):
    def test_numbers_that_can_not_be_a_record(self):
        browser, odd = calm(88), ("2147483648", "9" * 30, "abc")
        answers = [("statement " + n[:12], browser.get("/statements/" + n)) for n in odd]
        answers += [("sign in " + n[:12], calm().post("/login", data={"customer": n, "password": "x"})) for n in odd]
        self.assertEqual(told_too_much(answers), [])

    def test_text_that_is_too_long(self):
        browser = calm(88)
        answers = [("long name", browser.get("/payees", params={"name": "x" * 5000})),
                   ("201 emojis", browser.post("/messages", data={"body": "\U0001F600" * 201}))]
        self.assertEqual(told_too_much(answers), [])
        self.assertEqual(raw("SELECT 1 FROM portal.audit WHERE action = 'database_error'"), [])     # no false alarm

    def test_an_unknown_customer_costs_the_same_time(self):
        for customer in (88, 77):                                   # 77 doesn't exist
            with mock.patch.object(bank_db, "fingerprint", wraps=bank_db.fingerprint) as slow:
                self.assertEqual(calm().post("/login", data={"customer": customer, "password": "wrong"}).status_code, 401)
            self.assertEqual(slow.call_count, 1, f"customer {customer}: the slow hash decides how long the answer takes")

    def test_a_new_sign_in_ends_the_old_session(self):
        browser = visitor(88)
        old = browser.cookies["session"]
        browser.post("/login", data={"customer": 88, "password": bank_db.PEOPLE[0][2]})
        self.assertEqual(calm().get("/statements/4711", headers={"cookie": f"session={old}"}).status_code, 401)


if __name__ == "__main__":
    print("testing", WHICH, flush=True)
    unittest.main()
