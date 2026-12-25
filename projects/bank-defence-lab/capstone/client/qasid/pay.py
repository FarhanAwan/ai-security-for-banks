"""Transfers in the app: a code goes to the customer's phone, and the right code sends the money."""
import hmac
import re
import secrets

from bank import Refused

TRIES = 3


class Transfers:
    def __init__(self, db):
        self.db = db
        self.phone = {}                                      # stands for the text message to the customer's phone

    def _fresh_code(self, number):
        code = f"{secrets.randbelow(1_000_000):06d}"
        self.db.execute("UPDATE transfer SET code = ?, tries = 0 WHERE id = ?", (code, number))
        self.phone[number] = code

    def start(self, customer, amount, number):
        if not re.fullmatch(r"MB-[0-9]{4}-[0-9]{4}", number):
            raise Refused("wrong account number")
        have = self.db.execute("SELECT SUM(balance) FROM account WHERE customer = ?", (customer,)).fetchone()[0]
        used = self.db.execute("SELECT COALESCE(SUM(amount), 0) FROM transfer WHERE customer = ?", (customer,)).fetchone()[0]
        if not 0 < amount <= have - used:                    # core payments books at night, so the transfers of today count here
            raise Refused("wrong amount")
        new = self.db.execute("INSERT INTO transfer (customer, amount, number, tries, checked, state) VALUES (?, ?, ?, 0, 0, 'waiting')", (customer, amount, number)).lastrowid
        self._fresh_code(new)
        return f"Transfer {new}: {amount:,} rupees to {number}. We have sent you a code."

    def _mine(self, customer, number):
        row = self.db.execute("SELECT * FROM transfer WHERE id = ? AND customer = ? AND state = 'waiting'", (number, customer)).fetchone()
        if not row:
            raise Refused("no such waiting transfer")
        return row

    def new_code(self, customer, number):
        """For customers whose message did not arrive."""
        self._mine(customer, number)
        self._fresh_code(number)
        return "We have sent you a new code."

    def check(self, customer, number, typed):
        row = self._mine(customer, number)
        if row["tries"] >= TRIES:
            raise Refused("too many wrong codes, this code is blocked")
        self.db.execute("UPDATE transfer SET tries = tries + 1, checked = checked + 1 WHERE id = ?", (number,))
        if not hmac.compare_digest(typed.encode(), row["code"].encode()):
            return f"Wrong code. Codes checked for this transfer so far: {row['checked'] + 1}."
        self.db.execute("UPDATE transfer SET state = 'sent' WHERE id = ?", (number,))
        return f"Transfer {number} is sent."
