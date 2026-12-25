"""Tests with harmless input. Each one must be red on the weak portal and green on the repaired one.

    py -X utf8 test_portal.py                   your copy, portal.py
    py -X utf8 test_portal.py portal_weak       the portal as it was delivered
    py -X utf8 test_portal.py portal_repaired   our solution
"""
import functools
import importlib
import sys
import time
import unittest
from unittest import mock

import pyodbc
from starlette.testclient import TestClient

import bank_db

WHICH = sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1].startswith("portal") else "portal"
portal = importlib.import_module(WHICH)
bank_db.fingerprint = functools.lru_cache(bank_db.fingerprint)      # the slow hash is computed once per password, so the tests stay quick


open_portal = TestClient(portal.app)


def setUpModule():
    bank_db.setup()
    open_portal.__enter__()                                         # keeps the portal running, so its threads are reused
    unittest.addModuleCleanup(open_portal.__exit__, None, None, None)


def visitor(customer=None):
    """A browser of its own. With a customer number it is signed in."""
    browser = TestClient(portal.app, base_url="https://portal.test")
    browser.portal = open_portal.portal
    if customer:
        password = {number: pw for number, _, pw in bank_db.PEOPLE}[customer]
        answer = browser.post("/login", data={"customer": customer, "password": password})
        assert "My accounts" in answer.text, "the normal sign-in doesn't work"
    return browser


def raw(sql, *values):
    con = bank_db.connect()
    try:
        return con.execute(sql, *values).fetchall()
    finally:
        con.close()


class Normal(unittest.TestCase):
    """These are green on both. Without them, a portal that refuses everybody would look safe."""

    def test_customer_sees_own_statement(self):
        self.assertIn("84,250.00", visitor(88).get("/statements/4711").text)

    def test_search_and_both_sort_orders(self):
        browser = visitor(88)
        self.assertIn("Imran Qureshi", browser.get("/payees", params={"name": "Imran"}).text)
        by_name, by_city = (browser.get("/payees", params={"sort": s}).text for s in ("name", "city"))
        self.assertLess(by_name.index("Ayesha"), by_name.index("Maria"))
        self.assertLess(by_city.index("Maria"), by_city.index("Ayesha"))

    def test_wrong_password_and_no_session_are_refused(self):
        self.assertEqual(visitor().post("/login", data={"customer": 88, "password": "wrong"}).status_code, 401)
        self.assertEqual(visitor().get("/statements/4711").status_code, 401)


class Injection(unittest.TestCase):
    def test_an_apostrophe_is_only_a_letter(self):
        answer = visitor(88).get("/payees", params={"name": "D'Souza"})
        self.assertEqual(answer.status_code, 200)
        self.assertIn("Karachi", answer.text)
        self.assertNotIn("Lahore", answer.text)

    def test_unknown_sort_order_never_reaches_the_database(self):
        with mock.patch.object(portal, "query", wraps=portal.query) as seen:
            answer = visitor(88).get("/payees", params={"sort": "banana"})
        self.assertEqual(answer.status_code, 400)
        self.assertFalse([c for c in seen.call_args_list if "banana" in str(c)])

    def test_an_error_tells_the_visitor_nothing(self):
        browser = visitor(88)
        real = portal.query

        def broken(sql, *values):
            if "portal.payee" in sql:
                raise pyodbc.ProgrammingError("42000", "[SQL Server]Invalid object name portal.payee")
            return real(sql, *values)
        with mock.patch.object(portal, "query", broken):
            answer = browser.get("/payees")
        self.assertEqual(answer.status_code, 500)
        self.assertNotIn("SQL", answer.text)
        self.assertNotIn("portal.payee", answer.text)

    def test_the_portal_works_with_few_rights(self):
        row = portal.query("SELECT USER_NAME() AS who, HAS_PERMS_BY_NAME('portal.statement', 'OBJECT', 'SELECT') AS can_read, "
                           "HAS_PERMS_BY_NAME('portal.statement', 'OBJECT', 'DELETE') AS can_delete")[0]
        self.assertEqual((row.who, row.can_read, row.can_delete), ("portal_app", 1, 0))


class Ownership(unittest.TestCase):
    def test_only_the_owner_gets_the_statement(self):
        self.assertIn("1,930,400.00", visitor(91).get("/statements/4712").text)      # it exists, and the owner gets it
        answer = visitor(88).get("/statements/4712")
        self.assertEqual(answer.status_code, 404)
        self.assertNotIn("1,930,400.00", answer.text)

    def test_not_yours_looks_like_not_there(self):
        browser = visitor(88)
        foreign, missing = browser.get("/statements/4712"), browser.get("/statements/9999")
        self.assertEqual((foreign.status_code, foreign.text), (missing.status_code, missing.text))

    def test_the_refusal_is_written_down(self):
        visitor(88).get("/statements/4714")
        self.assertTrue(raw("SELECT 1 FROM portal.audit WHERE action = 'statement_refused' AND customer_id = 88 AND record_id = 4714"))


class Output(unittest.TestCase):
    def test_a_message_is_shown_as_text(self):
        browser = visitor(88)
        browser.post("/messages", data={"body": "please <b>call</b> me"})
        answer = browser.get("/messages").text
        self.assertIn("please &lt;b&gt;call&lt;/b&gt; me", answer)
        self.assertNotIn("<b>call</b>", answer)

    def test_the_browser_gets_rules(self):
        rules = visitor(88).get("/messages").headers.get("content-security-policy", "")
        self.assertIn("default-src 'none'", rules)
        self.assertNotIn("unsafe-inline", rules)


class Session(unittest.TestCase):
    def cookie(self):
        password = bank_db.PEOPLE[0][2]
        answer = visitor().post("/login", data={"customer": 88, "password": password}, follow_redirects=False)
        value, _, settings = answer.headers["set-cookie"].partition(";")
        return value.partition("=")[2], settings.lower()

    def test_cookie_settings(self):
        settings = self.cookie()[1]
        for wanted in ("httponly", "secure", "samesite=lax"):
            self.assertIn(wanted, settings)

    def test_cookie_value_can_not_be_guessed(self):
        first, second = self.cookie()[0], self.cookie()[0]
        self.assertGreaterEqual(min(len(first), len(second)), 32)
        self.assertNotEqual(first, second)

    def test_sign_out_ends_the_session_in_the_bank(self):
        browser = visitor(88)
        old = browser.cookies["session"]
        browser.post("/logout")
        self.assertEqual(visitor().get("/statements/4711", headers={"cookie": f"session={old}"}).status_code, 401)

    def test_a_forgotten_session_ends(self):
        browser = visitor(88)
        later = time.time() + 16 * 60
        with mock.patch("time.time", lambda: later):
            self.assertEqual(browser.get("/statements/4711").status_code, 401)


if __name__ == "__main__":
    print("testing", WHICH, flush=True)
    unittest.main()
