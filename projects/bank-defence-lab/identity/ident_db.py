"""Fill the schema "ident": an invented sign-in log of six days, and an invented directory.

    py -X utf8 ident_db.py          make everything new (always the same data)
"""
import datetime as dt
import os
import random
import re

import pyodbc

CONNECT = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=AIL_DEV_BANKDEF;Trusted_Connection=yes"
HERE = os.path.dirname(os.path.abspath(__file__))
BRANCHES = ["Lahore", "Multan", "Quetta", "Sukkur", "Hyderabad", "Peshawar", "Faisalabad", "Sialkot"]
STAFF = [f"s{n:03d}" for n in range(1, 241)]
DAY = dt.datetime(2026, 12, 21)                 # a Monday, the day with the attacks. The five days before are quiet.


def branch(account):
    return (int(account[1:]) - 1) % len(BRANCHES)


def address(account):
    return f"10.66.{branch(account) + 10}.1"    # a whole branch shows ONE address, that of its router (NAT, lesson 4)


def make_log():
    """Rows (time, source, account, ok, story)."""
    rnd = random.Random(26)
    rows = []

    def add(when, source, account, ok, story="normal"):
        rows.append((when, source, account, ok, story))

    for back in range(5, -1, -1):
        for account in STAFF:
            for hour in rnd.sample(range(8, 18), 3):
                when = DAY - dt.timedelta(days=back) + dt.timedelta(hours=hour, seconds=rnd.randrange(3600))
                if rnd.random() < 0.05:         # an ordinary typing mistake, right the next time
                    add(when - dt.timedelta(seconds=rnd.randrange(10, 60)), address(account), account, 0)
                add(when, address(account), account, 1)
    # one forgetful person after the holidays
    for n in range(8):
        add(DAY + dt.timedelta(hours=8, minutes=20, seconds=45 * n), address("s017"), "s017", 0, "forgetful")
    add(DAY + dt.timedelta(hours=8, minutes=28), address("s017"), "s017", 1, "forgetful")
    # Multan: new passwords since the weekend. 14 people need a second try
    for n, account in enumerate([a for a in STAFF if BRANCHES[branch(a)] == "Multan"][:14]):
        when = DAY + dt.timedelta(hours=9, seconds=35 * n)
        add(when, address(account), account, 0, "monday")
        add(when + dt.timedelta(seconds=50), address(account), account, 1, "monday")
    # somebody hammers on one account
    for n in range(40):
        add(DAY + dt.timedelta(hours=1, seconds=12 * n), "198.51.100.7", "s200", 0, "hammer")
    # spraying: one common password, 180 accounts, 30 minutes, one address. One account has that password
    for n, account in enumerate(rnd.sample(STAFF, 180)):
        add(DAY + dt.timedelta(hours=2, minutes=10, seconds=10 * n), "203.0.113.50", account, int(account == "s122"), "spray")
    # the patient one: 12 addresses in turn, one try every four minutes, all day
    for n, account in enumerate(rnd.sample(STAFF, 200)):
        add(DAY + dt.timedelta(hours=10, minutes=4 * n), f"192.0.2.{10 + n % 12}", account, 0, "slow spray")
    rows.sort()
    return rows


def make_directory():
    """Things (kind, name, tier) and rights (from, how, to, since, reason). Tier 0 is the most powerful floor."""
    things = [("group", "Directory admins", 0), ("computer", "DC1", 0), ("person", "admin-rehan", 0), ("person", "admin-saba", 0),
              ("group", "Server admins", 1), ("person", "srv-imran", 1), ("person", "srv-hina", 1), ("computer", "FILE1", 1),
              ("service", "svc-backup", 1), ("script", "nightly-copy.ps1", 1), ("group", "Backup readers", 1),
              ("group", "All staff", 2), ("group", "Helpdesk", 2), ("group", "Project Falcon", 2)]
    rights = [("admin-rehan", "member of", "Directory admins", "2022-03-01", None),
              ("admin-saba", "member of", "Directory admins", "2024-08-12", None),
              ("Directory admins", "admin on", "DC1", "2019-01-07", None),
              ("DC1", "keeps the passwords of", "Directory admins", "2019-01-07", "the directory itself lives there"),
              ("srv-imran", "member of", "Server admins", "2023-05-02", None), ("srv-hina", "member of", "Server admins", "2025-02-17", None),
              ("Server admins", "admin on", "FILE1", "2019-01-07", None),
              ("FILE1", "keeps the password of", "svc-backup", "2021-06-11", "the backup service runs there"),
              ("nightly-copy.ps1", "runs as", "svc-backup", "2021-06-11", "copies the files at 01:00"),
              ("svc-backup", "member of", "Backup readers", "2021-06-11", "may read every file for the backup"),
              ("svc-backup", "member of", "Directory admins", "2021-06-12", "only for this weekend, restore test"),
              ("All staff", "may change", "nightly-copy.ps1", "2021-09-30", "the folder is on the common share"),
              ("Helpdesk", "may reset password of", "svc-backup", "2023-11-20", "right was given for the whole folder of accounts"),
              ("Helpdesk", "member of", "All staff", "2019-01-07", None)]
    for city in BRANCHES:
        things.append(("group", f"Branch {city}", 2))
        rights.append((f"Branch {city}", "member of", "All staff", "2019-01-07", None))
    rights += [("Project Falcon", "member of", "Branch Lahore", "2024-04-04", None),            # two groups inside each other:
               ("Branch Lahore", "member of", "Project Falcon", "2024-04-05", None)]            # it happens in real directories
    for account in STAFF:
        things.append(("person", account, 2))
        rights.append((account, "member of", f"Branch {BRANCHES[branch(account)]}", "2025-01-06", None))
    rights += [(a, "member of", "Helpdesk", "2025-01-06", None) for a in STAFF[-6:]]
    return things, rights


def run_file(con, name):
    with open(os.path.join(HERE, name), encoding="utf-8") as file:
        for part in re.split(r"(?im)^GO\s*$", file.read()):
            if part.strip():
                con.execute(part)


def setup():
    con = pyodbc.connect(CONNECT, autocommit=True, timeout=5)
    run_file(con, "ident.sql")
    con.autocommit = False                      # one transaction: 5,000 single commits would take minutes
    many = con.cursor()
    many.fast_executemany = True
    log = make_log()
    many.executemany("INSERT ident.signin VALUES (?, ?, ?, ?, ?)", [(n, *row[:4]) for n, row in enumerate(log, 1)])
    many.executemany("INSERT ident.signin_truth VALUES (?, ?)", [(n, row[4]) for n, row in enumerate(log, 1)])
    things, rights = make_directory()
    many.executemany("INSERT ident.thing VALUES (?, ?, ?, ?)", [(n, *t) for n, t in enumerate(things, 1)])
    number = {t[1]: n for n, t in enumerate(things, 1)}
    many.executemany("INSERT ident.can (from_id, how, to_id, since, reason) VALUES (?, ?, ?, ?, ?)",
                     [(number[a], how, number[b], since, reason) for a, how, b, since, reason in rights])
    con.commit()
    con.autocommit = True
    run_file(con, "rules.sql")
    run_file(con, "paths.sql")
    con.close()
    return len(log), len(things), len(rights)


if __name__ == "__main__":
    print("ready: {} sign-ins, {} things, {} rights".format(*setup()))
