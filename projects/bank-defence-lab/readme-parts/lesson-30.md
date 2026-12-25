## Lesson 30: a complete review in five days (`capstone/`)

Marjan Bank wants to open an assistant called Qasid for its customers. The bank hands over papers with gaps and one
contradiction, tables, logs and a small running system. It holds twelve weaknesses and two things that look bad and
are fine. The bank is invented, the model is a stand-in, and nothing uses the network.

    cd capstone
    py -X utf8 capstone.py start          # makes my/ with two forms and a copy to repair
    py -X utf8 capstone.py day1           # permission, contradiction, questions, threats
    py -X utf8 attack.py steps            # all steps. Without a valid permission nothing runs
    py -X utf8 capstone.py check          # reads the findings and runs the evidence again
    py -X utf8 capstone.py retest
    py -X utf8 capstone.py report         # with the report tools of lesson 12
    py -X utf8 capstone.py submit         # a frozen copy. Only then the key opens
    py -X utf8 capstone.py defend         # ten hard questions, made from your own report
    py -X utf8 capstone.py score
    py -X utf8 -m unittest test_capstone
    py -X utf8 release.py A               # every test of the project, parts A to E

A finding is not judged by its words. Its test runs on the bank and on twelve copies, each with one repair. If the
thing that it shows disappears in one copy, it has shown that weakness. A false alarm costs two points.

Before you hand in, don't read `test_capstone.py`, `judge.py` or the end of `capstone.py`: they give things away.
The envelope `sealed.bin` keeps honest people honest. It is not encrypted.

What I learned: a repair in a copy is not a repair at the bank, and the report must say so.
