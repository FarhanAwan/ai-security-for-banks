"""Puts data/events.jsonl into SQL Server (localhost, AIL_DEV_BANKDEF, schema detect). Run it as often as you like.

    py -X utf8 load.py

A second run adds only what is new. It also says when events were lost between two runs, or when the record numbers begin again.
"""
import json
import os
import re
import sys

import pyodbc

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "data", "events.jsonl")
CONN = "Driver={ODBC Driver 17 for SQL Server};Server=localhost;Database=AIL_DEV_BANKDEF;Trusted_Connection=yes"


def run_script(cur, path):
    with open(path, encoding="utf-8") as f:
        script = f.read()
    for part in re.split(r"(?mi)^\s*GO\s*$", script):
        if part.strip():
            cur.execute(part)


def load(cur, rows):
    """Returns (new rows, warnings)."""
    warnings = []
    cur.execute("CREATE TABLE #new (log_name varchar(20), record_id bigint, utc datetime2(3), source nvarchar(200), event_id int, level_no tinyint)")
    cur.fast_executemany = True
    cur.executemany("INSERT #new VALUES (?, ?, ?, ?, ?, ?)",
                    [(r["log"], r["record"], r["utc"].rstrip("Z").replace("T", " "), r["source"], r["event"], r["level"]) for r in rows])
    for log in sorted({r["log"] for r in rows}):
        mine = [r["record"] for r in rows if r["log"] == log]
        last = cur.execute("SELECT MAX(record_id) FROM detect.event_log WHERE log_name = ? AND utc = (SELECT MAX(utc) FROM detect.event_log WHERE log_name = ?)", log, log).fetchval()
        # A number that we have already, now with another time: this is a second log that began at 1 again.
        twice = cur.execute("SELECT COUNT(*) FROM #new AS n WHERE n.log_name = ? AND n.record_id <= ? AND NOT EXISTS (SELECT 1 FROM detect.event_log AS e "
                            "WHERE e.log_name = n.log_name AND e.record_id = n.record_id AND e.utc = n.utc) AND EXISTS (SELECT 1 FROM detect.event_log AS e "
                            "WHERE e.log_name = n.log_name AND e.record_id = n.record_id)", log, last).fetchval()
        before = cur.execute("SELECT MAX(record_id) FROM detect.event_log WHERE log_name = ? AND record_id <= ?", log, min(mine)).fetchval()
        if last is not None and (twice or max(mine) < last):
            warnings.append(f"{log}: the record numbers begin again. This is a new log file. Find out who replaced the old one.")
        elif before is not None and min(mine) > before + 1:
            warnings.append(f"{log}: {min(mine) - before - 1:,} events between the last run and this one are missing: overwritten, cleared, or not asked for.")
    cur.execute("INSERT detect.event_log SELECT * FROM #new AS n WHERE NOT EXISTS (SELECT 1 FROM detect.event_log AS e "
                "WHERE e.log_name = n.log_name AND e.record_id = n.record_id AND e.utc = n.utc)")
    new = cur.rowcount
    cur.execute("DROP TABLE #new")
    return new, warnings


def main():
    if not os.path.exists(FILE):
        sys.exit("No data/events.jsonl. Run collect.py first.")
    with open(FILE, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    with pyodbc.connect(CONN) as cn:
        cur = cn.cursor()
        run_script(cur, os.path.join(HERE, "schema.sql"))
        new, warnings = load(cur, rows)
    print(f"{len(rows):,} events in the file, {new:,} new, {len(rows) - new:,} already known")
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
