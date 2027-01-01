<!-- table line: | `threat/`, `docs/threat-model.md` | Permission, scan, inventory and a threat model that a script checks | Ubuntu 24.04 in WSL2; checks and tests also on Windows | -->

## Lesson 7: think like an attacker

A forgotten test page on the log server opens a way from a staff laptop to the payment program, although the firewall test is green. The folder
`threat/` finds the page by comparing a scan with `bank.yml`, closes the way, and describes it as a threat model: `docs/threat-model.md`. Each step has
a number from MITRE ATT&CK, something that stops it, something that shows it, and an honest state: works, tested or planned.

    cd threat
    python3 ../net/bank.py up
    python3 forgotten.py plant                       # the old page, only until the bank is closed
    python3 scan.py staff1 10.66.20.0/24             # refused unless scope.yml allows it, and every owner said yes
    python3 scan.py logs 10.66.20.0/24
    python3 scan.py logs 10.66.20.0/24 --udp
    python3 inventory.py out/*.xml                   # what runs that nobody listed?
    python3 forgotten.py doors                       # the way; "repair" closes it
    python3 signs.py python3 scan.py staff1 10.66.20.50
    python3 ../net/bank.py down
    python3 threat.py check                          # "build" writes the document
    python3 -m unittest test_threat                  # 47 tests, no network

`sample/` holds our scans of 25 December 2026, so the tests and the comparison also run without the bank. The repair of
`forgotten.py` lives until `bank.py down` or `reload`. The lasting one is in the table:
`python3 ../net/bank.py reload --zones ../lesson-05/zones-tight.csv`. Still open: a line opens its port on every machine of the target zone.
And a rule sees only the address: a taken-over
server in the same zone can take the address of the web server. Against that only a certificate helps.

What I learned: a test can't find a mistake in the list that it was made from.
