## Lesson 2: walls inside one building (`lesson-02/`)

Nine computers on one switch. In the flat version a camera finds every machine in two seconds and sees the open port of the payment database. With a VLAN
per zone it is alone. In BankLab, from the folder `net/`:

    python3 bank.py up --flat && python3 ../lesson-02/walls.py    # red: no wall
    python3 bank.py up        && python3 ../lesson-02/walls.py    # green

`walls.py` gives the camera an address from the staff network for a moment, so a "no" can only come from the switch. It believes the "no" only if the camera
and the desktop both show that they are alive.

`subnet.py` shows an address as 32 bits and works out its network without a library. On Windows, from `lesson-02/`:

    py -X utf8 subnet.py 10.66.45.200/20 10.66.50.1
    py -X utf8 -m unittest test_subnet test_walls test_loop

`loop.py` is a ring of three switches with its own small network. It doesn't need the bank. In BankLab, from the folder `net/`:

    python3 ../lesson-02/loop.py up
    python3 ../lesson-02/loop.py storm              # the ring closed for 2 seconds: one broadcast, 234 copies, no ping comes back
    python3 ../lesson-02/loop.py tree               # spanning tree on: who is the root, which cable rests
    python3 ../lesson-02/loop.py pull               # the good cable dies: about 30 seconds without a network (then: mend)
    python3 ../lesson-02/loop.py laptop             # a laptop claims to be the root (then: laptop --out)
    python3 ../lesson-02/loop.py down

Each cable has a brake (5 ms, 1 Mbit/s), and the storm ends by itself. `loop.py plan` works out the root and the resting cable on paper, on Windows too. Linux
speaks only the old spanning tree (802.1D). Rapid spanning tree was not tried.

What I learned: the dangerous mistake is the quiet one. A camera in the wrong VLAN breaks nothing that people notice, so a test must ask.
