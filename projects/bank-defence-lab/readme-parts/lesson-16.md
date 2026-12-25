## Lesson 16: stolen accounts and mule accounts

A fraud score in SQL Server that always shows two numbers: stolen accounts caught and
honest customers stopped. The data is invented, with a fixed seed, and holds honest people
who do unusual things.

    py -X utf8 make_data.py
    py -X utf8 run.py signs/1_new_device.sql      # and 2 to 6
    py -X utf8 run.py 3_score.sql
    py -X utf8 run.py 4_follow.sql
    py -X utf8 run.py "EXEC score.follow 'SB02193', '2026-12-03 09:00'"
    py -X utf8 run.py 5_hold.sql
    py -X utf8 -m unittest test_scoring

| Level 70 | Stolen caught | Honest stopped |
|---|---|---|
| week for tuning | 36 of 40 | 23 of 2,730 |
| week for checking | 26 of 40 | 20 of 2,695 |

What I learned: the drop from 36 to 26 is the most useful number here. The thieves had
changed (I know, because the generator does it on purpose). All points, levels and times are examples, not advice for a real bank.
