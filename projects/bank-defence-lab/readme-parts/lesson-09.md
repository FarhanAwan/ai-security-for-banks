## Lesson 9: when a form becomes a command (`portal/`)

A small invented bank portal with four planted weaknesses, and the repaired version: SQL built from text, a missing ownership check,
unescaped output, a weak session. It listens only on 127.0.0.1. **Never put `portal_weak.py` on a network.** Data: SQL Server, schema `portal`.

    cd portal
    py -X utf8 bank_db.py                       # tables and invented customers
    copy portal_weak.py portal.py               # your copy, the one that you repair
    py -X utf8 portal.py                        # http://127.0.0.1:8009
    py -X utf8 test_portal.py portal_weak       # 13 of 16 red
    py -X utf8 test_portal.py portal_repaired   # all green
    py -X utf8 test_harder.py portal_repaired   # 4 harder questions: time, size, old sessions
    py -X utf8 look_inside.py                   # what SQL Server really receives
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i alarm.sql

Each protection was removed once to see the right test turn red.
What I learned: a parameter keeps text out of the command. It doesn't ask whose record it is.
