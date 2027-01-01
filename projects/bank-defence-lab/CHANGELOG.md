# Changelog

A release is a state with a name: what is in it, what is simulated, what is missing. Newest first.

## After bank-defence-v1.0 (no tag yet)

774 tests, all green on 1 January 2027: 89 in part A, 147 in B, 138 in C, 187 in D and 213 in E.

- **Lesson 31** (`endpoint/`, 1 January 2027): a stolen laptop in seven situations with real XTS-AES encryption, a list of approved programs against 24 program
  starts of a public recording, and the proof for one of 420 invented laptops. The list by folder refuses the attacker's tool in Downloads and allows it in
  Windows\Temp, the one by signer refuses both. The easy sum says 99.5% encrypted, the honest one 96.4%. Simulated: disk, chip and memory are files. The first
  version of `this_laptop.ps1` printed "no, good" when its question had failed; now it says "can't tell".
  The second reader found that a loss without a time was called proven by a report from after the loss: the time is required now. 40 tests.
- **Lesson 2** (`lesson-02/loop.py`, 1 January 2027): three switches in a ring. Without spanning tree, one broadcast reached the teller 234 times in two
  seconds, and 0 of 10 pings came back, because the switches saw the server on two ports. With spanning tree: the old switch becomes the root by accident, a
  pulled cable costs about 30 seconds and its repair the same again, a silent line 51. A laptop with priority 0 takes the lead, and BPDU Guard and Root
  Guard stop it. Simulated: the switches are Linux bridges, and each cable has a brake. Only the old 802.1D. The first version said "the teller noticed
  nothing" after 12 seconds, too early: a switch believes an old message for 20. 14 new tests, so this folder has 25.
- **Lesson 20** (`sentinel/cases/pulse.py`, `handover.py`, `close.py`, 1 January 2027): a sign of life after finished work, a watcher outside that rings when
  it is too old, and a morning page made from the database only, with numbers that must add up. A person closes a case with a name and a reason. An older
  database gets the new table by itself. Repaired: with two workers, one could wait more than 10 seconds for its turn to write and die of "database is
  locked", so the old test was red now and then. An old reason does not count for a case that new alerts opened again. 13 new tests, so this folder has 33. Simulated: the watcher runs on the same computer, and no phone rings.
- **Lesson 3** (`lesson-03/spare.py`, `changes.py`, 1 January 2027): a typed spare route that never takes over, because a silent line leaves the router's card
  up (11.2 seconds of silence, until the line was mended), and the same with a ping over the main line only (3.3 to 3.7 seconds). `changes.py` compares a
  routing table with a saved one, like `EXCEPT` in both directions, and names new lines that are more exact, a default route from a new source, and lines
  that now fall to the default route. Simulated: the watcher stands in for IP SLA or BFD. The first "good" table was saved while OSPF was still settling,
  so every comparison was full of noise. 15 new tests, so this folder has 26.
- **Lesson 7** (`threat/scope.yml`, `scan.py`, 1 January 2027): the permission names who owns each network and who of them said yes. A machine of a
  supplier inside the bank's own block needs the supplier's yes, otherwise the whole block is refused. 5 new tests (23 for the permission). The first
  version called the date field `on`: YAML reads that word as "true", so every scan was refused. It is called `date` now.
- **Lesson 30** (`capstone/templates/offer.md`): two lines. An offer is no permission, and an AI tool is named in the letter.
- **Lesson 30** (`capstone/security_profile.py`, 1 January 2027): a security profile of Marjan Bank in the outcomes of NIST CSF 2.0, as the
  bootcamp's steps 32 and 33 grade it since 30 December 2026. Twelve outcomes, all six functions, today's rating with a file as evidence
  or "no evidence", your target and priority, the five biggest gaps, and an action plan with owners and dates. 43 tests, no database, no key.
  The 106 outcome numbers were read from NIST's own document (CSWP 29). The program checks the form of a profile, not whether a rating is true.
  Part E: 173 tests, all green on 1 January 2027, with lessons 27 and 28 (the capstone folder has 62 of them).
- **Lesson 28** (`ai-review/gateway/states.py`, `room.py`, `room_worker.py`, 1 January 2027): one letter in the three states of data. It can't be
  read on the disk (Windows DPAPI) or on the wire (TLS inside one program), and it can be read in the crash report of the program that works with
  it. `room.py` is the check before a closed room gets the key: signature, fresh number, no debug mode, known fingerprint. Simulated: the chip.
  Windows only. 10 new tests in `test_states.py`, so this folder has 30.
- **Lesson 27** (`ai-review/sources/shelf.py`, 1 January 2027): the search of an assistant, with a toy embedding. One planted page that repeats the
  question comes first (0.89 against 0.42). The approved list keeps it out when the index is built and at each search, and `check` finds rows that are
  left over. It does not stop a wrong page that somebody approved. `thief` reads names and topics back from the numbers alone. No real embedding model.
  9 new tests, so this folder has 27.

## bank-defence-v1.0: the whole course, and a review of a second bank (lessons 25 to 30)

The last release of the course. It holds everything of the releases below, and part E.

### What is in it
- **Lesson 25** (`ai-review/threat-model/`): a support worker with six borders, a threat list that a program reads, and a test for each border.
- **Lesson 26** (`ai-review/injection/`): a letter that gives orders. Rights are taken away until the trick is harmless, and the daily work is counted each time.
- **Lesson 27** (`ai-review/sources/`): poisoned training data, changed documents and tools, and how much a model gives away.
- **Lesson 28** (`ai-review/gateway/`): what may leave the bank, with Pakistani formats, and a check of what comes back.
- **Lesson 29** (`ai-review/ci/`): 13 known attacks with one command, 12 planted holes that must turn it red, and one page of governance.
- **Lesson 30** (`capstone/`): five days as the reviewer of Marjan Bank. Papers, a running system, 12 weaknesses, 2 harmless things, a sealed key, a score, and ten
  questions from the head of security. `release.py A` to `release.py E` run every test of the project.
- 584 tests: 60 in part A, 142 in B, 138 in C, 155 in D and 89 in E. B, C and D need SQL Server.

### Repaired on the way to this release
- Lesson 30: our own model solution looked for words that stood in its own command. So its test could never turn green. Such a test is refused now.
- Lesson 30: the report said "closed" for a repair that existed only in our copy. Now it says "open, repair ready".
- Lesson 30: one long command that shows everything, handed in twelve times, got full points. Now a finding must show one thing. Two names on a list also
  counted as a repair. That is tried from another customer's side now.
- Lesson 30: the bank had two weaknesses that the key did not know: card numbers went to the model house, and the same money could go out twice. Both are closed.
- Lesson 30: the switch did not stop a yes to an old question. The key tries this now.
- Lesson 30: the assistant had the name of a real bank's app. It is called Qasid now.
- Lesson 30: a file of the bank had a name that `.gitignore` leaves out. On another computer the lab would have been broken.

### What is simulated
- Both banks, their people, customers, papers and logs. There was no client.
- Every model is a stand-in, a few lines of Python that obey the attacker. No real model was asked in any lesson, so no number here says how often one is fooled.
- The key of the capstone is packed, not encrypted. It keeps honest people honest.

### What is missing
- A test with a real model, and a review of a system that somebody else has built.
- The score tests what a finding shows. It can't see whether its title and its reasons are good.
- The workflow at GitHub (lesson 29) was checked, not run.
- The open points of the releases below are still open.

### What I learned
- (your sentence)

## bank-defence-v0.4: Sentinel, a small AI defender, and a test that may say no (lessons 19 to 24)

The folders of later lessons are in the repository already. They are not part of this release.

### What is in it
- **Lesson 19** (`sentinel/door/`): a front door for alerts. It refuses what it can't read, cuts what is too long, and marks what a stranger wrote.
- **Lesson 20** (`sentinel/cases/`): a queue, a worker and a sweep turn 512 real alerts into 12 cases. A desk with a daily budget, and a person when there is no answer.
- **Lesson 21** (`sentinel/tenants/`): two banks in the same tables, kept apart by row-level security in SQL Server and PostgreSQL, tried at 19 doors.
- **Lesson 22** (`sentinel/triage/`): an analyst that must name its log lines, and a check in plain code. "Harmless" needs a record that covers every alert.
- **Lesson 23** (`sentinel/approval/`, `sentinel/bridge/`): a signed yes for exactly one action, and a bridge with its own rules that can say no.
- **Lesson 24** (`sentinel/scorecard/`): ten rules, a small trained model and the analyst on the same 1,500 cases, one part of them sealed. Break-even, and one page
  for the board or a refusal.
- 147 tests without a network or a database server. The command stands in Lesson 24, Task 7. The doors of lesson 21 need SQL Server or PostgreSQL.

### Repaired on the way to this release
- Lesson 20: new alerts joined a closed case, and nobody was told. Now they open it again.
- Lesson 21: SQL Server's statistics showed values of the other bank. The program now reads views and has no right on the table.
- Lesson 22: the check accepted a record that was written after the alerts. And the analyst forgot the daily budget with `--db`: that was repaired in lesson 24, also
  for two runs at once and for a day when the model is down.
- Lesson 23: some servers could be blocked, and an order with a real yes but another target counted as allowed.
- Lesson 24: a real model that never answers looked like the safest of all, with 0 wrong closures. Cases without an answer are counted now.

### What is simulated
- The AI: a few lines of Python. No real model was asked, so there is no number about one.
- The sign-in of the approver, the second bank, the records of planned work, all 1,500 cases and all prices except the token prices.
- Real are the 512 alerts, recorded in the practice bank, and the firewall there that the bridge changes.

### What is missing
- An attack inside a planned hour, from the planned computer, is closed: 8 of 8 in the sealed test, by every judge.
- The ten rules closed 12 of 72 attacks there, all 12 of new kinds. On new sets with only known kinds they closed 18 of 1,158.
- Two runs of the analyst at the same moment can ask the same question twice. The budget holds, but such a question is paid twice.
- The seal of an order uses one key on both sides. Next step: Ed25519.

### What I learned
- (your sentence)

## bank-defence-v0.3: see it, stop it, decide (lessons 13 to 18)

The folders of later lessons are in the repository already. They are not part of this release.

### What is in it
- **Lesson 13** (`detect/`): the Windows event log in SQL Server, times in UTC, false-alarm arithmetic, an alarm for failed sign-ins.
- **Lesson 14** (`detect/rules/`): five rules in Sigma and SQL, tested on a public recording of a real exercise and on a normal day.
- **Lesson 15** (`payments/approval/`): a one-time code that is good for exactly one payment, with a wrong version and its attacks.
- **Lesson 16** (`payments/scoring/`): signs of stolen accounts and mule accounts, always with two numbers: caught, and honest people stopped.
- **Lesson 17** (`payments/controls/`): two people for one change, a chained log, a query for side doors.
- **Lesson 18** (`incident/`): one hour of a bad night as a game with eight decisions, a report from its log, a chain of custody, a checker for the
  first message to a regulator, a phone list, and a mixed exercise.
- 138 tests. `incident/release.py` runs them all, and it needs SQL Server.

### Repaired on the way to this release
- Lesson 14: our Sigma reader was silent about a valid rule with a wildcard. Now it reads wildcards as Sigma does.
- Lesson 15: a failed try with a code could be undone, by the caller's own transaction or by a reader who held a lock. Both ways are closed.
- Lesson 17: somebody could approve their own number by holding a lock at the right moment. Closed, with a test.
- Lesson 18: in the game, a half-typed answer slipped into the next question when the time ran out. Now it is thrown away.
- Lesson 18: answers from a file were thrown away, and a wrong letter was not shown. Both are repaired.
- Lesson 18: a register line could say one thing to a person and another to the program. Now its text counts, and only the holder can hand evidence over.

### What is simulated
- All customers, payments, staff, phone numbers and the four nights are invented. The public recording of lesson 14 is real, and it comes from an exercise.
- The costs in the game are example prices. They compare decisions with each other. They are no forecast for a real bank.
- The people of lesson 17 are database users, played by one program.

### What is missing
- A code that a customer reads out to a caller still opens the door (lesson 15).
- An administrator can add false lines with correct hashes to the control log (lesson 17).
- The checker of the first message sees form, times and some words. It can't see that a sentence is false (lesson 18).
- The evidence store shows changes. It does not prevent them, and it does not prove who was there.
- The deadlines in `incident/rules.json` come from texts opened on 25 December 2026. The State Bank plans a new way of reporting. Compliance must confirm them.

### What I learned
- (your sentence)

## bank-defence-v0.2: holes found, closed and tested again (lessons 7 to 12)

### What is in it
- **Lesson 7**, `threat/`, `docs/threat-model.md`: scans only what a written permission allows, finds a service that nobody listed, checks a threat model.
- **Lesson 8**, `vuln/`: puts 503 scanner lines into an order that can be defended, with the public lists of CISA and FIRST.
- **Lesson 9**, `portal/`: a small bank portal with planted holes, its repaired version, and the same tests for both.
- **Lesson 10**, `identity/`: password hashes, rules against password spraying, the way from any account to administrator.
- **Lesson 11**, `outside/`: mail records, a lost key in a git history, the parts list of a program.
- **Lesson 12**, `report/`: findings, a retest, and a report that is refused when nobody could act on it.
- `py -X utf8 report/release.py` runs all tests of this part.

### Repaired on the way to this release
- The sign-in of the "repaired" portal told by its time who is a customer: 2.2 seconds against 0.6. Now the slow check always runs.
- The report tool let 29 of 39 bad reports out. Now it lets 2 out, both on purpose.
- Findings closed and tested again with the same test: F2, F3, F5, F6.

### What is simulated
- The cloud account and its log, the scan list, the people, the costs and the dates.

### What is missing
- F1 is still open: its repair is gone after the firewall is loaded again. F4 too: the web server needs its update.
- 242 accounts can still take over the backup account.
- Staff computers, cash machines and cards were not tested.

### What I learned
- (your sentence)

## bank-defence-v0.1: the practice bank as code (lessons 1 to 6)

The folders of later lessons are in the repository already. They are not part of this release.

### What is in it
- **The bank** (`net/`): 17 machines in one small Linux, made from two files. `bank.yml` holds machines and addresses, `zones.csv` holds 12 doors, each with a
  business reason. `bank.py` opens it, closes it, cuts lines, loads the firewall and tests every door.
- **Lesson 1**, `wire.py`: one web page, byte by byte.
- **Lesson 2**, `walls.py`, `subnet.py`: VLANs, and a proof that the wall stands.
- **Lesson 3**, `failover.py`, `way.py`: three routers with OSPF, a backup line, and the outage in seconds.
- **Lesson 4**, `dhcp.py`, `check_guard.py`, `check_names.py`: addresses and names, and a guard against a false address server.
- **Lesson 5**, `check_zones.py`, `never.csv`, `zones-tight.csv`: does the firewall do what the table says, and should the table say that?
- **Lesson 6**, `fault.py`: ten hidden faults, a clock, and a check that a repair must pass.
- 60 tests that need no network. The commands stand in Lesson 6, Task 6.

### Repaired on the way to this release
- `bank.py up` reported "open" while a branch was still waiting for its way out. Now it waits for that too.
- `bank.py test --all` lets every computer knock, not one per zone. A hole for a single laptop was invisible before.
- `fault.py check` missed some changes to the bank: a slow line, a false name on the command line of the name service, a changed hardware address. Now it compares them.
- A quotation mark in a reason of `zones.csv` could open the firewall. Unclear tables are refused now.

### What is simulated
- Computers, cables and switches are software (Linux network namespaces). The protocols and the firewall code are the real ones of Linux.
- Names, addresses, accounts and stories are invented. The "internet" is one more machine.

### What is missing
- Passwords between the routers, a second gateway, rules for IPv6, protection against false ARP answers.
- A line of `zones.csv` opens its port on every machine of the target zone. And one line is wider than its reason on purpose, for lesson 7.

### What I learned
- (your sentence)
