"""Hits, misses and false alarms of each rule, once with Sigma and once with SQL. Both must agree.

    py -X utf8 score.py                               all rules
    py -X utf8 score.py --no-sql                      without SQL Server
    py -X utf8 score.py --tickets my_tickets.yml      your own rule for the tickets
    py -X utf8 score.py --days 20                     false alarms on 20 other invented days
    py -X utf8 score.py --slow 120                    the same attacker, but 120 seconds between two tries
    py -X utf8 score.py --place CALLCENTRE-SRV        the same attacker, but on the shared server

Attack: the real recording. Normal day for the sign-in rules: invented. Normal tickets: the other tickets in the recording.
"""
import argparse
import datetime as dt
import os

import sigma_mini
from load_exercise import HERE, diary, extract, normal

SPRAY = [("1_textbook", "detect.spray(?, 'ip', 10, 900)"), ("2_by_computer", "detect.spray(?, 'computer', 5, 900)"), ("3_tuned", "detect.spray_tuned(?)")]
TICKETS = [("4_tickets_first", "1 = 1"), ("5_tickets", "encryption = '0x17' AND service_name NOT LIKE '%$'")]


def path(name):
    return os.path.join(HERE, "sigma", name if name.endswith(".yml") else name + ".yml")


def changed(rows, slow=0, place=None):
    """The same seven tries, spread out in time or moved to another computer. A change of ours, no longer the recording."""
    out, n = [], 0
    for r in rows:
        if r["event_id"] == 4625:
            r = dict(r, utc=(dt.datetime.fromisoformat(r["utc"]) + dt.timedelta(seconds=slow * n)).isoformat(), workstation=place or r["workstation"])
            n += 1
        out.append(r)
    return out


def spray(name, attack, quiet):
    """(attack found?, number of false alarms, all alerts as a set). Found means: the alert names the computer where the tries came from."""
    a, q = sigma_mini.run(path(name), attack), sigma_mini.run(path(name), quiet)
    guilty = {r["workstation"] for r in attack if r["event_id"] == 4625}
    right = [x for x in a if x["place"] in guilty]
    return bool(right), len(q) + len(a) - len(right), {(x["place"], x["utc"][:19]) for x in a + q}


def tickets(name, rows):
    """(hits, misses, false alarms, lines that rang)"""
    bad = {d["target"] for d in diary() if d["technique"] == "T1558.003"}
    rang = sigma_mini.run(path(name), rows)
    hits = {x["place"] for x in rang} & bad
    return len(hits), len(bad - hits), sum(x["place"] not in bad for x in rang), {x["line_no"] for x in rang}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-sql", action="store_true")
    p.add_argument("--tickets", metavar="FILE", help="a file in the folder sigma")
    p.add_argument("--days", type=int)
    p.add_argument("--slow", type=int, default=0)
    p.add_argument("--place")
    a = p.parse_args()
    if a.tickets:
        hits, misses, false, _ = tickets(a.tickets, extract())
        print(f"{a.tickets}: {hits} hits, {misses} misses, {false} false alarms")
        return
    if a.days:
        print(f"False alarms on {a.days} other invented days: fewest, average, most")
        for name, _ in SPRAY:
            n = [len(sigma_mini.run(path(name), normal(100 + d))) for d in range(a.days)]
            print(f"  {name:17} {min(n)}   {sum(n) / len(n):.1f}   {max(n)}")
        return
    altered = a.slow or a.place
    attack, quiet, cur = changed(extract(), a.slow, a.place), normal(), None
    if not a.no_sql and not altered:
        from load import CONN, pyodbc
        cur = pyodbc.connect(CONN).cursor()
    print("One password on many accounts (T1110.003)" + (", attack changed by us" if altered else ""))
    print(f"  {'rule':17} {'attack found':13} {'false alarms':13} SQL agrees")
    for name, sql in SPRAY:
        found, false, rang = spray(name, attack, quiet)
        same = "not asked"
        if cur:
            same = "yes" if {(r[0], r[1].isoformat()[:19]) for s in ("recording", "invented") for r in cur.execute(f"SELECT place, rang_at FROM {sql}", s).fetchall()} == rang else "NO"
        print(f"  {name:17} {'yes' if found else 'NO':13} {false:<13} {same}")
    if altered:
        return
    print("Stealing service tickets (T1558.003)")
    print(f"  {'rule':17} {'hits':5} {'misses':7} {'false alarms':13} SQL agrees")
    for name, sql in TICKETS:
        hits, misses, false, rang = tickets(name, attack)
        same = "not asked"
        if cur:
            same = "yes" if {r[0] for r in cur.execute(f"SELECT line_no FROM detect.exercise WHERE data_set = 'recording' AND event_id = 4769 AND {sql}")} == rang else "NO"
        print(f"  {name:17} {hits:<5} {misses:<7} {false:<13} {same}")


if __name__ == "__main__":
    main()
