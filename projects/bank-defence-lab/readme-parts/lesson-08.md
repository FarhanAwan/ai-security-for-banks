<!-- table line: | `vuln/` | Ranks 503 findings with real public lists (CVSS, EPSS, KEV) and the bank's own reach and loss | Windows, SQL Server | -->

## Lesson 8: five hundred holes, time for twenty

The folder `vuln/` ranks 503 findings of an invented bank with real public data: CVSS scores (NVD), the EPSS forecast (FIRST) and the KEV list (CISA,
CC0 1.0). Only 9 of the first 20 jobs by score are still in the list after reach, proven use and loss are taken into account.

    cd vuln
    py -X utf8 fetch.py                # optional: today's lists, 5 MB, into data/ (not in git)
    py -X utf8 load.py                 # the complete lists: one to two minutes
    py -X utf8 load.py --extract       # or without the internet: our own 44 CVE numbers, as of 24 December 2026
    py -X utf8 compare.py              # five orders side by side; "compare.py 5" shows the last one
    py -X utf8 -m unittest test_vuln   # 16 tests

It needs SQL Server on `localhost` (or set `BANKDEF_SERVER`) with the database `AIL_DEV_BANKDEF`; everything stays in the schema `vuln`. The machines
are invented (`make_bank.py`), the CVE numbers and lists are real. This use of the KEV data doesn't mean that CISA supports the project.

What I learned: a machine without an owner must not disappear from the list, and an unknown reach counts as reachable.
