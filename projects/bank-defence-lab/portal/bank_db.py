"""The database of the practice portal.

    py -X utf8 bank_db.py          make the tables new and fill them with invented people
"""
import hashlib
import os
import re

import pyodbc

pyodbc.pooling = False      # one request, one fresh connection: no rights are left over from the request before
CONNECT = ("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=AIL_DEV_BANKDEF;"
           "Trusted_Connection=yes;APP=sitara-portal")

# Invented customers with invented passwords, only for this lab.
PEOPLE = [(88, "Sana Rafiq", "green-boat-seven-mangoes"), (91, "Kamran Butt", "slow-river-old-lantern")]


def connect():
    return pyodbc.connect(CONNECT, autocommit=True, timeout=5)


def fingerprint(password, salt):
    """A slow, salted hash. Lesson 10 explains every number here."""
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5, dklen=32)


def setup():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "schema.sql"), encoding="utf-8") as file:
        script = file.read()
    # the customers must exist before their statements, so they go in right after the tables
    parts = [p for p in re.split(r"(?im)^GO\s*$", script) if p.strip()]
    con = connect()
    for part in parts:
        if part.lstrip().startswith("INSERT portal.statement"):
            for number, name, password in PEOPLE:
                salt = os.urandom(16)
                con.execute("INSERT portal.customer VALUES (?, ?, ?, ?)", number, name, salt, fingerprint(password, salt))
        con.execute(part)
    counts = {t: con.execute(f"SELECT COUNT(*) FROM portal.{t}").fetchval() for t in ("customer", "statement", "payee", "message")}
    con.close()
    return counts


if __name__ == "__main__":
    print("ready:", setup())
    print("sign in as customer 88 or 91. The invented passwords stand in bank_db.py, in the list PEOPLE.")
