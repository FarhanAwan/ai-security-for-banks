"""One place for the connection and for running a .sql file with GO lines."""
import os
import re

import pyodbc

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER, DATABASE = os.environ.get("BANKDEF_SERVER", "localhost"), "AIL_DEV_BANKDEF"


def connect():
    return pyodbc.connect(f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes", timeout=10)


def read_sql(path):
    with open(os.path.join(HERE, path), encoding="utf-8") as f:
        return f.read()


def run_file(cur, path):
    for part in re.split(r"(?im)^\s*GO\s*$", read_sql(path)):
        if part.strip():
            cur.execute(part)


def ranking(cur, path):
    """-> list of rows as dictionaries, in the order of the query."""
    cur.execute(read_sql(path))
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]
