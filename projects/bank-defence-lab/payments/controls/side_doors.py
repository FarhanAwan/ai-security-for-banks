"""Four administrators, each one more careful than the last.   py -X utf8 side_doors.py"""
import contextlib
import io
import os
from types import SimpleNamespace

import story
import watch
from db import HERE, connect

with open(os.path.join(HERE, "03_side_doors.sql"), encoding="utf-8") as f:
    QUESTION = f.read()


def look(audit):
    cur = audit.execute(QUESTION)
    while cur.description is None and cur.nextset(): pass
    rows = cur.fetchall()
    for r in rows: print(f"      FOUND  {r.finding}: {r.what}, {r.facts}")
    if not rows: print("      nothing found")
    return rows


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        story.main()                                  # a clean day
    audit, dba = connect("ctl_audit"), connect("ctl_dba")
    print("Before:")
    look(audit)

    print("1. The quick one: UPDATE on the limit")
    dba.execute("UPDATE ctl.customer_limit SET limit_pkr = 9000000 WHERE account = 'SITA-0042'")
    look(audit)
    dba.execute("UPDATE ctl.customer_limit SET limit_pkr = 200000 WHERE account = 'SITA-0042'")

    print("2. The tidy one: writes a request with Bilal and Hina in it, and then the limit")
    dba.execute("INSERT ctl.request (account, new_limit, reason, made_by, approved_by, approved_at, applied_at) "
                "VALUES ('SITA-0042', 9000000, N'Customer buys a house', 1, 2, SYSUTCDATETIME(), SYSUTCDATETIME());"
                "UPDATE l SET limit_pkr = r.new_limit, request_id = r.request_id FROM ctl.customer_limit l JOIN ctl.request r "
                "ON r.account = l.account WHERE r.reason = N'Customer buys a house'")
    look(audit)
    dba.execute("UPDATE ctl.customer_limit SET limit_pkr = 200000, request_id = 1 WHERE account = 'SITA-0042';"
                "DELETE ctl.request WHERE reason = N'Customer buys a house'")

    print("3. The patient one: plays Bilal, Hina and the night job, each with their own rights")
    owner = connect()                                 # the owner of the database may play anybody
    owner.execute("EXECUTE AS USER = 'ctl_bilal'")
    rid = owner.execute("EXEC ctl.ask 'SITA-0042', 9000000, N'Customer buys a house'").fetchval()
    owner.execute("REVERT; EXECUTE AS USER = 'ctl_hina'")
    owner.execute("EXEC ctl.approve ?, 'SITA-0042', 9000000", rid).fetchval()
    owner.execute("REVERT; EXECUTE AS USER = 'ctl_job'")
    owner.execute("EXEC ctl.apply_request ?", rid).fetchval()
    owner.execute("REVERT")
    print("      limit now", f"{owner.execute('SELECT limit_pkr FROM ctl.customer_limit WHERE account = ?', 'SITA-0042').fetchval():,.0f}")
    look(audit)
    n = audit.execute("SELECT COUNT(DISTINCT person_id) p, COUNT(DISTINCT came_from) c FROM ctl.admin_log").fetchone()
    print(f"      but the log also holds the real login: {n.p} persons, {n.c} real login")

    print("4. The forger: writes the request, the limit AND three lines of the log by hand")
    with contextlib.redirect_stdout(io.StringIO()):
        story.main()                                  # a clean day again. It made new users, so connect again
    audit, dba = connect("ctl_audit"), connect("ctl_dba")
    last = watch.read_log(audit)[-1]
    kept = [(last.seq, last.row_hash.hex())]          # the auditor has the newest hash
    rid = dba.execute("INSERT ctl.request (account, new_limit, reason, made_by, approved_by, approved_at, applied_at) OUTPUT inserted.request_id "
                      "VALUES ('SITA-0042', 9000000, N'Customer buys a house', 1, 2, SYSUTCDATETIME(), SYSUTCDATETIME())").fetchval()
    dba.execute("UPDATE ctl.customer_limit SET limit_pkr = 9000000, request_id = ? WHERE account = 'SITA-0042'", rid)
    for person, action, detail, result in ((1, "ask", "SITA-0042 to 9000000.00: Customer buys a house", "waiting"),
                                           (2, "approve", "saw SITA-0042 to 9000000.00", "approved"), (9, "apply", "", "applied")):
        user = {1: "ctl_bilal", 2: "ctl_hina", 9: "ctl_job"}[person]
        x = SimpleNamespace(seq=last.seq + 1, at=last.at, person_id=person, db_user=user, came_from="SITA\\" + user[4:], action=action,
                            target=f"request {rid}", detail=detail, result=result, prev_hash=last.row_hash)
        x.row_hash = watch.row_hash(x.prev_hash, x)   # the recipe is no secret
        dba.execute(f"INSERT ctl.admin_log ({watch.FIELDS}, prev_hash, row_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?)", *vars(x).values())
        last = x
    look(audit)
    rows = watch.read_log(audit)
    print(f"      chain: {(watch.check_chain(rows) or ['fine'])[0]}, kept hash: {(watch.check_kept(rows, kept) or ['fine'])[0]}")
    print("      real logins in the new lines:", ", ".join(r.came_from for r in rows[-3:]))


if __name__ == "__main__":
    main()
