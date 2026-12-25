<!-- table line: | `detect/rules/` | Five rules in Sigma and SQL, tested on a public recording of a real exercise | Windows, Python, SQL Server | -->
## Lesson 14: rules on a real recording

The data: OTRF Security-Datasets (MIT licence), SDWIN-201022042947, recorded in a test network in October 2020. 25,993 events, and the
attacker's own diary as the answer key. Details: `detect/rules/SOURCE.md`.

    cd detect/rules
    py -X utf8 -I fetch.py                # 1.3 MB, checked with SHA-256, nothing is run
    py -X utf8 load_exercise.py           # or --extract: 107 events from this repo, no download
    py -X utf8 score.py                   # Sigma and SQL must agree
    py -X utf8 -m unittest test_rules     # 22 tests, no network, no database

| Rule | Attack | False alarms |
|---|---|---|
| textbook, by IP address | missed | 2 |
| by computer | found | 3 |
| tuned, own limit for one server | found | 0 |
| every service ticket | 5 of 5 | 12 |
| service tickets, RC4 only | 5 of 5 | 0 |

The attack is real. The normal day for the first three rules is invented (303 mistyped passwords). Known gaps: a slow attacker, and one on
the shared server (a second rule covers both in a daily report), and one who stops after four names. The limit was chosen after seeing this recording. 2 of the attacker's 20 steps left no trace, because one computer sent no logs.
`sigma_mini.py` reads only a small part of Sigma. For real work use the official converters.
