"""Small helpers of this lab: connect, run a .sql file, print a table."""
import os
import re

import pyodbc

pyodbc.pooling = False          # a pooled connection must not carry somebody else's rights to the next user
HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.environ.get("BANKDEF_SQL", "localhost")


def connect(user=None):
    """Open one connection. With `user` it has only the rights of that database user (a user WITHOUT LOGIN)."""
    con = pyodbc.connect(f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE=AIL_DEV_BANKDEF;"
                         "Trusted_Connection=yes", autocommit=True, timeout=30)
    con.timeout = 30
    if user:
        con.execute(f"EXECUTE AS USER = '{user}'")
    return con


def run_sql(text, con=None):
    """Run a script that is cut into parts by GO, as SSMS does."""
    own = con or connect()
    for part in re.split(r"(?mi)^\s*GO\s*$", text):
        if part.strip():
            cur = own.execute(part)
            while cur.nextset(): pass          # to the end: an error in the last line must show up too
    if con is None:
        own.close()


def run_file(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        run_sql(f.read())


def short(ex):
    """The readable part of a SQL Server error."""
    m = re.search(r"\[SQL Server\](.*?) \((\d+)\)", str(ex))
    return f"error {m.group(2)}: {m.group(1)}" if m else str(ex)
