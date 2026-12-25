## Lesson 17: controls against misuse from inside

Schema `ctl` in the database `AIL_DEV_BANKDEF`. All people are database users without a login, and the programs play them with `EXECUTE AS`.

    cd payments/controls
    py -X utf8 attack_wrong.py    # the rule lives only on the screen
    py -X utf8 story.py           # the same day with the rules in the database
    py -X utf8 watch.py --keep    # check the log from outside, keep its last hash "elsewhere" (a folder in this lab)
    py -X utf8 attack_log.py      # five ways to hide one line
    py -X utf8 side_doors.py      # changes without a request
    py -X utf8 -m unittest test_controls
    py -X utf8 break_it.py        # takes out one control at a time (some minutes)

Run one program at a time: each one installs the tables again.

What I learned: the owner of a database can't be stopped from inside it. A chain shows a changed line. Only a hash that somebody else keeps
shows a log that was written again. Limits: somebody who plays both people with `EXECUTE AS` is visible only by the real login,
an administrator who adds false lines with right hashes is not visible in the database at all, and tries that
fail because of a missing right are not in this log (SQL Server Audit would show them).
