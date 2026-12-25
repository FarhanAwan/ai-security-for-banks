## Lesson 15: payment approval with a one-time code

A code belongs to exactly one payment, one payee and one amount. SQL Server decides, Python makes the code and the message.
Schema `pay` in the database `AIL_DEV_BANKDEF`. Everything is invented, and no message leaves the laptop.

    cd payments/approval
    py -X utf8 attack_wrong.py    # six holes in a version that looks fine
    py -X utf8 guess_hash.py      # why a plain hash of six digits hides nothing
    py -X utf8 service.py         # one payment from start to end
    py -X utf8 attack_right.py    # the same six attacks against the repaired version
    py -X utf8 -m unittest test_approval
    py -X utf8 break_it.py        # takes out one protection at a time (three to six minutes)
    py -X utf8 customers.py       # what a code can't stop

Run one program at a time: each one installs the tables again. The secret key is made on the first run in `code.key`. Git ignores it.

What I learned: a limit of three tries is worth nothing if 50 requests read the counter before the first one moves it. And a customer
who reads the code out defeats every one of these protections. Only a waiting time helped there, and it also stops honest payments.

Known gap, left as an exercise: ten small payments to a new payee are each below the limit. The lesson page has the solution.
