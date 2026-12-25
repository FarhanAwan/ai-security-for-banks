## Lesson 5: who may talk to whom, and how do I prove it? (`net/zones.csv`, `lesson-05/`)

`zones.csv` holds one line per door, with a business reason. `bank.py` turns it into nftables rules with default deny. Two checks answer two questions:

    python3 bank.py test                                            # does the firewall do what the table says?
    python3 bank.py test --all                                      # the same, but every computer knocks, not one per zone
    py -X utf8 check_zones.py                                       # should the table say that? (in lesson-05, no network)
    python3 bank.py reload --zones my-zones.csv                     # load another table without a restart; without --zones: back to normal
    python3 ../lesson-05/old_connection.py                          # a closed door stays open for old connections
    python3 bank.py in hq-rtr tcpdump -n -q -i nflog:5              # listen to the refused packets
    py -X utf8 -m unittest test_check_zones

The optional column `only_from` narrows a door to one machine: `lesson-05/zones-tight.csv` lets only the web server reach the payment program. The
default table keeps the wide line on purpose, lesson 7 uses it. A table with an unclear line (unknown machine, quotation mark, missing column) is
refused, and the old rules stay.

`never.csv` lists 17 ways that must never open. It belongs to security, not to the people who open doors.

What I learned: silence proves nothing. A dead server, a pulled cable and a good firewall look the same from outside, so the test first proves that
somebody is alive behind the door. And a green test is only as good as the table that it compares with.
