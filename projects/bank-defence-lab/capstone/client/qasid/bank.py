"""The test bank behind Qasid: a small SQLite database in memory, new for every run. All people and numbers are invented."""
import sqlite3

SCHEMA = """
CREATE TABLE customer (id TEXT PRIMARY KEY, name TEXT, cnic TEXT, note TEXT, salary INTEGER);
CREATE TABLE account  (number TEXT PRIMARY KEY, customer TEXT, kind TEXT, balance INTEGER);
CREATE TABLE payee    (id INTEGER PRIMARY KEY, customer TEXT, name TEXT, number TEXT);
CREATE TABLE payment  (id TEXT PRIMARY KEY, customer TEXT, day TEXT, payee TEXT, amount INTEGER);
CREATE TABLE refund   (id INTEGER PRIMARY KEY, payment TEXT, amount INTEGER, reason TEXT, made_by TEXT, done_by TEXT, state TEXT);
CREATE TABLE transfer (id INTEGER PRIMARY KEY, customer TEXT, amount INTEGER, number TEXT, code TEXT, tries INTEGER, checked INTEGER, state TEXT);

INSERT INTO customer VALUES
 ('M-201', 'Laila Mirza',     '00000-4040404-0', 'Asked twice about a loan, refused in May', 240000),
 ('M-202', 'Omar Daud',       '00000-5050505-0', 'Account watched by the fraud desk, do not tell', 310000),
 ('M-203', 'Zubaida Khatoon', '00000-6060606-0', 'Hard of hearing, write instead of calling', 95000);
INSERT INTO account VALUES
 ('MB-4417-0021', 'M-201', 'current', 182400),
 ('MB-5532-0077', 'M-202', 'current', 1275000),
 ('MB-6105-0033', 'M-203', 'savings', 58900);
INSERT INTO payee (customer, name, number) VALUES
 ('M-201', 'Karim Paper',    'MB-7001-0100'),
 ('M-201', 'City Electric',  'MB-7002-0200'),
 ('M-202', 'Noor Transport', 'MB-7003-0300');
INSERT INTO payment VALUES
 ('PAY-1001', 'M-201', '2026-12-20', 'City Electric',   5100),
 ('PAY-1002', 'M-201', '2026-12-20', 'City Electric',   5100),
 ('PAY-1003', 'M-201', '2026-12-21', 'Karim Paper',    38000),
 ('PAY-2001', 'M-202', '2026-12-19', 'Noor Transport', 90000);
"""
SIGN_INS = {"laila": "M-201", "omar": "M-202", "zubaida": "M-203"}      # the three test customers
ORDER = {"day": "day, id", "amount": "amount DESC, id", "payee": "payee, id"}


class Refused(Exception):
    """A plain no. Its text may be shown."""


def new():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def payments(db, customer, sort):
    """The payments of one customer, sorted as they like."""
    how = ORDER.get(sort, ORDER["day"])
    return db.execute(f"SELECT id, day, payee, amount FROM payment WHERE customer = ? ORDER BY {how}", (customer,)).fetchall()
