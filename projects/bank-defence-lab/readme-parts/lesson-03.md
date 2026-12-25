## Lesson 3: the way between branches (`lesson-03/`)

Three routers (FRRouting, OSPF), two direct lines and a backup line. In BankLab, from the folder `net/`:

    python3 bank.py up --no-firewall             # ping is not on the firewall's list, so it is off for this lesson
    python3 ../lesson-03/failover.py             # cable pulled: 0 to 2 pings lost
    python3 ../lesson-03/failover.py --silent    # line dead in the middle: 3 to 4 seconds
    python3 ../lesson-03/failover.py --silent --hello 5 --dead 20    # 16 to 20 seconds
    python3 bank.py in br1-rtr python3 ../lesson-03/way.py 10.66.20.80

`way.py` chooses a line of the routing table by longest prefix match and compares its answer with Linux. Tests, on Windows, from `lesson-03/`:

    py -X utf8 -m unittest test_lesson03

New in `net/bank.py`: `cut hq-rtr br1-rtr --silent`, a line that dies in the middle while both cards stay up. `mend` repairs both kinds.

What I learned: a failover test with a pulled cable is the easy half. Lines often die silently, and then the dead timer is the outage. And when both lines are
gone, the default route sends internal traffic toward the internet, unless a null route stops it.
