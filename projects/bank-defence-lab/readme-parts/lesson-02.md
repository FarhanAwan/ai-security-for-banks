## Lesson 2: walls inside one building (`lesson-02/`)

Nine computers on one switch. In the flat version a camera finds every machine in two seconds and sees the open port of the payment database. With a VLAN
per zone it is alone. In BankLab, from the folder `net/`:

    python3 bank.py up --flat && python3 ../lesson-02/walls.py    # red: no wall
    python3 bank.py up        && python3 ../lesson-02/walls.py    # green

`walls.py` gives the camera an address from the staff network for a moment, so a "no" can only come from the switch. It believes the "no" only if the camera
and the desktop both show that they are alive.

`subnet.py` shows an address as 32 bits and works out its network without a library. On Windows, from `lesson-02/`:

    py -X utf8 subnet.py 10.66.45.200/20 10.66.50.1
    py -X utf8 -m unittest test_subnet test_walls

What I learned: the dangerous mistake is the quiet one. A camera in the wrong VLAN breaks nothing that people notice, so a test must ask.
