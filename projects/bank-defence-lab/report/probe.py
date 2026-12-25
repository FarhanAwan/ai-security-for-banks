#!/usr/bin/env python3
"""Six small, harmless looks at the systems of lessons 7 to 11. Each one answers: is the hole still open, and does the honest work still run?

    py -X utf8 probe.py record        one look (record, session, way, key, apache)
    python3 probe.py door             this one runs in BankLab, with the bank open

retest.py starts these looks and writes the answers down. A look changes nothing, and it never prints a key or a customer's data.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)


def say(what, answer):
    print(f"{what}: {answer}")


def yes(x):
    return "yes" if x else "no"


def use(folder):
    """The labs keep their helpers in their own folder. Only one of them is needed per look."""
    sys.path.insert(0, os.path.join(LAB, folder))


# ---------------------------------------------------------------- lesson 7: who reaches the payment program?
def door():
    use("net")
    import doors
    import yaml
    with open(os.path.join(LAB, "net", "bank.yml"), encoding="utf-8") as f:
        pay = yaml.safe_load(f)["hosts"]["pay"]["ip"]
    got = {}
    for name in ("web", "logs", "files"):
        got[name] = doors.knock(name, "tcp", pay, 8443)
        if got[name] not in ("open", "silent", "refused"):
            sys.exit(f"the knock from {name} failed ({got[name]}). Is the bank open?")
        say(f"{name} -> pay 8443", got[name])
    others = [n for n in ("logs", "files") if got[n] == "open"]
    say("a server without need reaches the payment program", f"{yes(others)}, {len(others)} of 2")
    say("the web server reaches the payment program", yes(got["web"] == "open"))


# ---------------------------------------------------------------- lesson 9: the supplier's portal
def portal():
    """The portal that stands in run/ (stage.py puts it there), and two invented customers with a browser each."""
    from starlette.testclient import TestClient
    path = os.path.join(HERE, "run", "portal.py")
    if not os.path.exists(path):
        sys.exit("there is no portal in run/. First: py -X utf8 stage.py open")
    use("portal")
    import bank_db
    spec = importlib.util.spec_from_file_location("portal_in_run", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def sign_in(customer):
        browser = TestClient(module.app, base_url="https://portal.test")
        password = {number: pw for number, _, pw in bank_db.PEOPLE}[customer]
        if "My accounts" not in browser.post("/login", data={"customer": customer, "password": password}).text:
            sys.exit("the normal sign-in doesn't work, so this look proves nothing")
        return browser
    return sign_in


def answer_of(browser, number, amount):
    a = browser.get(f"/statements/{number}")
    return f"{a.status_code}, " + ("balance shown [removed]" if amount in a.text else "no balance")


def record():
    sign_in = portal()
    say("the owner opens statement 4712", answer_of(sign_in(91), 4712, "1,930,400.00"))
    say("another customer opens statement 4712", answer_of(sign_in(88), 4712, "1,930,400.00"))


def session():
    browser = portal()(88)
    say("signed in, the customer opens their own statement", answer_of(browser, 4711, "84,250.00"))
    old = browser.cookies.get("session")
    browser.post("/logout")
    browser.cookies.clear()
    a = browser.get("/statements/4711", headers={"Cookie": f"session={old}"})
    say("after sign-out, the old session opens the statement again", yes("84,250.00" in a.text))


# ---------------------------------------------------------------- lesson 10: the way to the directory admins
def way():
    use("identity")
    import ident_db
    import pyodbc
    con = pyodbc.connect(ident_db.CONNECT, timeout=10)
    people = {r.name: r for r in con.execute("SELECT name, steps, road FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND kind = 'person'")}
    staff = [n for n in people if re.fullmatch(r"s\d{3}", n)]
    all_staff = con.execute("SELECT COUNT(*) FROM ident.thing WHERE kind = 'person' AND name LIKE 's[0-9][0-9][0-9]'").fetchval()
    backup = con.execute("SELECT COUNT(*) FROM ident.ways_to('Backup readers', NULL) WHERE name = 'svc-backup'").fetchval()
    behind = con.execute("SELECT COUNT(*) FROM ident.ways_to('svc-backup', NULL) WHERE nr = 1 AND kind = 'person'").fetchval()
    con.close()
    say("an ordinary employee can become directory admin", f"{yes(staff)}, {len(staff)} of {all_staff}")
    if "s122" in people:
        say("the way of s122", people["s122"].road)
    say("the backup account can still read the files", yes(backup))
    say("people who can become the backup account", behind)


# ---------------------------------------------------------------- lesson 8: the scan list
def apache():
    use("vuln")
    import db
    con = db.connect()
    cve = "CVE-2021-44790"
    here = con.execute("SELECT COUNT(DISTINCT f.asset) FROM vuln.finding f JOIN vuln.asset a ON a.asset = f.asset WHERE a.role = 'netbank' AND f.status = 'open'").fetchval()
    hit = con.execute("SELECT COUNT(*) FROM vuln.finding f JOIN vuln.asset a ON a.asset = f.asset WHERE a.role = 'netbank' AND f.cve = ? AND f.status = 'open'", cve).fetchval()
    job = con.execute("SELECT product, cvss, epss, in_kev, reach, loss FROM vuln.job WHERE role = 'netbank' AND cve = ?", cve).fetchone()
    order = db.read_sql(os.path.join("ranking", sorted(f for f in os.listdir(os.path.join(db.HERE, "ranking")) if f.startswith("5_"))[0])).replace("TOP (20)", "TOP (99)")
    rows = con.execute(order)
    names = [c[0] for c in rows.description]
    place = next((i for i, r in enumerate((dict(zip(names, r)) for r in rows), 1) if (r["role"], r["cve"]) == ("netbank", cve)), None)
    con.close()
    say("internet banking servers in the scan list", here)
    say(f"an internet banking server has {cve}", f"{yes(hit)}, {hit} of {here}")
    if job:
        say("details", f"{job.product}, score {job.cvss}, forecast {job.epss:.0%}, KEV {yes(job.in_kev)}, reach {job.reach}, place {place} in our order")


# ---------------------------------------------------------------- lesson 11: the key in the git history
def key():
    use("outside")
    import subprocess
    import cloud_door
    import planted_repo
    old = subprocess.run(["git", "-C", str(planted_repo.PLACE), "show", "f879550:config.py"], capture_output=True, text=True)
    found = re.search(r"kcl_\w{34}", old.stdout)
    if not found:
        sys.exit("the planted repository or its commit f879550 is gone. First: py -X utf8 stage.py open")
    cloud = cloud_door.load()
    from datetime import datetime
    now = datetime.now().timestamp()
    can = cloud_door.may(cloud, found.group(0), "read", "customers/list.csv", now) is None        # asked in memory only, the log on disk stays as it was
    job = any(k["active"] and k["name"] == "night-export" and any(cloud_door.fnmatchcase("write statements/today.csv", r) for r in k["rights"]) for k in cloud["keys"])
    seen = [r for r in cloud["log"] if r[1] == "night-export" and r[2] == "read" and r[4] != cloud_door.BANK and r[0] < "2026-10-13"]
    say("commit f879550 shows the key", "kcl_[removed]")
    say("this old key opens the customer list today", yes(can))
    say("an active key may write the nightly statements", yes(job))
    for t, _, action, thing, source, _ in seen:
        say("in the cloud's log", f"{t} {action} {thing} from {source}, not our address")


HELPERS = (say, yes, use, portal, answer_of)
LOOKS = {"door": door, "record": record, "session": session, "way": way, "apache": apache, "key": key}
# For each look: its lesson, the words that prove the honest work, and the files that it trusts. A new look needs a line here too.
ABOUT = {"door": (7, "the web server reaches the payment program: yes", ["net/doors.py", "net/bank.yml"]),
         "apache": (8, "internet banking servers in the scan list: 2", ["vuln/db.py"]),
         "record": (9, "the owner opens statement 4712: 200", ["portal/bank_db.py"]),
         "session": (9, "opens their own statement: 200", ["portal/bank_db.py"]),
         "way": (10, "the backup account can still read the files: yes", ["identity/paths.sql"]),
         "key": (11, "an active key may write the nightly statements: yes", ["outside/cloud_door.py"])}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in LOOKS:
        sys.exit(__doc__)
    LOOKS[sys.argv[1]]()
