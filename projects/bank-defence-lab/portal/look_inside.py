"""What does SQL Server receive? The same search twice, glued and with parameters. Harmless names only.

    py -X utf8 look_inside.py
Needs VIEW SERVER STATE (you have it on your own SQL Server) to read the plan cache.
"""
import re

import pyodbc

import bank_db

NAMES = ["Imran", "Maria", "D'Souza"]


def attempt(con, title, sql, *values):
    try:
        rows = con.execute(sql, *values).fetchall()
        print(f"  {title:<28} {len(rows)} row(s): {', '.join(str(r[0]) for r in rows) or '-'}")
    except pyodbc.Error as problem:
        code = re.search(r"\((\d+)\) \(SQL", str(problem))
        text = re.search(r"\[SQL Server\](.*?)(?: \(\d+\) \(SQL|$)", str(problem))
        print(f"  {title:<28} error {code.group(1) if code else '?'}: {text.group(1) if text else problem}")


con = bank_db.connect()
mark = "/*look" + str(con.execute("SELECT @@SPID").fetchval()) + "_" + con.execute("SELECT CONVERT(varchar(12), SYSDATETIME(), 114)").fetchval() + "*/"

print("1. Three names, two ways of asking")
for name in NAMES:
    attempt(con, f"glued, {name}", f"SELECT name FROM portal.payee {mark} WHERE customer_id = 88 AND name LIKE '%{name}%'")
for name in NAMES:
    attempt(con, f"parameters, {name}", f"SELECT name FROM portal.payee {mark} WHERE customer_id = ? AND name LIKE '%' + ? + '%'", 88, name)

print("\n2. What SQL Server kept of it (its plan cache)")
kept = con.execute("SELECT s.execution_count AS runs, t.text FROM sys.dm_exec_query_stats s CROSS APPLY sys.dm_exec_sql_text(s.sql_handle) t "
                   "WHERE CHARINDEX(?, t.text) > 0 AND t.text NOT LIKE '%dm_exec%' ORDER BY s.creation_time", mark).fetchall()
for row in kept:
    print(f"  run {row.runs} time(s): {row.text.replace(' ' + mark, '')}")

print("\n3. Where a parameter doesn't work")
attempt(con, "table name as parameter", "SELECT * FROM ?", "portal.payee")
attempt(con, "sort column as parameter", "SELECT name FROM portal.payee WHERE customer_id = 88 ORDER BY ?", "city")

print("\n4. A procedure is no protection if it glues inside")
attempt(con, "find_payee_glued, D'Souza", "EXEC portal.find_payee_glued ?, ?", 88, "D'Souza")
attempt(con, "find_payee_safe, D'Souza", "EXEC portal.find_payee_safe ?, ?", 88, "D'Souza")
con.close()
