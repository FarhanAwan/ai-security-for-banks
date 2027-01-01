## Lesson 27: poisoned sources and stolen models

A small classifier for invented complaints. 60 of 730 training rows carry a false label.

    cd ai-review/sources
    py -X utf8 make_data.py
    py -X utf8 poison.py train | gate | sources | repair
    py -X utf8 doors.py approve --author bilal --approver saba
    py -X utf8 doors.py docs
    py -X utf8 privacy.py person | members | copy
    py -X utf8 shelf.py build | ask "question" | check | thief
    py -X utf8 -m unittest test_sources

| Trained on | Average, real mix | QR code fraud found |
|---|---|---|
| all rows | 95.9% | 2 of 45 |
| papers checked | 96.0% | 5 of 45 |
| bad source left out | 97.3% | 34 of 45 |
| bad source labelled again | 97.1% | 41 of 45 |

What I learned: an average can hide a topic that is completely broken. Papers tell you
whom to ask, not what is true. And a confidence number tells more than the answer.

`shelf.py` is the search of an assistant, with a toy embedding that counts pieces of
words. One planted page that repeats the question comes first (0.89 against 0.42). The
approved list keeps it out, when the index is built and again at each search. It does not
help against a wrong page that somebody approved. `thief` gets names and topics back from
the numbers alone. So a vector store needs the same protection as its documents. What real
embedding models give away: Morris and others, arXiv 2310.06816.
