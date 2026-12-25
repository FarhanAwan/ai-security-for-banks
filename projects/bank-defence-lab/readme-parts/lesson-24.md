## Lesson 24: is the AI better than ten rules?

The same 1,500 invented cases, judged by ten plain rules, a small trained model (naive
Bayes, standard library) and the AI analyst of lesson 22. The last 500 are sealed, hold
new kinds of attack, and are opened once.

    py -X utf8 -m sentinel.scorecard.mornings            # review: which wall was missing?
    py -X utf8 -m sentinel.scorecard.score --fails       # the tune part
    py -X utf8 -m sentinel.scorecard.luck                # what a small test hides
    py -X utf8 -m sentinel.scorecard.luck --exams 20     # was our own 0 only luck?
    py -X utf8 -m sentinel.scorecard.score --part check --open-check
    py -X utf8 -m sentinel.scorecard.money --part check  # break-even, prices in prices.json
    py -X utf8 -m sentinel.scorecard.board --new         # one page for the board, or a refusal

**The AI here is a stand-in** (a few lines of Python), so its numbers say nothing about a
real model. Result for the rules: 0 of 47 known attacks closed, 12 of 25 new ones.

What I learned: zero mistakes in my own test told me about my test, not about tomorrow.
