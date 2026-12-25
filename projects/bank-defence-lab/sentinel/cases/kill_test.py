"""Kill a real worker process again and again, and compare the result with a worker that nobody disturbed.

    py -X utf8 -m sentinel.cases.kill_test
"""
import os
import random
import subprocess
import sys
import time

from sentinel.cases.worker import work
from sentinel.door.door import run
from sentinel.door.hostile import CLOCK, SAMPLES
from sentinel.model import HERE, open_db, parse

PATH = os.path.join(HERE, "data", "kill.db")


def fill(path):
    db = open_db(path)
    with open(SAMPLES, "rb") as f: run(db, f, "suricata-hq", parse(CLOCK))
    return db


def result(db):
    return [tuple(r) for r in db.execute("SELECT * FROM cases ORDER BY case_id")], [tuple(r) for r in db.execute("SELECT * FROM case_alerts ORDER BY case_id, alert_id")]


def main(seed=1):
    calm = fill(":memory:"); work(calm, "sitara")
    for end in ("", "-wal", "-shm"):
        if os.path.exists(PATH + end): os.remove(PATH + end)
    db, chance, kills = fill(PATH), random.Random(seed), 0
    left = lambda: db.execute("SELECT count(*) FROM queue WHERE state = 'new'").fetchone()[0]
    while left():
        p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "sentinel.cases.worker", "--db", PATH, "--slow", "0.01"],
                             cwd=os.path.dirname(HERE), stdout=subprocess.PIPE, text=True)
        p.stdout.readline()                         # it works now
        time.sleep(chance.uniform(0.3, 1.5))
        if p.poll() is None: p.kill(); kills += 1
        p.communicate()
        lent = db.execute("SELECT count(*) FROM queue WHERE state = 'taken'").fetchone()[0]
        print(f"kill {kills}: {left()} jobs new, {lent} on loan to a dead worker", flush=True)
    print("the last worker may finish, and waits for the loans of the dead ones ...", flush=True)
    work(db, "sitara")
    twice = db.execute("SELECT count(*) FROM queue WHERE tries > 1").fetchone()[0]
    same = result(db) == result(calm)
    print(f"{kills} kills, {twice} jobs taken twice, {db.execute('SELECT count(*) FROM cases').fetchone()[0]} cases. Same as without kills: {'YES' if same else 'NO'}")
    db.close()
    return same


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
