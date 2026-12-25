<!-- table line: | `incident/` | A night at the bank as a game: decide, write it down, keep the evidence | Windows, Python | -->
## Lesson 18: the first hour of the bad day

One hour of a night as a game in the terminal. Log lines arrive in the form of our own labs, some of them harmless, and eight
times somebody must decide. The same number is always the same night, and there are four different stories.

    cd incident
    py -X utf8 game.py --night 36           # against the clock; --fast without it
    py -X utf8 report.py 36                 # what you knew, decided and lost, made only from the game's log
    py -X utf8 report.py 36 --decisions     # the decision log alone, without later knowledge
    py -X utf8 paths.py                     # every possible path in all four nights. Play first, it holds the answers
    py -X utf8 evidence.py take nights/night-36.jsonl --who "Asma" --why "log of the night"
    py -X utf8 message.py --new 36          # first message to a regulator, and --check says no to guesses
    py -X utf8 phones.py                    # who decides, who writes, who talks, and who if nobody answers
    py -X utf8 -m unittest test_incident    # 52 tests, no network, no database
    py -X utf8 break_it.py                  # takes out 25 protections, one at a time
    py -X utf8 release.py                   # all tests of part C (needs SQL Server)

`mixed/` holds five small jobs over lessons 13 to 17.

What I learned: none of the 4,374 paths was the cheapest in all four nights. The answers for the press and for a blackmail mail
were the same every night, so they belong on paper. Limits: the costs are example prices, the checker of the message can't
see that a sentence is false, and the deadlines in `rules.json` name their source but are no legal advice.
