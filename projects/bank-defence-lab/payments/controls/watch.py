"""The auditor's own check of the log. It does not trust a single line of code inside the database.

    py -X utf8 watch.py            check the chain, and compare it with the hashes that we keep elsewhere
    py -X utf8 watch.py --keep     the same, and if all is well keep the newest hash elsewhere

"Elsewhere" is a folder here. In a bank it is a system that another team owns and that nobody can overwrite.
"""
import csv
import hashlib
import os
import sys

from db import HERE, connect

PLACE = os.path.join(HERE, "elsewhere", "kept_hashes.csv")
FIELDS = "seq, at, person_id, db_user, came_from, action, target, detail, result"


def part(x):
    """One field with its length in front. SQL Server counts UTF-16 letters, so we do too."""
    return "-," if x is None else f"{len(x.encode('utf-16-le')) // 2}:{x},"


def row_hash(prev, r):
    at = r.at.strftime("%Y-%m-%d %H:%M:%S.") + f"{r.at.microsecond // 1000:03d}"
    text = part(str(r.seq)) + part(at) + part(None if r.person_id is None else str(r.person_id))
    for x in (r.db_user, r.came_from, r.action, r.target, r.detail, r.result):
        text += part(x)
    return hashlib.sha256(prev + text.encode("utf-16-le")).digest()


def read_log(con):
    return con.execute(f"SELECT {FIELDS}, prev_hash, row_hash FROM ctl.admin_log ORDER BY seq").fetchall()


def check_chain(rows):
    """Is each row what it was when it was written? Returns a list of problems."""
    prev, out = bytes(32), []
    for n, r in enumerate(rows, 1):
        if r.seq != n:
            return out + [f"row {n} is missing"]
        if r.prev_hash != prev:
            return out + [f"row {n} does not follow row {n - 1}"]
        if row_hash(prev, r) != r.row_hash:
            return out + [f"row {n} was changed"]
        prev = r.row_hash
    return out


def read_kept():
    if not os.path.exists(PLACE):
        return []
    with open(PLACE, encoding="ascii", newline="") as f:
        return [(int(a), b) for a, b in csv.reader(f)]


def check_kept(rows, kept):
    """Is the log of today still the log whose hashes we kept?"""
    now = {r.seq: r.row_hash.hex() for r in rows}
    for seq, h in kept:
        if seq not in now:
            return [f"we kept the hash of row {seq}, but the log ends at row {max(now, default=0)}"]
        if now[seq] != h:
            return [f"row {seq} has another hash than the one we kept: the log was written again"]
    return []


def keep(rows):
    os.makedirs(os.path.dirname(PLACE), exist_ok=True)
    with open(PLACE, "a", encoding="ascii", newline="") as f:
        csv.writer(f).writerow([rows[-1].seq, rows[-1].row_hash.hex()])


def main():
    rows, kept = read_log(connect("ctl_audit")), read_kept()
    a, b = check_chain(rows), check_kept(rows, kept)
    print(f"{len(rows)} rows. Chain: {a[0] if a else 'fine'}")
    print(f"{len(kept)} kept hashes. Compared: {b[0] if b else 'fine' if kept else 'nothing to compare yet'}")
    if "--keep" in sys.argv and not a and not b:
        keep(rows)
        print(f"kept: row {rows[-1].seq}, {rows[-1].row_hash.hex()[:16]}...")
    sys.exit(1 if a or b else 0)


if __name__ == "__main__":
    main()
