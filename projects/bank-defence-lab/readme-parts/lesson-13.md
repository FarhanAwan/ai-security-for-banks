<!-- table line: | `detect/` | Windows event log into SQL Server, false-alarm arithmetic, an alarm for failed sign-ins | Windows, Python, SQL Server | -->
## Lesson 13: logs, and an alarm that people still read

`detect/` reads the Windows event log without admin rights, stores six fields per event (no texts, no names) in SQL Server
(`localhost`, database `AIL_DEV_BANKDEF`, schema `detect`) and answers: how far back can we look, what fills the log, what is missing?

    cd detect
    py -X utf8 collect.py                 # about a minute; --hours 1 takes seconds
    py -X utf8 load.py                    # can be repeated, adds only what is new
    sqlcmd -S localhost -E -W -s "|" -i questions.sql
    sqlcmd -S localhost -E -W -s "|" -i tune.sql
    py -X utf8 base_rate.py               # false alarms and budget
    py -X utf8 -m unittest test_detect    # 16 tests; seven of them need SQL Server

What I measured on my own laptop: one event number filled 87% of a log, so it reached back only 3 days. A rule that is right 99% of
the time would give 0.06% real alerts in a bank with 3,600 such computers (the bank is invented, the 435 events a day are real).
Grouping took a noisy rule from 269 alerts a day to 13. The noisy rule had missed all 180 new services.

The events of a real computer stay in `detect/data/`, which is not in git.
