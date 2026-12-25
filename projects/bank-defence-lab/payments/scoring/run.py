"""Run a .sql file or one line of SQL against the practice database and print small tables. SSMS works just as well.

    py -X utf8 run.py signs/1_new_device.sql
    py -X utf8 run.py "EXEC score.at_level 70"
"""
import sys
from pathlib import Path

from make_data import connect, run_file


def show(cursor):
    while True:
        if cursor.description:
            rows = [["" if v is None else f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v) for v in r] for r in cursor.fetchall()]
            head = [d[0] for d in cursor.description]
            wide = [max(map(len, col)) for col in zip(head, *rows)]
            right = [all(r[i][:1].isdigit() for r in rows) and "-" not in "".join(r[i] for r in rows) for i in range(len(head))]
            for r in [head] + rows:
                print("  " + "  ".join(v.rjust(w) if g else v.ljust(w) for v, w, g in zip(r, wide, right)).rstrip())
            print()
        if not cursor.nextset():
            return


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    with connect() as db:
        c = db.cursor()
        try:
            if sys.argv[1].lower().endswith(".sql"):
                for part in run_file(c, Path(sys.argv[1])):
                    show(part)
            else:
                show(c.execute(sys.argv[1]))
        except Exception as problem:
            raise SystemExit(f"  SQL Server says: {str(problem.args[-1])[:400]}")
        db.commit()
