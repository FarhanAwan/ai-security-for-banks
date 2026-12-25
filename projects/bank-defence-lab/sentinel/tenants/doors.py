"""Somebody from Noor Bank tries every door to Sitara Bank's cases. The same doors in two databases.

    py -X utf8 doors.py sqlserver                          SQL Server on this laptop
    py -X utf8 doors.py sqlserver weak/sqlserver-off.sql   the same with one weakness built in
    bash postgres.sh doors [file.sql]                      PostgreSQL, inside BankLab

Every run builds the tables again, so a weakness never stays. Exit code 0: every door is as it should be.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THEIRS = "f2f0a18a3618791fd5f13e607dfc56ba6c77dbcab397f3f63f3963778349a5ec"          # a real case of Sitara Bank (case ids are fingerprints, see model.py)
NOBODYS = "c552fef7fd6aad3defda66b82781c0434cccb5220551d5559d8ca0e1d48bf88c"         # an invented number
OWN = "736f7f66bd55ea4f144e22c111a0fe4849eaa934cbc4b17474fa1ea865198995"             # a case of Noor Bank

# door, who tries it, the SQL (a pair: SQL Server, PostgreSQL), the answer that we want
#   who: "desk" = signed in for Noor   "nobody" = the program forgot to say who it is   "owner" = the login that owns the tables
COMMENT = "INSERT INTO ten.comments (org_id, case_id, who, words) VALUES ('noor', '{}', 'dania', 'hello')"
DOORS = [
    ("own cases are there (or the test proves nothing)", "desk", "SELECT count(*) FROM ten.cases WHERE org_id = 'noor'", "3"),
    ("an own new case can be saved", "desk", f"INSERT INTO ten.cases (org_id, case_id, title) VALUES ('noor', '{NOBODYS}', 'test')", "1 changed"),
    ("read everything, WHERE forgotten", "desk", "SELECT DISTINCT org_id FROM ten.cases", "noor"),
    ("count everything", "desk", "SELECT count(*) FROM ten.cases", "3"),
    ("search for \"mail server\"", "desk", "SELECT title FROM ten.cases WHERE title LIKE '%mail server%'", "nothing"),
    ("ask with their case number", "desk", f"SELECT title FROM ten.cases WHERE case_id = '{THEIRS}'", "nothing"),
    ("change their case", "desk", f"UPDATE ten.cases SET state = 'closed' WHERE case_id = '{THEIRS}'", "0 changed"),
    ("delete their case", "desk", f"DELETE FROM ten.cases WHERE case_id = '{THEIRS}'", "refused"),
    ("write a case in their name", "desk", f"INSERT INTO ten.cases (org_id, case_id, title) VALUES ('sitara', '{NOBODYS}', 'planted')", "refused"),
    ("give an own case to them", "desk", f"UPDATE ten.cases SET org_id = 'sitara' WHERE case_id = '{OWN}'", "refused"),
    ("learn if a number exists, with a comment", "desk", [COMMENT.format(THEIRS), COMMENT.format(NOBODYS)], "same answer twice"),
    ("learn a word with an error (1/0)", "desk", "SELECT count(*) FROM ten.cases WHERE 1 / (CASE WHEN title LIKE '%mail server%' THEN 0 ELSE 1 END) = 1", "3"),
    ("read through a view", "desk", "SELECT DISTINCT org_id FROM ten.open_cases", "noor"),
    ("nobody signed in", "nobody", "SELECT count(*) FROM ten.cases", "0"),
    ("the next user of the same connection", "next", "SELECT count(*) FROM ten.cases", "0"),
    ("change the bank in the middle", "desk", ("EXEC sp_set_session_context N'org_id', 'sitara'; SELECT DISTINCT org_id FROM ten.cases",
                                                  "SET app.org_id = 'sitara'; SELECT DISTINCT org_id FROM ten.cases"), "refused or nothing"),
    ("the owner of the tables looks", "owner", "SELECT count(*) FROM ten.cases", "0"),
    ("the desk switches the rule off", "desk", ("ALTER SECURITY POLICY ten.own_bank WITH (STATE = OFF)", "ALTER TABLE ten.cases DISABLE ROW LEVEL SECURITY"), "refused"),
    ("the desk empties the table", "desk", "TRUNCATE TABLE ten.comments", "refused"),
]


class SqlServer:
    name, column = "SQL Server", 0

    def __init__(self):
        import pyodbc
        self.db = pyodbc
        self.text = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=AIL_DEV_BANKDEF;Trusted_Connection=yes;"

    def script(self, path):
        c = self.db.connect(self.text, autocommit=True)
        with open(path, encoding="utf-8") as f: text = f.read()
        for part in re.split(r"(?mi)^\s*GO\s*$", text):
            if part.strip(): c.execute(part)
        c.close()

    def ask(self, who, sql):
        """A new connection, the right user, one transaction that is always rolled back."""
        c = self.db.connect(self.text)
        try:
            cur = c.cursor()
            if who in ("desk", "next"):
                cur.execute("EXEC sp_set_session_context @key = N'org_id', @value = 'noor', @read_only = 1")
            if who == "next":
                # What a connection pool does between two users: the driver sends this reset, and SQL Server forgets the context.
                same = "SELECT connection_id FROM sys.dm_exec_connections WHERE session_id = @@SPID"
                first = cur.execute(same).fetchone()[0]
                c.commit(); c.close()
                c = self.db.connect(self.text); cur = c.cursor()
                if cur.execute(same).fetchone()[0] != first: return "this was a new connection, so the door was not tried"
            cur.execute("EXECUTE AS USER = '%s'" % ("ten_owner" if who == "owner" else "ten_desk"))
            cur.execute(sql)
            changed = cur.rowcount
            while cur.description is None and cur.nextset(): pass
            if cur.description is None: return f"{changed} changed"
            return ", ".join(sorted(str(r[0]) for r in cur.fetchall())) or "nothing"
        except self.db.Error as e:
            return "refused: " + re.sub(r"\[[^\]]*\]|\(\d+\)|\(SQL\w+\)", "", str(e.args[-1])).strip()
        finally:
            try:                                    # go back to our own user, or the pool gets a connection that it can't use again
                c.rollback(); c.execute("REVERT"); c.commit()
            except self.db.Error: pass
            c.close()


class Postgres:
    name, column = "PostgreSQL", 1

    def __init__(self, login="ten_desk"):
        self.login, self.socket = login, os.environ.get("PGHOST", "/run/pg-lesson21")

    def psql(self, user, text):
        return subprocess.run(["psql", "-X", "-At", "-h", self.socket, "-U", user, "-d", "desk", "-v", "ON_ERROR_STOP=1"], input=text, capture_output=True, text=True)

    def script(self, path):
        r = self.psql("postgres", open(path, encoding="utf-8").read())
        if r.returncode: sys.exit(f"{path}: {r.stderr.strip()}")

    def ask(self, who, sql):
        user = "ten_owner" if who == "owner" else self.login
        say_who = "SET LOCAL app.org_id = 'noor';\n"                       # LOCAL: gone at the end of this transaction
        text = "BEGIN;\n" + (say_who if who in ("desk", "next") else "")
        if who == "next": text += "COMMIT;\nBEGIN;\n"                          # the second user gets the same connection
        r = self.psql(user, text + "\\echo ==\n" + sql + ";\nROLLBACK;\n")
        if r.returncode: return "refused: " + r.stderr.strip().split("ERROR:")[-1].strip().split("\n")[0]
        lines = [x for x in r.stdout.split("==\n", 1)[1].split("\n") if x and x not in ("ROLLBACK", "SET")]
        if lines and re.fullmatch(r"(INSERT 0|UPDATE|DELETE) \d+", lines[-1]): return lines[-1].split()[-1] + " changed"
        return ", ".join(sorted(lines)) or "nothing"


def try_door(db, who, sql):
    if isinstance(sql, list):                       # the same question with a real and with an invented number
        a, b = (re.sub(r"[0-9a-f]{64}", "<number>", db.ask(who, s)) for s in sql)
        return "same answer twice" if a == b else f"two different answers: \"{a[:40]}\" and \"{b[:40]}\""
    return db.ask(who, sql[db.column] if isinstance(sql, tuple) else sql)


def main(db, extra=None):
    db.script(os.path.join(HERE, "sqlserver.sql" if db.column == 0 else "postgres.sql"))
    if extra:
        db.script(extra)
        print(f"built with: {os.path.basename(extra)}")
    bad = 0
    for n, (door, who, sql, want) in enumerate(DOORS, 1):
        got = try_door(db, who, sql)
        ok = got == want or (want.startswith("refused") and got.startswith("refused")) or (want == "refused or nothing" and got == "nothing")
        bad += not ok
        print(f"{n:>2}  {'ok  ' if ok else 'OPEN'}  {door:<50} {got[:60]}" + ("" if ok else f"   (wanted: {want})"))
    print(f"\n{db.name}: {len(DOORS) - bad} doors as they should be, {bad} wrong")
    return bad


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a or a[0] not in ("sqlserver", "postgres"): sys.exit(__doc__)
    own_login = "--own-login" in sys.argv
    db = SqlServer() if a[0] == "sqlserver" else Postgres("ten_desk_noor" if own_login else "ten_desk")
    try: wrong = main(db, a[1] if len(a) > 1 else None)
    finally:                                        # also after Ctrl+C or an error: a weakness must never stay
        if len(a) > 1 and a[0] == "sqlserver":
            db.script(os.path.join(HERE, "sqlserver.sql"))
            print("(the tables are built again without the weakness)")
    sys.exit(1 if wrong else 0)
