"""Maker and checker only on the screen: five ways around it.   py -X utf8 attack_wrong.py"""
from db import connect, run_file


class Screen:
    """The branch program. The rule 'not the same person' is one line of Python."""
    def __init__(self): self.con = connect("ctl_w_branch")

    def log(self, who, what): self.con.execute("INSERT ctl.w_log (who, what) VALUES (?, ?)", who, what)

    def ask(self, login, account, limit):
        rid = self.con.execute("INSERT ctl.w_request (account, new_limit, made_by) OUTPUT inserted.request_id VALUES (?, ?, ?)",
                               account, limit, login).fetchval()
        self.log(login, f"asked {rid}: {account} to {limit:,}")
        return rid

    def approve(self, login, rid):
        if self.con.execute("SELECT made_by FROM ctl.w_request WHERE request_id = ?", rid).fetchval() == login:
            return "refused: same person"
        self.con.execute("UPDATE ctl.w_request SET approved_by = ? WHERE request_id = ?", login, rid)
        self.log(login, f"approved {rid}")
        return "approved"

    def apply(self, rid):
        n = self.con.execute("UPDATE l SET limit_pkr = r.new_limit FROM ctl.w_limit l JOIN ctl.w_request r ON r.account = l.account "
                             "WHERE r.request_id = ? AND r.approved_by IS NOT NULL", rid).rowcount
        return "applied" if n else "nothing to apply"

    def limit(self, account):
        return f"{self.con.execute('SELECT limit_pkr FROM ctl.w_limit WHERE account = ?', account).fetchval():,.0f}"


def main():
    run_file("01_wrong.sql")
    s = Screen()
    print("The screen works:")
    r = s.ask("bilal", "SITA-0042", 5000000)
    print("   bilal asks for 5,000,000, bilal approves ->", s.approve("bilal", r))

    print("1. The same rights, but without the screen")
    side = connect("ctl_w_branch")                         # Excel, SSMS, a script: all of them can do this
    side.execute("UPDATE ctl.w_request SET approved_by = 'bilal' WHERE request_id = ?", r)
    print("   bilal writes his own approval ->", s.apply(r), " limit now", s.limit("SITA-0042"))

    print("2. No request at all")
    side.execute("UPDATE ctl.w_limit SET limit_pkr = 9000000 WHERE account = 'SITA-0042'")
    print("   limit now", s.limit("SITA-0042"))

    print("3. One person, two logins")
    r = s.ask("omar.desk", "SITA-0077", 3000000)
    print("   omar.desk asks, omar.admin approves ->", s.approve("omar.admin", r))

    print("4. The request is changed after the approval")
    r = s.ask("bilal", "SITA-0077", 250000)
    s.approve("hina", r)
    side.execute("UPDATE ctl.w_request SET new_limit = 7000000 WHERE request_id = ?", r)
    print("   hina approved 250,000 ->", s.apply(r), " limit now", s.limit("SITA-0077"))

    print("5. The log")
    n = side.execute("SELECT COUNT(*) FROM ctl.w_log").fetchval()
    side.execute("DELETE ctl.w_log WHERE who = 'bilal'")
    print("   lines before:", n, "  lines after bilal cleaned up:", side.execute("SELECT COUNT(*) FROM ctl.w_log").fetchval())


if __name__ == "__main__":
    main()
