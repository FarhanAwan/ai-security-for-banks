#!/usr/bin/env python3
"""Puts the holes of lessons 9, 10 and 11 back, or their repairs. You built these repairs yourself; this file only sets them up again.

    py -X utf8 stage.py open                 everything as we found it
    py -X utf8 stage.py repair portal        the portal asks whose statement it is, and ends a session in the bank
    py -X utf8 stage.py repair directory     the backup account is no longer a directory admin
    py -X utf8 stage.py repair key           the lost key is replaced

Your own portal.py from lesson 9 is not touched: the copy for this lesson stands in run/.
The door of lesson 7 is opened and closed in BankLab, with bank.py. The Apache update has no repair here: it is really still open.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
DATABASE = ["sqlcmd", "-S", "localhost", "-E", "-d", "AIL_DEV_BANKDEF", "-b", "-W"]


def py(folder, *words):
    r = subprocess.run([sys.executable, "-X", "utf8", *words], cwd=os.path.join(LAB, folder), capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"{folder}/{words[0]} failed:\n{r.stdout}{r.stderr}")
    return r.stdout


def put_portal(name):
    os.makedirs(os.path.join(HERE, "run"), exist_ok=True)
    shutil.copyfile(os.path.join(LAB, "portal", name), os.path.join(HERE, "run", "portal.py"))


def open_all():
    py("portal", "bank_db.py")
    put_portal("portal_weak.py")
    print("portal:    as the supplier delivered it (a copy in run/)")
    py("identity", "ident_db.py")
    print("directory: the backup account is a directory admin again")
    py("outside", "planted_repo.py")
    py("outside", "cloud_door.py", "reset")
    print("key:       the old key is active again, and the log has its week in October")


def repair(what):
    if what == "portal":
        put_portal("portal_repaired.py")
        print("the repaired portal of lesson 9 now stands in run/")
    elif what == "directory":
        r = subprocess.run([*DATABASE, "-i", os.path.join(LAB, "identity", "cut.sql")], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)
        print("one right is taken away: svc-backup, member of Directory admins")
    elif what == "key":
        py("outside", "cloud_door.py", "rotate", "night-export")          # the new key is shown only once, and nobody needs to see it here
        print("the key night-export is replaced, the old one is switched off")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    if sys.argv[1:] == ["open"]:
        open_all()
    elif len(sys.argv) == 3 and sys.argv[1] == "repair":
        repair(sys.argv[2])
    else:
        sys.exit(__doc__)
