"""The code service of Sitara Bank: makes a code, ties it to one payment, sends the text, checks the answer.

    py -X utf8 service.py      one payment from start to end

Everything is invented. No message leaves this laptop: the "phone" is a Python list.
"""
import hashlib
import hmac
import json
import os
import secrets

from db import HERE, connect, run_file, short

KEY_FILE = os.path.join(HERE, "code.key")


def load_key():
    """The secret key. It lies outside the database, and git ignores it. A real bank keeps it in a vault or an HSM."""
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "w", encoding="ascii") as f:
            f.write(secrets.token_hex(32))
    with open(KEY_FILE, encoding="ascii") as f:
        return bytes.fromhex(f.read().strip())


def new_code():
    return f"{secrets.randbelow(1_000_000):06d}"


def bind(code, p, key):
    """The keyed hash over the code AND everything the customer is about to approve."""
    what = json.dumps([p.payment_id, p.customer_id, p.from_account, p.to_account, p.to_holder, str(p.amount), p.currency, code])
    return hmac.new(key, what.encode("utf-8"), hashlib.sha256).digest()


def message(code, p):
    """The text comes from the same row as the hash. What will happen stands first, the code last."""
    return (f"Sitara Bank: you PAY {p.currency} {p.amount:,.2f} to {p.to_holder}, account ending {p.to_account[-4:]}. "
            f"Not you? Reply NO. We never ask for this code. Code: {code}")


class Service:
    def __init__(self, con=None, key=None):
        self.con = con or connect("pay_app")
        self.phone = []                             # (code, text) of every message
        self.key = key or load_key()

    def _read(self, customer, payment):
        return self.con.execute("EXEC pay.read_payment ?, ?", customer, payment).fetchone()

    def new_payment(self, customer, from_account, to_account, amount):
        return self.con.execute("EXEC pay.new_payment ?, ?, ?, ?", customer, from_account, to_account, amount).fetchval()

    def send(self, customer, payment):
        p = self._read(customer, payment)
        if p is None:
            return "closed"
        code = new_code()
        result = self.con.execute("EXEC pay.send_code ?, ?, ?", customer, payment, bind(code, p, self.key)).fetchval()
        if result == "sent":                        # first the database says yes, then the message goes out
            self.phone.append((code, message(code, p)))
        return result

    def check(self, customer, payment, code, between=None):
        p = self._read(customer, payment)
        if p is None:
            return "closed"
        digest = bind(code, p, self.key)
        if between:                                 # only for the tests: something happens at the worst moment
            between()
        return self.con.execute("EXEC pay.check_code ?, ?, ?", customer, payment, digest).fetchval()

    def cancel(self, customer, payment):
        return self.con.execute("EXEC pay.cancel_payment ?, ?", customer, payment).fetchval()


MINE, BILL = "PK00SITA0000000000000042", "PK00SITA0000000000001500"
STRANGER, LANDLORD = "PK00SITA0000000000667781", "PK00SITA0000000000223350"


def fill(admin):
    """Invented customers and payees. The bill is an old payee, the other two were added a minute ago."""
    admin.execute("INSERT pay.customer (customer_id, name) VALUES (501, N'Nadia'), (502, N'Karim');"
                  "INSERT pay.payee (customer_id, account, holder, added_at) VALUES "
                  f"(501, '{BILL}', N'City Power', DATEADD(day, -90, SYSUTCDATETIME())),"
                  f"(501, '{STRANGER}', N'R. Traders', DATEADD(minute, -1, SYSUTCDATETIME())),"
                  f"(501, '{LANDLORD}', N'Mr. Aslam', DATEADD(minute, -1, SYSUTCDATETIME())),"
                  f"(502, '{BILL}', N'City Power', DATEADD(day, -90, SYSUTCDATETIME()))")


def main():
    run_file("02_right.sql")
    admin = connect()
    fill(admin)
    s = Service()
    pid = s.new_payment(501, MINE, BILL, 1500)
    print("payment", pid, "is new.  send_code says:", s.send(501, pid))
    code, text = s.phone[-1]
    print("the phone shows:", text)
    print("length:", len(text), "characters")
    r = admin.execute("SELECT * FROM pay.code").fetchone()
    print("the table holds:", r.code_hash.hex()[:24], "...  tries", r.tries)
    wrong = "000000" if code != "000000" else "111111"
    print("a wrong code:", s.check(501, pid, wrong), "  tries now", admin.execute("SELECT tries FROM pay.code").fetchval())
    print("the right code:", s.check(501, pid, code))
    print("the right code again:", s.check(501, pid, code))
    try:
        s.con.execute("SELECT * FROM pay.code")
    except Exception as ex:
        print("the application wants to read the table:", short(ex))


if __name__ == "__main__":
    main()
