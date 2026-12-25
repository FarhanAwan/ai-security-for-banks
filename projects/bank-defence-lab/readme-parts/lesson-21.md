## Lesson 21: two banks, one defender

Two invented banks share the same tables. Row-level security keeps them apart, in SQL
Server and in PostgreSQL. `doors.py` tries 19 ways around it: reading without WHERE,
counting, searching, writing for the other bank, the owner of the tables, the next user
of the same connection.

    py -X utf8 doors.py sqlserver                          # 19 doors as they should be
    py -X utf8 doors.py sqlserver weak/sqlserver-off.sql   # rule off: 12 doors open
    bash postgres.sh doors pin.sql --own-login             # PostgreSQL, inside BankLab
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i door20.sql   # the statistics leak, and its repair

What I learned: a rule on the table forgives a forgotten WHERE, but not a login that
stands above the rule. SQL Server's statistics show values of all banks to everybody who
may SELECT from the table (`door20.sql`), so a program should read views. And a green
test means nothing until I have seen it red.
