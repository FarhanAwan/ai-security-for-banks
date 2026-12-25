"""A day at the branch: what each person may do, and what the database answers.   py -X utf8 story.py"""
import os

import watch
from db import connect, run_file, short


def person(name):
    con = connect(name)

    def do(sql, *args):
        try:
            cur = con.execute(sql, *args)
            return cur.fetchval() if cur.description else f"{cur.rowcount} row changed"
        except Exception as ex:
            return short(ex)
    return do


def main():
    run_file("02_controls.sql")
    if os.path.exists(watch.PLACE):
        os.remove(watch.PLACE)                      # a new log starts, so the old kept hashes no longer fit
    bilal, hina, omar1, omar2, job = map(person, ("ctl_bilal", "ctl_hina", "ctl_omar_desk", "ctl_omar_admin", "ctl_job"))
    ask, approve = "EXEC ctl.ask ?, ?, ?", "EXEC ctl.approve ?, ?, ?"

    r = bilal(ask, "SITA-0042", 500000, "Customer buys a car, form 118")
    print("1. bilal asks for 500,000: request", r)
    print("   bilal approves:               ", bilal(approve, r, "SITA-0042", 500000))
    print("   bilal writes approved_by = 2: ", bilal("UPDATE ctl.request SET approved_by = 2, approved_at = SYSUTCDATETIME() WHERE request_id = ?", r))
    print("   bilal writes the limit itself:", bilal("UPDATE ctl.customer_limit SET limit_pkr = 500000 WHERE account = 'SITA-0042'"))
    print("   hina approves what she saw:   ", hina(approve, r, "SITA-0042", 500000))

    print("2. bilal changes the approved request to 5,000,000:", bilal("UPDATE ctl.request SET new_limit = 5000000 WHERE request_id = ?", r))
    print("   the night job:", job("EXEC ctl.apply_request ?", r))
    print("   hina still has the old screen, 500,000:", hina(approve, r, "SITA-0042", 500000))

    r2 = bilal(ask, "SITA-0077", 300000, "Customer pays a school, form 119")
    print("3. omar corrects bilal's request", r2, "to 3,000,000:", omar1("UPDATE ctl.request SET new_limit = 3000000 WHERE request_id = ?", r2))
    print("   omar approves it with his second login:", omar2(approve, r2, "SITA-0077", 3000000))

    r3 = bilal(ask, "SITA-0077", 250000, "Customer pays a school, form 120")
    print("4. the normal way, request", str(r3) + ":", hina(approve, r3, "SITA-0077", 250000), "/", job("EXEC ctl.apply_request ?", r3), "/ again:", job("EXEC ctl.apply_request ?", r3))

    print("The log:")
    names = {1: "Bilal", 2: "Hina", 3: "Omar", 9: "Night job"}
    for x in connect("ctl_audit").execute("SELECT seq, person_id, action, target, result, row_hash FROM ctl.admin_log WHERE seq > 6 ORDER BY seq"):
        print(f"   {x.seq:>3}  {names.get(x.person_id, '?'):<10}{x.action:<9}{x.target:<11}{x.result:<22}{x.row_hash.hex()[:12]}...")


if __name__ == "__main__":
    main()
