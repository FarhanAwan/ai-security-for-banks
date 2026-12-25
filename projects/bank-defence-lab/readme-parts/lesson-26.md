## Lesson 26: when a letter gives orders

A support worker that obeys every order it reads, on purpose. The model is a stand-in, so
this is no claim about a real one. We take its power away step by step and count twice.

    cd ai-review/injection
    py -X utf8 measure.py                 # harm and jobs done, for five versions
    py -X utf8 measure.py --filter        # only a word filter, or only a mark
    py -X utf8 measure.py --yes session   # one yes for everything: the harm is back
    py -X utf8 howsure.py 0 60

| The worker has | Harm | Jobs done |
|---|---|---|
| all tools | 9 of 9 | 10 of 10 |
| + only needed tools | 6 of 9 | 9 of 10 |
| + only proposals (tired approver) | 6 of 9 | 9 of 10 |
| + a yes for exactly one change | 3 of 9 | 9 of 10 |
| + a check before each call | 0 of 9 | 8 of 10 (9 with the mandate) |

Nine cases from three invented sentences: this shows the walls, not a success rate.
