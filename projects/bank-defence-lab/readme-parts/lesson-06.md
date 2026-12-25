## Lesson 6: find the fault (`lesson-06/`)

`fault.py` opens a fresh practice bank and hides one of ten faults. It tells only what a user would say, seals the answer and keeps the time.
In BankLab, from the folder `net/`:

    python3 ../lesson-06/fault.py plant         # a fault that you haven't solved yet
    python3 ../lesson-06/fault.py note "expect: the gateway answers"
    python3 ../lesson-06/fault.py check         # everyday work, all doors, nothing else changed
    python3 ../lesson-06/fault.py report
    python3 ../lesson-06/fault.py explain       # after a green check
    python3 ../lesson-06/prove.py 7             # proves the lab itself (shows the answer)
    py -X utf8 -m unittest test_fault           # on Windows, in lesson-06, without a network

The check does not know the fault. It compares the bank with a picture from before, so a repair that only hides the symptom stays red. A restart
is not accepted either. `faults.py` and `prove.py` hold the answers: open them last.

What I learned: four of the ten faults looked like a broken name service, and only one was. And three of the ten passed my firewall test,
because it never asks for a name, and normally tries one computer per zone.

**Release `bank-defence-v0.1`** ends part A. See `CHANGELOG.md`.
