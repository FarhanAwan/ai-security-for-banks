<!-- table line: | `endpoint/` | A stolen laptop with real disk encryption, a list of approved programs, and the proof for one of 420 laptops | Windows, Python | -->
## Lesson 31: staff computers and the lost laptop (`endpoint/`)

"All laptops are encrypted" is a sentence. This folder shows what stands behind it.

    cd endpoint
    py -X utf8 disk.py new                            # then: thief, plant, start, encrypt, suspend, resume, recover
    py -X utf8 disk.py states                         # the same theft in seven situations
    py -X utf8 allow.py exercise --moved              # 24 real program starts against two lists of approved programs
    py -X utf8 allow.py month --watch 14              # watch for 14 days, then refuse: who calls?
    py -X utf8 fleet.py make
    py -X utf8 fleet.py claim                         # the easy sum and the honest one
    py -X utf8 fleet.py lost LT-0147 --at 2027-01-14T18:40
    powershell -ExecutionPolicy Bypass -File this_laptop.ps1       # reads six settings of this computer, changes nothing
    py -X utf8 -m unittest test_endpoint              # 40 tests

Real: the encryption (XTS-AES-128 by Windows' own library, compared with a second library) and the program starts (OTRF Security-Datasets, MIT licence, see
`detect/rules/SOURCE.md`). Simulated: the disk is one file, and so are the chip and the memory. The month and the 420 laptops are invented. Nothing is blocked on
the computer that runs it. The slots for the disk key are our own, BitLocker does it in another way.

What I learned: the proof must exist before the loss, and it must live outside the laptop.
