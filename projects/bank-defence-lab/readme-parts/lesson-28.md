## Lesson 28: what leaves the bank

One door between the bank and a model. It sends few fields, replaces numbers by labels,
checks the answer, puts the numbers back and writes a log without text. The model is a
stand-in. All numbers are invented.

    cd ai-review/gateway
    py -X utf8 measure.py
    py -X utf8 gateway.py "Why the fee? My CNIC is 05825-9706008-5"
    py -X utf8 gateway.py --model fooled "Why the fee?"
    py -X utf8 who.py
    py -X utf8 -m unittest test_gateway

| Way | Covered | Missed | Wrongly covered |
|---|---|---|---|
| four simple patterns | 18 of 47 | 29 | 1 |
| tidy, shape, check digits | 42 of 47 | 5 | 4 |
| every long number too | 44 of 47 | 3 | 7 |

Known gaps: numbers in words, addresses and e-mail, names in Urdu script, other people's
names, and stories that fit one person.
We wrote both the messages and the patterns, so real messages will do worse.
