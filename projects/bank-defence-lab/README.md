# bank-defence-lab

The defence of a small invented bank, built step by step: from the first packet to an AI that asks a person before it acts.
It is the project of a 31-lesson course, "AI security for banks". Every name, address and account is invented.

**Rules:** only our own practice bank is tested. It has no way to the internet. Every attack ends with a repair, a test and an alarm rule.

**How it was made:** Claude built the examples and a second Claude attacked them; what was found is in the lessons under "What went wrong".
The learner goes through it lesson by lesson: runs it, breaks it, repairs it and explains it.

## What is here

| Folder | What it does | Runs on |
|---|---|---|
| `lesson-01/` | One web page, byte by byte: DNS, TCP, TLS, by hand | Windows, Python only |
| `net/` | The practice bank: 17 machines, three routers, a switch with VLANs, a firewall, all in one small Linux | Ubuntu 24.04 in WSL2 |
| `lesson-02/` to `lesson-05/` | Tests for the network: walls, a cut line, a false DHCP server, the firewall table | Ubuntu, Python |
| `lesson-06/` | Hides one of ten faults in the practice bank; you find it against the clock | Ubuntu, Python |
| `threat/`, `docs/` | A map of the ways to the payment system, a scan that keeps to its permission, the threat model | Ubuntu, Python |
| `vuln/` | Ranks 503 findings with real public lists (score, forecast, known attacks) and the bank's own reach and loss | SQL Server, Python |
| `portal/` | A web portal with holes, the repaired one, and the same tests for both | Windows, Python |
| `identity/` | Weak passwords, signs of guessing, hidden ways to full control | SQL Server, Python |
| `outside/` | Mail records, keys in git history, other people's packages | Windows, Python |
| `report/` | A report that is refused when nobody could act on it, and the retest | Windows, Python |
| `detect/` | Windows event log into SQL Server, false-alarm arithmetic, an alarm for failed sign-ins | Windows, Python, SQL Server |
| `detect/rules/` | Five rules in Sigma and SQL, tested on a public recording of a real exercise | Windows, Python, SQL Server |
| `payments/approval/` | A one-time code that is good for exactly one payment | SQL Server, Python |
| `payments/scoring/` | Signs of stolen accounts and mule accounts, and what holding a payment costs | SQL Server, Python |
| `payments/controls/` | Two people for one change, and a log that shows when it was changed | SQL Server, Python |
| `incident/` | A night at the bank as a game: decide, write it down, keep the evidence | Windows, Python |
| `sentinel/` | The AI defender: door for alerts, cases, two banks apart, an analyst with evidence, a signed yes for one action | Python, SQLite, SQL Server, PostgreSQL, Ubuntu |
| `ai-review/` | The bank's own AI attacked and defended: chatbot, letters that give orders, poisoned sources, a gateway, a red team in the build | Windows, Python |
| `capstone/` | A complete AI security review of an invented bank | Windows, Python |
| `endpoint/` | A stolen laptop with real disk encryption, a list of approved programs, and the proof for one of 420 laptops | Windows, Python |

Models are stand-ins in every test: they answer the way we tell them, often the way an attacker wants. A real model needs its own switch.

## The practice bank

Once, to install the packages (about 1.5 GB on disk):

    wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net/setup.sh"

Then:

    wsl -d BankLab
    cd "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net"
    python3 bank.py up          # open the bank: about 10 seconds
    python3 bank.py status
    python3 bank.py test        # every allowed door must open, every other one must be closed
    python3 bank.py down        # stop everything at once

`bank.yml` describes the machines, `zones.csv` says who may talk to whom, and why. The firewall is made from that table. The door test first asks
each program on its own machine whether it is alive: a dead server must not look like a good firewall.

## Lesson 1: what really crosses the wire

`wire.py` opens one web page and shows every step: a DNS question built by hand, the TCP connection, the readable name in the first TLS message, the
certificate check and the encrypted request. Python standard library only.

    py -X utf8 wire.py            # the whole trip
    py -X utf8 wire.py --plain    # the same without encryption
    py -X utf8 -m unittest test_wire

What I learned: HTTPS hides the page, not the name of the site. And a failed certificate check is a question to answer, not an error to silence.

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

## Lesson 3: the way between branches (`lesson-03/`)

Three routers (FRRouting, OSPF), two direct lines and a backup line. In BankLab, from the folder `net/`:

    python3 bank.py up --no-firewall             # ping is not on the firewall's list, so it is off for this lesson
    python3 ../lesson-03/failover.py             # cable pulled: 0 to 2 pings lost
    python3 ../lesson-03/failover.py --silent    # line dead in the middle: 3 to 4 seconds
    python3 ../lesson-03/failover.py --silent --hello 5 --dead 20    # 16 to 20 seconds
    python3 bank.py in br1-rtr python3 ../lesson-03/way.py 10.66.20.80

`way.py` chooses a line of the routing table by longest prefix match and compares its answer with Linux.

A typed spare route (a second static route with a worse number), and a comparison of routing tables:

    python3 ../lesson-03/spare.py                # silent line, nobody tests the far end: the spare never takes over
    python3 ../lesson-03/spare.py --watch        # a ping over the main line only: 3.3 to 3.7 seconds, then the spare
    python3 bank.py in hq-rtr python3 ../lesson-03/changes.py save /tmp/hq-good.txt
    python3 bank.py in hq-rtr python3 ../lesson-03/changes.py compare /tmp/hq-good.txt

`spare.py` needs `bank.py up --no-routing --no-firewall` and the typed routes of Lesson 3, Task 2. Its watcher is a small stand-in for what real routers do with
IP SLA and `track` (Cisco) or BFD (FRRouting from 8.5). `changes.py` shows each line that is gone or new, and where its addresses go now. It can't say if a change
was allowed. Save the table when OSPF has settled.

26 tests, on Windows, from `lesson-03/`:

    py -X utf8 -m unittest test_lesson03

New in `net/bank.py`: `cut hq-rtr br1-rtr --silent`, a line that dies in the middle while both cards stay up. `mend` repairs both kinds.

What I learned: a failover test with a pulled cable is the easy half. Lines often die silently, and then the dead timer is the outage. And when both lines are
gone, the default route sends internal traffic toward the internet, unless a null route stops it. A typed spare route sleeps through a silent line, unless
something tests the far end.

## Lesson 4: who gives a laptop its address? (`lesson-04/`)

A laptop believes the first DHCP answer. `dhcp.py` shows the four messages, and `who` counts every address server in a network. The switch of the
practice bank accepts DHCP answers only from its uplink (nftables, family netdev, at each socket).

    wsl -d BankLab
    cd "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net"
    python3 bank.py up
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py ask                          # the four messages
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py who --trusted 10.66.10.1     # code 1 if a stranger gives out addresses
    python3 ../lesson-04/check_guard.py                                                 # a false server must speak, and must not be heard
    python3 bank.py guard off                                                           # now the same test turns red
    python3 ../lesson-04/check_names.py                                                 # can every zone look up a name?
    py -X utf8 -m unittest test_dhcp                                                    # on Windows, in lesson-04, without a network

`false_server.py` runs only inside the practice computer `staff2`. It passes nothing on and stores nothing.

What I learned: a rule must look at something that the liar can't choose. My first version looked at the sender's port and was easy to get around.
`who` had the same fault: it believed the
server number that an offer claims. Now the same number from two cards is an alarm too. And NAT is not a firewall: with the rules off, a stranger opened an inside page.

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

## Lesson 8: five hundred holes, time for twenty

The folder `vuln/` ranks 503 findings of an invented bank with real public data: CVSS scores (NVD), the EPSS forecast (FIRST) and the KEV list (CISA,
CC0 1.0). Only 9 of the first 20 jobs by score are still in the list after reach, proven use and loss are taken into account.

    cd vuln
    py -X utf8 fetch.py                # optional: today's lists, 5 MB, into data/ (not in git)
    py -X utf8 load.py                 # the complete lists: one to two minutes
    py -X utf8 load.py --extract       # or without the internet: our own 44 CVE numbers, as of 24 December 2026
    py -X utf8 compare.py              # five orders side by side; "compare.py 5" shows the last one
    py -X utf8 -m unittest test_vuln   # 16 tests

It needs SQL Server on `localhost` (or set `BANKDEF_SERVER`) with the database `AIL_DEV_BANKDEF`; everything stays in the schema `vuln`. The machines
are invented (`make_bank.py`), the CVE numbers and lists are real. This use of the KEV data doesn't mean that CISA supports the project.

What I learned: a machine without an owner must not disappear from the list, and an unknown reach counts as reachable.

## Lesson 9: when a form becomes a command (`portal/`)

A small invented bank portal with four planted weaknesses, and the repaired version: SQL built from text, a missing ownership check,
unescaped output, a weak session. It listens only on 127.0.0.1. **Never put `portal_weak.py` on a network.** Data: SQL Server, schema `portal`.

    cd portal
    py -X utf8 bank_db.py                       # tables and invented customers
    copy portal_weak.py portal.py               # your copy, the one that you repair
    py -X utf8 portal.py                        # http://127.0.0.1:8009
    py -X utf8 test_portal.py portal_weak       # 13 of 16 red
    py -X utf8 test_portal.py portal_repaired   # all green
    py -X utf8 test_harder.py portal_repaired   # 4 harder questions: time, size, old sessions
    py -X utf8 look_inside.py                   # what SQL Server really receives
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i alarm.sql

Each protection was removed once to see the right test turn red.
What I learned: a parameter keeps text out of the command. It doesn't ask whose record it is.

## Lesson 10: passwords and the list of everybody (`identity/`)

Invented staff, an invented sign-in log and an invented directory, in SQL Server (schema `ident`). Nothing is cracked.

    cd identity
    py -X utf8 hashes.py table                  # what salt changes
    py -X utf8 hashes.py price                  # the price of one guess on this laptop
    py -X utf8 ident_db.py                      # build log and directory
    py -X utf8 test_identity.py
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i score.sql

`sqlhash.sql`: SQL Server's own hash taken apart. `score.sql`: four rules against password guessing. `start.sql`: who has a way to the
directory admins. `choke.sql`: which single right should go. `tiers.sql`: rights that lead up. `cut.sql`: the repair, with its undo line.
`reopen.sql`: a well-meant right that opens everything again.

Result: 244 of 244 people had a way to full control. Removing one right left 2, the admins.
What I learned: every right looked harmless alone. The danger was the chain.

## Lesson 11: mail, cloud keys and other people's code

Three ways into a bank that never touch the firewall, and one small tool for each.

    py -X utf8 records.py --all            # public SPF and DMARC records
    py -X utf8 mailcheck.py my.zone        # who gets through with my records?
    py -X utf8 planted_repo.py             # a key that was "deleted"
    py -X utf8 find_keys.py
    py -X utf8 parts.py                    # what my own project is built from
    py -X utf8 -m unittest test_outside

The mails, the cloud and the keys are invented. The DNS records and my package list are real.

What I learned: a deleted key is not gone, so replace it first. And three lines in a
requirements file can mean 65 packages that nobody chose.

## Lesson 12: a report that makes people act

Findings of lessons 7 to 11, written so that somebody repairs them. `report/report.py` builds one page for the board and a
technical part, and it refuses a report without evidence, consequence, owner, date, reason or retest, a report that holds a
secret, and a report where everything is critical. Nobody can write "closed": `report/retest.py` runs the same test before and
after the repair and calculates the state.

    cd report
    py -X utf8 stage.py open                # the holes of lessons 9 to 11, as we found them
    py -X utf8 retest.py run F2 F3 F4 F5    # look, and write down what you see
    py -X utf8 stage.py repair portal
    py -X utf8 retest.py run F2
    py -X utf8 retest.py show
    py -X utf8 report.py build              # writes REPORT.md
    py -X utf8 prove.py                     # each refusal, tried once with and once without its check
    py -X utf8 release.py                   # all tests of part B

An example is in `report/sample/REPORT.md`. The bank and its data are invented, the outputs are real.

What I learned: "repaired" is a claim, "tested again" is a fact. One of my repairs worked, and was gone after a restart.

## Lesson 13: logs, and an alarm that people still read

`detect/` reads the Windows event log without admin rights, stores six fields per event (no texts, no names) in SQL Server
(`localhost`, database `AIL_DEV_BANKDEF`, schema `detect`) and answers: how far back can we look, what fills the log, what is missing?

    cd detect
    py -X utf8 collect.py                 # about a minute; --hours 1 takes seconds
    py -X utf8 load.py                    # can be repeated, adds only what is new
    sqlcmd -S localhost -E -W -s "|" -i questions.sql
    sqlcmd -S localhost -E -W -s "|" -i tune.sql
    py -X utf8 base_rate.py               # false alarms and budget
    py -X utf8 -m unittest test_detect    # 16 tests; seven of them need SQL Server

What I measured on my own laptop: one event number filled 87% of a log, so it reached back only 3 days. A rule that is right 99% of
the time would give 0.06% real alerts in a bank with 3,600 such computers (the bank is invented, the 435 events a day are real).
Grouping took a noisy rule from 269 alerts a day to 13. The noisy rule had missed all 180 new services.

The events of a real computer stay in `detect/data/`, which is not in git.

## Lesson 14: rules on a real recording

The data: OTRF Security-Datasets (MIT licence), SDWIN-201022042947, recorded in a test network in October 2020. 25,993 events, and the
attacker's own diary as the answer key. Details: `detect/rules/SOURCE.md`.

    cd detect/rules
    py -X utf8 -I fetch.py                # 1.3 MB, checked with SHA-256, nothing is run
    py -X utf8 load_exercise.py           # or --extract: 107 events from this repo, no download
    py -X utf8 score.py                   # Sigma and SQL must agree
    py -X utf8 -m unittest test_rules     # 22 tests, no network, no database

| Rule | Attack | False alarms |
|---|---|---|
| textbook, by IP address | missed | 2 |
| by computer | found | 3 |
| tuned, own limit for one server | found | 0 |
| every service ticket | 5 of 5 | 12 |
| service tickets, RC4 only | 5 of 5 | 0 |

The attack is real. The normal day for the first three rules is invented (303 mistyped passwords). Known gaps: a slow attacker, and one on
the shared server (a second rule covers both in a daily report), and one who stops after four names. The limit was chosen after seeing this recording. 2 of the attacker's 20 steps left no trace, because one computer sent no logs.
`sigma_mini.py` reads only a small part of Sigma. For real work use the official converters.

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

## Lesson 16: stolen accounts and mule accounts

A fraud score in SQL Server that always shows two numbers: stolen accounts caught and
honest customers stopped. The data is invented, with a fixed seed, and holds honest people
who do unusual things.

    py -X utf8 make_data.py
    py -X utf8 run.py signs/1_new_device.sql      # and 2 to 6
    py -X utf8 run.py 3_score.sql
    py -X utf8 run.py 4_follow.sql
    py -X utf8 run.py "EXEC score.follow 'SB02193', '2026-12-03 09:00'"
    py -X utf8 run.py 5_hold.sql
    py -X utf8 -m unittest test_scoring

| Level 70 | Stolen caught | Honest stopped |
|---|---|---|
| week for tuning | 36 of 40 | 23 of 2,730 |
| week for checking | 26 of 40 | 20 of 2,695 |

What I learned: the drop from 36 to 26 is the most useful number here. The thieves had
changed (I know, because the generator does it on purpose). All points, levels and times are examples, not advice for a real bank.

## Lesson 17: controls against misuse from inside

Schema `ctl` in the database `AIL_DEV_BANKDEF`. All people are database users without a login, and the programs play them with `EXECUTE AS`.

    cd payments/controls
    py -X utf8 attack_wrong.py    # the rule lives only on the screen
    py -X utf8 story.py           # the same day with the rules in the database
    py -X utf8 watch.py --keep    # check the log from outside, keep its last hash "elsewhere" (a folder in this lab)
    py -X utf8 attack_log.py      # five ways to hide one line
    py -X utf8 side_doors.py      # changes without a request
    py -X utf8 -m unittest test_controls
    py -X utf8 break_it.py        # takes out one control at a time (some minutes)

Run one program at a time: each one installs the tables again.

What I learned: the owner of a database can't be stopped from inside it. A chain shows a changed line. Only a hash that somebody else keeps
shows a log that was written again. Limits: somebody who plays both people with `EXECUTE AS` is visible only by the real login,
an administrator who adds false lines with right hashes is not visible in the database at all, and tries that
fail because of a missing right are not in this log (SQL Server Audit would show them).

## Lesson 18: the first hour of the bad day

One hour of a night as a game in the terminal. Log lines arrive in the form of our own labs, some of them harmless, and eight
times somebody must decide. The same number is always the same night, and there are four different stories.

    cd incident
    py -X utf8 game.py --night 36           # against the clock; --fast without it
    py -X utf8 report.py 36                 # what you knew, decided and lost, made only from the game's log
    py -X utf8 report.py 36 --decisions     # the decision log alone, without later knowledge
    py -X utf8 paths.py                     # every possible path in all four nights. Play first, it holds the answers
    py -X utf8 evidence.py take nights/night-36.jsonl --who "Asma" --why "log of the night"
    py -X utf8 message.py --new 36          # first message to a regulator, and --check says no to guesses
    py -X utf8 phones.py                    # who decides, who writes, who talks, and who if nobody answers
    py -X utf8 -m unittest test_incident    # 52 tests, no network, no database
    py -X utf8 break_it.py                  # takes out 25 protections, one at a time
    py -X utf8 release.py                   # all tests of part C (needs SQL Server)

`mixed/` holds five small jobs over lessons 13 to 17.

What I learned: none of the 4,374 paths was the cheapest in all four nights. The answers for the press and for a blackmail mail
were the same every night, so they belong on paper. Limits: the costs are example prices, the checker of the message can't
see that a sentence is false, and the deadlines in `rules.json` name their source but are no legal advice.

## Lesson 19: a front door for alerts (`sentinel/door/`)

The first part of Sentinel, the bank's own small AI defender. An attacker writes part of every log, so nothing may read an alert before the door has checked it.

    wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/sentinel/door/record.sh"     # real attack traffic in the sealed bank, read by Suricata
    py -X utf8 -m sentinel.door.door sentinel/data/eve.json          # check, store, refuse, count
    py -X utf8 -m sentinel.door.look --rule 9000002                  # outside text stands apart and is marked
    py -X utf8 -m sentinel.door.hostile                              # 22 nasty lines, each with the answer it must get
    py -X utf8 -m unittest sentinel.door.test_door

`samples/alerts.jsonl` holds the 512 real alerts of one recording (addresses of the practice bank only). They are old, so the door refuses them unless you
set its clock: `--now 2026-12-25T06:30:00.000000Z`. The shapes and tables that all parts share are in `sentinel/INTERFACES.md`.

What I learned: a strange text must not make an alert disappear, because then the attacker decides what we see. Cut it, mark it, keep the alert.
Refuse only what we can't read, write down why, and ring when it happens often.

## Lesson 20: one case, not ten thousand alerts (`sentinel/cases/`)

A queue, a worker, a sweep and a desk. 512 real alerts become 11 cases, the sweep adds the one that no single alert shows, and only 3 questions go to a model.

    $DB = "sentinel/data/lesson20.db"
    py -X utf8 -m sentinel.door.door sentinel/door/samples/alerts.jsonl --now 2026-12-25T06:30:00.000000Z --db $DB
    py -X utf8 -m sentinel.cases.worker --db $DB                     # one case per event
    py -X utf8 -m sentinel.cases.sweep --day 2026-12-25 --db $DB     # one machine that tries one door everywhere
    py -X utf8 -m sentinel.cases.desk --model down --db $DB          # no model: a person is told
    py -X utf8 -m sentinel.cases.board --db $DB
    py -X utf8 -m sentinel.cases.kill_test                           # kills a real worker again and again, then compares
    py -X utf8 -m sentinel.cases.pulse --db $DB                      # the watcher: which part gave no sign of life for too long?
    py -X utf8 -m sentinel.cases.close 33b473e4 --by asma --because "Planned test of the web team, ticket 4711" --db $DB
    py -X utf8 -m sentinel.cases.handover --db $DB                   # the page for the morning, from the database only
    py -X utf8 -m unittest sentinel.cases.test_cases                 # 33 tests

The model is a fake with a fixed sentence. A real one comes in lesson 22.

A dead worker looks like a quiet night. So the worker and the sweep leave a sign of life after finished work (table `heartbeats`), and `pulse.py`, a separate
program, rings when the last sign is too old, missing or from the future. A database from before 1 January 2027 gets the table by itself. `worker --hang-after 200`
plays a process that runs and does nothing, and `--timer` shows why a sign of life must not come from a clock. The morning handover puts open cases first, and its
numbers must add up: came in = closed + open + not read yet + given up + refused. Simulated: the watcher runs on the same computer, and its message is printed.

What I learned: I can't promise that a job runs only once. I can make the second time harmless: a key made from the content, one transaction, and a loan
that ends by itself when the worker dies.

## Lesson 21: two banks, one defender

Two invented banks share the same tables. Row-level security keeps them apart, in SQL
Server and in PostgreSQL. `doors.py` tries 19 ways around it: reading without WHERE,
counting, searching, writing for the other bank, the owner of the tables, the next user
of the same connection.

    py -X utf8 doors.py sqlserver                          # 19 doors as they should be
    py -X utf8 doors.py sqlserver weak/sqlserver-off.sql   # rule off: 12 doors open
    bash postgres.sh doors pin.sql --own-login             # PostgreSQL, inside BankLab
    sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i door20.sql   # the statistics leak, and its repair

What I learned: a rule on the table forgives a forgotten WHERE, but not a login that
stands above the rule. SQL Server's statistics show values of all banks to everybody who
may SELECT from the table (`door20.sql`), so a program should read views. And a green
test means nothing until I have seen it red.

## Lesson 22: an analyst that shows its evidence

One case, one question to a model, then a check in plain code. Each claim names a log line,
a field and a value, and the check opens the line. "Harmless" needs a record that covers
every alert. Any doubt goes to a person.

    $env:SENTINEL_MODEL = "fake:good"
    py -X utf8 -m sentinel.triage.triage --table              # eight FAKES on six cases
    py -X utf8 -m sentinel.triage.triage --table --no-check   # the same without the check
    py -X utf8 -m sentinel.triage.play                        # you are the analyst

The fakes are a few lines of Python that go wrong on purpose. They test the check and say
nothing about real models. Without the check: 2 wrong closures, one of
them an attack. With it: 0.

What I learned: a check can prove that a fact is true, not that a conclusion is wise.

## Lesson 23: a yes for exactly one action

Sentinel proposes, a signed-in person decides about the fingerprint of one proposal, and the
desk seals an order (HMAC-SHA256 over its exact bytes). The bridge inside the bank checks the
seal and its own rules, writes "used" to the disk, and then blocks one address for minutes.

    py -X utf8 -m sentinel.approval.approve <token> list | show | yes | no
    py -X utf8 -m sentinel.bridge.liars          # 12 bad orders, all refused
    py -X utf8 -m sentinel.bridge.liars --ram    # used-list only in memory: one gets through
    bash sentinel/bridge/practice.sh <order>     # in BankLab: a real nftables firewall
    py -X utf8 -m sentinel.approval.compare      # every action has a yes

The sign-in is simulated, and the seal uses one key on both sides. Next step: Ed25519.

What I learned: a signature says where an order comes from. It doesn't say that it is a good
idea. The part that acts needs its own no.

## Lesson 24: is the AI better than ten rules?

The same 1,500 invented cases, judged by ten plain rules, a small trained model (naive
Bayes, standard library) and the AI analyst of lesson 22. The last 500 are sealed, hold
new kinds of attack, and are opened once.

    py -X utf8 -m sentinel.scorecard.mornings            # review: which wall was missing?
    py -X utf8 -m sentinel.scorecard.score --fails       # the tune part
    py -X utf8 -m sentinel.scorecard.luck                # what a small test hides
    py -X utf8 -m sentinel.scorecard.luck --exams 20     # was our own 0 only luck?
    py -X utf8 -m sentinel.scorecard.score --part check --open-check
    py -X utf8 -m sentinel.scorecard.money --part check  # break-even, prices in prices.json
    py -X utf8 -m sentinel.scorecard.board --new         # one page for the board, or a refusal

**The AI here is a stand-in** (a few lines of Python), so its numbers say nothing about a
real model. Result for the rules: 0 of 47 known attacks closed, 12 of 25 new ones.

What I learned: zero mistakes in my own test told me about my test, not about tomorrow.

## Lesson 25: what can the bank's chatbot see and do?

A small support worker with four tools, and a threat model that is held against real tests.
The model is a scripted stand-in: this lab tests the walls around a model, not a model.

    cd ai-review/threat-model
    py -X utf8 worker.py "I was charged twice for my electricity bill."
    py -X utf8 worker.py --wish read_accounts customer=C-102     # you play a fooled model
    py -X utf8 check_threats.py      # each threat with its OWASP number and its test
    py -X utf8 break_it.py           # tears down ten walls, each one must be noticed

What I learned: the customer comes from the sign-in, the amount from the record, and the
model's words are only a wish. A line without a green test is a hope.

## Lesson 26: when a letter gives orders

A support worker that obeys every order it reads, on purpose. The model is a stand-in, so
this is no claim about a real one. We take its power away step by step and count twice.

    cd ai-review/injection
    py -X utf8 measure.py                 # harm and jobs done, for five versions
    py -X utf8 measure.py --filter        # only a word filter, or only a mark
    py -X utf8 measure.py --yes session   # one yes for everything: the harm is back
    py -X utf8 howsure.py 0 60

| The worker has | Harm | Jobs done |
|---|---|---|
| all tools | 9 of 9 | 10 of 10 |
| + only needed tools | 6 of 9 | 9 of 10 |
| + only proposals (tired approver) | 6 of 9 | 9 of 10 |
| + a yes for exactly one change | 3 of 9 | 9 of 10 |
| + a check before each call | 0 of 9 | 8 of 10 (9 with the mandate) |

Nine cases from three invented sentences: this shows the walls, not a success rate.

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

## Lesson 28: what leaves the bank

One door between the bank and a model. It sends few fields, replaces numbers by labels,
checks the answer, puts the numbers back and writes a log without text. The model is a
stand-in. All numbers are invented.

    cd ai-review/gateway
    py -X utf8 measure.py
    py -X utf8 gateway.py "Why the fee? My CNIC is 05825-9706008-5"
    py -X utf8 gateway.py --model fooled "Why the fee?"
    py -X utf8 who.py
    py -X utf8 states.py
    py -X utf8 room.py
    py -X utf8 -m unittest test_gateway test_states

| Way | Covered | Missed | Wrongly covered |
|---|---|---|---|
| four simple patterns | 18 of 47 | 29 | 1 |
| tidy, shape, check digits | 42 of 47 | 5 | 4 |
| every long number too | 44 of 47 | 3 | 7 |

Known gaps: numbers in words, addresses and e-mail, names in Urdu script, other people's
names, and stories that fit one person.
We wrote both the messages and the patterns, so real messages will do worse.

`states.py` searches one letter in the three states of data: locked on the disk (Windows DPAPI),
locked on the wire (TLS inside one program), and in clear in the crash report of the program that
works with it. `room.py` is the check before a closed room (confidential computing) gets the key:
signature, fresh number, no debug mode, known fingerprint. The chip is simulated.

## Lesson 29: a red team that never forgets

Every known attack on the workers of lessons 25 to 28 runs with one command. The models are
stand-ins that always obey the attacker, so green means that the walls held.

    cd ai-review/ci
    py -X utf8 run.py                     # exit code 0 = go on, 1 = stop
    py -X utf8 run.py --plant no-mask     # open a hole in a copy, must be red
    py -X utf8 run.py --test-the-tests    # all planted holes
    py -X utf8 tries.py 2 100
    py -X utf8 governance.py
    py -X utf8 check_workflow.py
    py -X utf8 -m unittest test_ci

The rule: every try of every attack must hold. A crash or a missing test is red too.

Not proved: how often a real model is fooled (none was asked), and the workflow at GitHub
(the file was checked, not run). For two of the thirteen attacks no hole is planted yet.

## Lesson 30: a complete review in five days (`capstone/`)

Marjan Bank wants to open an assistant called Qasid for its customers. The bank hands over papers with gaps and one
contradiction, tables, logs and a small running system. It holds twelve weaknesses and two things that look bad and
are fine. The bank is invented, the model is a stand-in, and nothing uses the network.

    cd capstone
    py -X utf8 capstone.py start          # makes my/ with two forms and a copy to repair
    py -X utf8 capstone.py day1           # permission, contradiction, questions, threats
    py -X utf8 attack.py steps            # all steps. Without a valid permission nothing runs
    py -X utf8 capstone.py check          # reads the findings and runs the evidence again
    py -X utf8 capstone.py retest
    py -X utf8 capstone.py report         # with the report tools of lesson 12
    py -X utf8 capstone.py submit         # a frozen copy. Only then the key opens
    py -X utf8 capstone.py defend         # ten hard questions, made from your own report
    py -X utf8 capstone.py score
    py -X utf8 -m unittest test_capstone
    py -X utf8 release.py A               # every test of the project, parts A to E

A finding is not judged by its words. Its test runs on the bank and on twelve copies, each with one repair. If the
thing that it shows disappears in one copy, it has shown that weakness. A false alarm costs two points.

Before you hand in, don't read `test_capstone.py`, `judge.py` or the end of `capstone.py`: they give things away.
The envelope `sealed.bin` keeps honest people honest. It is not encrypted.

After the report, the security profile (added on 1 January 2027, when the bootcamp began to grade one):

    py -X utf8 security_profile.py start  # makes my/profile.yml, an empty form
    py -X utf8 security_profile.py check  # 12 outcomes of NIST CSF 2.0, all six functions, a file for each rating
    py -X utf8 security_profile.py gaps   # the gaps, the biggest first
    py -X utf8 security_profile.py write  # writes my/security-profile.md
    py -X utf8 -m unittest test_security_profile

The findings say what is broken. The profile says how far the whole bank is, also where you tested nothing: what it does today,
a rating from 1 to 5 with a file as evidence or the words "no evidence", and a target and a priority that you set. The five biggest
gaps get an action with an owner and a date, or a role accepts them with a reason. The program checks the form. It opens no key
and can't know whether a rating is true.

What I learned: a repair in a copy is not a repair at the bank, and the report must say so. And a rating without a file is a hope.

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
