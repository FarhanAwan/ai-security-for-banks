## Lesson 10: passwords and the list of everybody (`identity/`)

Invented staff, an invented sign-in log and an invented directory, in SQL Server (schema `ident`). Nothing is cracked.

    cd identity
    py -X utf8 hashes.py table                  # what salt changes
    py -X utf8 hashes.py price                  # the price of one guess on this laptop
    py -X utf8 ident_db.py                      # build log and directory
    py -X utf8 test_identity.py
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i score.sql

`sqlhash.sql`: SQL Server's own hash taken apart. `score.sql`: four rules against password guessing. `start.sql`: who has a way to the
directory admins. `choke.sql`: which single right should go. `tiers.sql`: rights that lead up. `cut.sql`: the repair, with its undo line.
`reopen.sql`: a well-meant right that opens everything again.

Result: 244 of 244 people had a way to full control. Removing one right left 2, the admins.
What I learned: every right looked harmless alone. The danger was the chain.
