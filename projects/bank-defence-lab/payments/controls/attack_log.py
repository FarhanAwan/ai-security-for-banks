"""An administrator wants one line of the log to disappear.   py -X utf8 attack_log.py

Run story.py first. ctl_dba has CONTROL on the schema ctl. That is less than a real sysadmin, and it is already enough.
"""
import watch
from db import connect, run_file, short

COLUMNS = watch.FIELDS + ", prev_hash, row_hash"
LINE = 9                                     # Bilal changed an approved request


def main():
    run_file("02_controls.sql")
    import contextlib, io, story
    with contextlib.redirect_stdout(io.StringIO()):
        story.main()                         # the same day again, 18 lines
    audit, dba = connect("ctl_audit"), connect("ctl_dba")
    good = watch.read_log(audit)
    kept = [(good[-1].seq, good[-1].row_hash.hex())]            # the auditor has the hash of the last line
    print(f"The log has {len(good)} lines. The hash of line {good[-1].seq} is kept elsewhere.\n")

    def look(kept=kept):
        rows = watch.read_log(audit)
        a, b = watch.check_chain(rows), watch.check_kept(rows, kept)
        print(f"      chain:        {a[0] if a else 'fine'}")
        print(f"      kept hash:    {b[0] if b else 'fine'}")

    def write(rows):
        """Empty the log and fill it again."""
        dba.execute("TRUNCATE TABLE ctl.admin_log")
        cur = dba.cursor()
        cur.executemany(f"INSERT ctl.admin_log ({COLUMNS}) VALUES (?,?,?,?,?,?,?,?,?,?,?)", [tuple(r) for r in rows])

    def again(rows):
        """Number the lines again and calculate every hash again. The recipe is no secret: it stands in the database."""
        class Line: pass
        prev, out = bytes(32), []
        for n, r in enumerate(rows, 1):
            x = Line()
            for f in watch.FIELDS.split(", "): setattr(x, f, getattr(r, f))
            x.seq = n
            h = watch.row_hash(prev, x)
            out.append(tuple(getattr(x, f) for f in watch.FIELDS.split(", ")) + (prev, h))
            prev = h
        return out

    print("1. They change the line")
    try: dba.execute("UPDATE ctl.admin_log SET result = 'changed' WHERE seq = ?", LINE)
    except Exception as ex: print("     ", short(ex))
    dba.execute("DISABLE TRIGGER ctl.log_only_grows ON ctl.admin_log")
    dba.execute("UPDATE ctl.admin_log SET result = 'changed' WHERE seq = ?", LINE)
    dba.execute("ENABLE TRIGGER ctl.log_only_grows ON ctl.admin_log")
    print("      so they switch the trigger off, change the line, and switch it on again")
    look()

    print("2. They take the line out")
    write([r for r in good if r.seq != LINE])
    look()

    print("3. They cut the end off, from this line on")
    write([r for r in good if r.seq < LINE])
    look()

    print("4. They take the line out and calculate the whole chain again")
    write(again([r for r in good if r.seq != LINE]))
    look()

    print("5. The same, but the last hash was kept BEFORE this line was written")
    early = [(good[LINE - 2].seq, good[LINE - 2].row_hash.hex())]
    print(f"      kept: line {early[0][0]}")
    look(early)

    write(good)
    print("\nThe good log is back.")
    look()


if __name__ == "__main__":
    main()
