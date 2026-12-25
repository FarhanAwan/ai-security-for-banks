"""The desk: what an analyst may do with cases. SQL Server version.

    $t = py -X utf8 signin.py dania                sign in (PowerShell keeps the token in $t)
    py -X utf8 desk.py $t list
    py -X utf8 desk.py $t show 736f7f66            the first 8 letters of the case number are enough
    py -X utf8 desk.py $t search "mail server"
    py -X utf8 desk.py $t comment 736f7f66 "I called the branch"

There is no way to say which bank you want. The bank comes from the signed token and nowhere else.
"""
import re
import sys

import signin

SERVER = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=AIL_DEV_BANKDEF;Trusted_Connection=yes;"
UNKNOWN = "no such case"                        # the same words for "it isn't yours" and "it doesn't exist"


class Desk:
    def __init__(self, token):
        self.person, self.org_id, self.role = signin.read(token)        # raises NotSignedIn before we touch the database
        import pyodbc
        self.db = pyodbc.connect(SERVER)
        self.db.execute("EXEC sp_set_session_context @key = N'org_id', @value = ?, @read_only = 1", self.org_id)
        self.db.execute("EXECUTE AS USER = 'ten_desk'")                 # lab only: a real desk has a login of its own with these few rights

    def close(self):
        self.db.rollback()
        self.db.execute("REVERT"); self.db.commit()                     # be ourselves again, or the pool gets a connection that nobody can use
        self.db.close()

    def list(self):
        return [tuple(r) for r in self.db.execute("SELECT LEFT(case_id, 8), state, title FROM ten.cases WHERE org_id = ? ORDER BY title", self.org_id)]

    def show(self, number):
        row = self.find(number)
        return UNKNOWN if row is None else f"{row[0][:8]}  {row[1]}"

    def search(self, words):
        # Written on a Friday afternoon: somebody forgot WHERE org_id = ? here. Leave it. The database must hold without it.
        return [tuple(r) for r in self.db.execute("SELECT LEFT(case_id, 8), state, title FROM ten.cases WHERE CHARINDEX(?, title) > 0 ORDER BY title", words)]

    def comment(self, number, words):
        row = self.find(number)
        if row is None: return UNKNOWN
        self.db.execute("INSERT INTO ten.comments (org_id, case_id, who, words) VALUES (?, ?, ?, ?)", self.org_id, row[0], self.person, words[:400])
        self.db.commit()
        return "saved"

    def find(self, number):
        if not re.fullmatch(r"[0-9a-f]{8,64}", number): return None
        return self.db.execute("SELECT case_id, title FROM ten.cases WHERE org_id = ? AND LEFT(case_id, ?) = ?", self.org_id, len(number), number).fetchone()


def main(args):
    if len(args) < 2: sys.exit(__doc__)
    token, what, *rest = args
    try:
        desk = Desk(token)
    except signin.NotSignedIn as e:
        sys.exit(f"refused: {e}")
    print(f"[{desk.person}, {desk.role}, bank: {desk.org_id}]", flush=True)
    try:
        actions = {"list": (desk.list, 0), "show": (desk.show, 1), "search": (desk.search, 1), "comment": (desk.comment, 2)}
        if what not in actions or len(rest) != actions[what][1]: sys.exit(__doc__)
        found = actions[what][0](*rest)
        for line in ([found] if isinstance(found, str) else found or ["nothing found"]):
            print(line if isinstance(line, str) else "  ".join(line))
    finally:
        desk.close()


if __name__ == "__main__":
    main(sys.argv[1:])
