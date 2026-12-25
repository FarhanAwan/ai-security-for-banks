## Lesson 12: a report that makes people act

Findings of lessons 7 to 11, written so that somebody repairs them. `report/report.py` builds one page for the board and a
technical part, and it refuses a report without evidence, consequence, owner, date, reason or retest, a report that holds a
secret, and a report where everything is critical. Nobody can write "closed": `report/retest.py` runs the same test before and
after the repair and calculates the state.

    cd report
    py -X utf8 stage.py open                # the holes of lessons 9 to 11, as we found them
    py -X utf8 retest.py run F2 F3 F4 F5    # look, and write down what you see
    py -X utf8 stage.py repair portal
    py -X utf8 retest.py run F2
    py -X utf8 retest.py show
    py -X utf8 report.py build              # writes REPORT.md
    py -X utf8 prove.py                     # each refusal, tried once with and once without its check
    py -X utf8 release.py                   # all tests of part B

An example is in `report/sample/REPORT.md`. The bank and its data are invented, the outputs are real.

What I learned: "repaired" is a claim, "tested again" is a fact. One of my repairs worked, and was gone after a restart.
